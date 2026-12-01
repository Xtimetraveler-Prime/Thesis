import pathlib
import shutil
import subprocess
import tempfile
import unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]

class StartupQualifyTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"host compiler required")
    def test_exact_one_shot_firmware_qualifier(self):
        source=r'''
#include <assert.h>
#include "m085_startup_qualify.h"
static unsigned bad,writes,barriers,reads;
static uint32_t rd(void *p,uint32_t a){
    (void)p;
    if(a==M085_PROBE_STATUS){reads++;return bad==3?0x46:0x40;}
    if(a==M085_PROBE_STARTUP_DIAG)return bad==4?0x4d086408:bad==5?0x4d08c000:0x4d080000;
    if(a==M085_STARTUP_GATE){
        if(writes)return bad==8?0x4d090001:0x4d090003;
        return bad==6?0x4d090000:bad==7?0x4d090003:0x4d090001;
    }
    for(unsigned i=0;i<M085_PS_ROUTE_COUNT;i++)
        if(a==m085_ps_route_checks[i].address)return (bad==1|| (bad==9&&writes))&&i==5?0:m085_ps_route_checks[i].expected;
    if(a==0xffd80048U)return bad==10?0xfffe9e00:0;
    if(a==0xffca3010U)return bad==11?0:8;
    assert(a>=M085_HP0_BASE && a<M085_HP0_BASE+4096);
    switch(a-M085_HP0_BASE){
    case M085_XMPU_CTRL:return 8;
    case M085_XMPU_POISON:return 0x100000;
    case M085_XMPU_LOCK:return bad==2?0:1;
    case M085_XMPU_ISR:return bad==12&&writes?1:0;
    case M085_XMPU_REGION(0):return 0x7fe;
    case M085_XMPU_REGION(0)+4:return 0x7fe;
    case M085_XMPU_REGION(0)+8:return M085_XMPU_MID;
    case M085_XMPU_REGION(0)+12:return 7;
    default:return 0;
    }
}
static void wr(void *p,uint32_t a,uint32_t v){
    (void)p;assert(a==0xa40010e0U && v==0x4d085101U);
    assert(writes==0 && barriers==2 && reads==1);writes++;
}
static void barrier(void *p){(void)p;barriers++;}
int main(void){
    const struct m085_startup_ops ops={{rd,barrier},wr};
    for(bad=0;bad<13;bad++){
        writes=barriers=reads=0;
        assert(m085_qualify_startup(&ops,0)==(bad==0));
        assert(writes==(bad==0||bad==8||bad==9||bad==12));
    }
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);(p/"qual.c").write_text(source)
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror",
                            "-I",str(ROOT/"firmware/tfa2025_2"),str(p/"qual.c"),"-o",str(p/"qual")],check=True)
            subprocess.run([str(p/"qual")],check=True)

    def test_qualification_boot_only_and_separate_profile(self):
        s=(ROOT/"firmware/tfa2025_2/m085_csr_probe_svc.c").read_text()
        self.assertEqual(s.count("qualify_once();"),1)
        self.assertNotIn("qualify_once",s[s.index("uint64_t custom_smc_handler"):s.index("void custom_early_setup")])
        self.assertIn("qualify_once();",s[s.index("void custom_runtime_setup"):])
        self.assertIn("unavailable_command(void *p,uint32_t v){(void)p;(void)v;return -1;}",s)
        platform=(ROOT/"firmware/tfa2025_2/m085_startup_qualify_platform.h").read_text()
        self.assertEqual(platform.count("mmio_write_32("),1)
        self.assertIn("mmio_write_32(M085_STARTUP_GATE,M085_STARTUP_QUALIFY_WORD)",platform)
        build=(ROOT/"scripts/m08_m085_build_tfa_review.py").read_text()
        self.assertIn("VOLATILE_JTAG_STARTUP_QUALIFY",build)
        self.assertIn("startup_qualify and not (volatile_deny and csr_probe)",build)
