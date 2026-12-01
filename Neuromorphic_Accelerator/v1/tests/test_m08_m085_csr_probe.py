import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_csr_probe_pack as pack

class CSRProbeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"host C compiler required")
    def test_real_read_only_probe(self):
        source=r'''
#include <assert.h>
#include "m085_csr_probe.h"
static unsigned reads, barriers, bad;
static uint32_t rd(void *p,uint32_t a) {
    (void)p;
    if(a==M085_PROBE_STATUS){reads++;return bad==3?0x4b:0x40;}
    for(unsigned i=0;i<M085_PS_ROUTE_COUNT;i++)
        if(a==m085_ps_route_checks[i].address)
            return bad==1&&i==5?0:m085_ps_route_checks[i].expected;
    if(a==0xffd80048U)return 0;
    if(a==0xffca3010U)return 8;
    assert(a>=M085_HP0_BASE && a<M085_HP0_BASE+4096);
    switch(a-M085_HP0_BASE){
    case M085_XMPU_CTRL:return 8;
    case M085_XMPU_POISON:return 0x100000;
    case M085_XMPU_LOCK:return bad==2?0:1;
    case M085_XMPU_ISR:return bad==4&&reads?1:0;
    case M085_XMPU_REGION(0):return 0x7fe;
    case M085_XMPU_REGION(0)+4:return 0x7fe;
    case M085_XMPU_REGION(0)+8:return M085_XMPU_MID;
    case M085_XMPU_REGION(0)+12:return 7;
    default:return 0;
    }
}
static void barrier(void *p){(void)p;barriers++;}
int main(void){
    struct m085_probe_ops io={rd,barrier};uint32_t v=0;
    for(bad=0;bad<5;bad++){
        reads=barriers=0;v=0;
        assert(m085_probe_sample(&io,0,&v)==(bad==0));
        assert(reads==(bad==1||bad==2?0U:1U));
        assert(barriers==2*reads);
    }
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);(p/"probe.c").write_text(source)
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-I",str(ROOT/"firmware/tfa2025_2"),str(p/"probe.c"),"-o",str(p/"probe")],check=True)
            subprocess.run([str(p/"probe")],check=True)

    def test_probe_never_authorizes(self):
        s=(ROOT/"firmware/tfa2025_2/m085_csr_probe_svc.c").read_text()
        for token in ("MT_DEVICE|MT_RO|MT_SECURE","probe_once(\"EL3_BOOT\")","probe_once(\"LINUX_CLAIM\")",
                      "unavailable_lock(void *p){(void)p;return 1;}","unavailable_command(void *p,uint32_t v){(void)p;(void)v;return -1;}"):
            self.assertIn(token,s)
        self.assertNotIn("mmio_write_32",s)
        self.assertNotIn("0xa4000000",s)
        with self.assertRaises(ValueError):pack.patch_runner("wrong",{}, {})
