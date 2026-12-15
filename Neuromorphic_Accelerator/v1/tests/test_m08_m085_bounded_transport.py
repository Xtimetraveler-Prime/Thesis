"""Real Icarus exercises immutable seven-slot request containment."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
class BoundedTransportTests(unittest.TestCase):
    def run_cases(self,cases,params=()):
        top="tb_m08_m085_axi_bounded_page"
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/"sim"
            r=subprocess.run(["iverilog","-g2012","-s",top,*params,"-o",str(exe),
                str(RTL/"m08_m085_axi128_bounded_page_engine.v"),
                str(RTL/"m08_m085_axi_retained_observer.v"),str(RTL/(top+".sv"))],
                capture_output=True,text=True,timeout=45)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            for case in cases:
                with self.subTest(case=case,params=params):
                    r=subprocess.run(["vvp",str(exe),f"+CASE={case}"],capture_output=True,text=True,timeout=15)
                    self.assertEqual(r.returncode,0,r.stdout+r.stderr)
                    self.assertIn(f"M085_BOUNDED_PAGE_RTL_PASS case={case}",r.stdout)
    def test_legal_and_interrupted_bursts(self):
        self.run_cases([i for i in range(18) if i!=15]+[26])
    def test_outside_seven_slots(self):
        self.run_cases([18,19,20,21,22,23,25])
    def test_invalid_base_and_disabled(self):
        for base in ("0","32'h12340100","32'h80000000","64'h100000000"):
            self.run_cases([24],[f"-Ptb_m08_m085_axi_bounded_page.BASE={base}"])
        self.run_cases([15],["-Ptb_m08_m085_axi_bounded_page.ENABLE=0"])
