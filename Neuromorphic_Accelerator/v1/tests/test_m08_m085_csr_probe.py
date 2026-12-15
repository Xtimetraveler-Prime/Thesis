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
static unsigned reads, diag_reads, barriers, bad;
static uint32_t rd(void *p,uint32_t a) {
    (void)p;
    if(a==M085_PROBE_STATUS){reads++;return bad==3?0x4b:bad==5?0x46:0x40;}
    if(a==M085_PROBE_STARTUP_DIAG){
        diag_reads++;
        return bad==5?0x4d086408:bad==6?0x4d080000:M085_PROBE_STARTUP_READY;
    }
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
    for(bad=0;bad<7;bad++){
        reads=diag_reads=barriers=0;v=0;
        assert(m085_probe_sample(&io,0,&v)==(bad==0));
        assert(reads==(bad==1||bad==2?0U:1U));
        assert(diag_reads==reads);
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

    @unittest.skipUnless(shutil.which("tclsh"),"real Tcl interpreter required")
    def test_physical_runner_fault_regex(self):
        # Extract the exact emitted regex from the pack source rather than
        # reimplementing it with Python's different regular-expression engine.
        import re
        source=(ROOT/"scripts/m08_m085_csr_probe_pack.py").read_text()
        pattern=re.search(r'"(kernel panic\|unhandled exception[^"\n]+PANIC in EL3[^"\n]*)"\)',source)
        self.assertIsNotNone(pattern)
        script=("set pattern {"+pattern.group(1)+"}\n"
                "set log [read stdin]\n"
                "puts [regexp -nocase $pattern $log]\n")
        for log,expected in (
            ("ERROR:   M085_CSR_PROBE EL3_BOOT FAILED status=00000046\r\n", "1"),
            ("PANIC in EL3.\r\n", "1"),
            ("M085_CSR_PROBE LINUX_CLAIM FAILED status=00000046\r\n", "1"),
            ("Unhandled SError\r\n", "1"),
            ("NOTICE: M085_CSR_PROBE EL3_BOOT PASS status=00000040; ARM disabled\r\n", "0"),
        ):
            with tempfile.TemporaryDirectory() as td:
                path=pathlib.Path(td)/"match.tcl";path.write_text(script)
                out=subprocess.run(["tclsh",str(path)],input=log,text=True,
                                   capture_output=True,check=True)
                self.assertEqual(out.stdout.strip(),expected)
