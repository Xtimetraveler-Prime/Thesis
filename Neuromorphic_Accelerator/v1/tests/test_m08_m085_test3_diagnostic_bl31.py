"""Real host C and Tcl terminal gate, offline native source checks."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_diagnostic_bl31_native as n

PREFIX="""M085_CSR_PROBE EL3_BOOT PASS status=00000040; ARM disabled
M085_TEST3 PROFILE_READY; supervised cold session only
M085_DIAG PROFILE_READY
M085_CSR_PROBE LINUX_CLAIM PASS status=00000040; ARM disabled
M085_TEST3 PMU_SEAL seq=1 state=1
M085_TEST3 STATUS 00000040 seq=2
M085_TEST3 OP 1 rc=0 state=1 seq=18
M085_TEST3 ARM_WRITE a4001000 00000001 seq=310
M085_TEST3 STATUS 0000004b seq=314
M085_TEST3 OP 3 rc=0 state=2 seq=328
M085_TEST3 STATUS 0000006b seq=765
M085_TEST3 STATUS 00000073 seq=1025
M085_TEST3 PMU_FAILED seq=1434 rc=0 status=00000001 state=2 reason=3 event=5
"""
DIAG="M085_DIAG COMPLETE seq=1434 event=5 bank=1 status=03000000 base=fd030000 isr=00000004 raw1=abcdef01 raw2=12345678 xppu_offset=00000000\n"
TAIL="""M085_TEST3 LIVE_FAILED state=5 seq=1434
M085 owner terminal rc=-1 state=6 capture_valid=0
M085_RESEARCH_INIT
M085_CAPTURE_UNAVAILABLE
M085_INIT_IDLE_NO_COMMANDS
"""

class DiagnosticTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"host C required")
    def test_actual_platform_terminal(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);stub=p/"plat/common";stub.mkdir(parents=True)
            (stub/"platform.h").write_text("unsigned int plat_my_core_pos(void);\n")
            exe=p/"test"
            cmd=["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2","-I",tmp]
            for inc in ("firmware","firmware/boot","firmware/tfa2025_2"):
                cmd+=["-I",str(ROOT/inc)]
            result=subprocess.run(cmd+[str(ROOT/n.CTEST),"-o",str(exe)],capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            result=subprocess.run([str(exe)],capture_output=True,text=True,timeout=10)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(result.stdout.count("M085_DIAG COMPLETE"),1)
            self.assertEqual(result.stdout.count("M085_DIAG UNAVAILABLE"),5)
            self.assertIn("M085_DIAGNOSTIC_PLATFORM_PASS",result.stdout)

    def test_private_transport_and_profile(self):
        s=n.IPI_HELPER
        self.assertIn("m085_t3_diag_shape(req,7)",s)
        self.assertNotIn("ERROR_CODE_MASK",s)
        self.assertEqual(s.count("pm_ipi_send_common("),1)
        self.assertIn("pm_ipi_buff_read(proc,res+1,6U)",s)
        self.assertEqual(s.count("panic();"),3)
        self.assertIn("read_cntpct_el0()-start>=freq/10U",s)
        raw=b"#define M085_CSR_PROBE 1\n#define M085_STARTUP_QUALIFY 1\n"+(ROOT/n.native.SERVICE).read_bytes()
        new=n.service_source(raw)
        self.assertIn(b'm085_test3_diagnostic_platform.h',new)
        self.assertIn(b'qualify_once();',new)
        self.assertIn(b'M085_DIAG PROFILE_READY',new)
        self.assertIn(b'm085_bounded_provider_ops,&t3_provider',new)

    @unittest.skipUnless(shutil.which("tclsh"),"Tcl required")
    def test_terminal_gate_and_bounded_wait(self):
        # Stub only the separate startup validator; real diagnostic gate runs.
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);log=p/"uart"
            driver=p/"driver.tcl"
            driver.write_text('source [lindex $argv 0]\n'
                'proc m085_qualified_accept {text} {}\n'
                'set f [open [lindex $argv 1]]; set text [read $f]; close $f\n'
                'if {[catch {m085_diag_terminal $text} why]} {puts "REJECT $why"; exit 1}\n'
                'puts $why\n'
                'proc m085_uart {uart} {global text; return $text}\n'
                'proc m085_log {msg} {puts $msg}\n'
                'if {![catch {m085_diag_wait unused} why]} {exit 2}\n'
                'puts $why\n')
            def run(s):
                log.write_text(s)
                return subprocess.run(["tclsh",str(driver),str(ROOT/n.GATE),str(log)],capture_output=True,text=True,timeout=5)
            good=PREFIX+DIAG+TAIL
            result=run(good)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("DIAGNOSTIC_EVIDENCE_COMPLETE; workload FAILED",result.stdout)
            result=run(PREFIX+"M085_DIAG UNAVAILABLE seq=1434 event=5\n"+TAIL)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("DIAGNOSTIC_EVIDENCE_UNAVAILABLE; workload FAILED",result.stdout)
            for bad in (good.replace("bank=1","bank=2"),good.replace("base=fd030000","base=dead0000"),
                        good.replace("seq=1434 event=5 bank","seq=1433 event=5 bank"),
                        good.replace("status=03000000","status=00000001"),good.replace(DIAG,""),
                        good.replace(DIAG,DIAG*2),good.replace("capture_valid=0","capture_valid=1"),
                        good.replace("M085_INIT_IDLE_NO_COMMANDS",""),good+DIAG,
                        good.replace("M085_DIAG PROFILE_READY","M085_DIAG OTHER"),
                        good.replace("raw1=abcdef01","raw1=abcdef"),good.replace("xppu_offset=00000000","xppu_offset=00000001"),
                        good.replace("M085_TEST3 LIVE_FAILED state=5 seq=1434\n",""),
                        good.replace("M085_RESEARCH_INIT","M085_CAPTURE_BEGIN\nM085_RESEARCH_INIT")):
                result=run(bad)
                self.assertNotEqual(result.returncode,0,bad)

    def test_build_log(self):
        log=("CC      plat/xilinx/zynqmp/m085_research/m085_custom_svc.c\n"
             "CC      plat/xilinx/common/pm_service/pm_ipi.c\n"
             "LD      build/zynqmp/debug/bl31/bl31.elf\nbl31.bin successfully\nexit=0\n")
        self.assertTrue(n.build_log_ok(log))
        self.assertFalse(n.build_log_ok(log.replace("LD ","XX ")))
        self.assertFalse(n.build_log_ok(log.replace("exit=0","exit=1")))
