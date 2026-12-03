"""Real Icarus staged admission: preserved old range/response tests plus live-launch races."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"

@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
class StagedPageAdmissionTests(unittest.TestCase):
    def run_cases(self,cases):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"sim"
            comp=subprocess.run(["iverilog","-g2012","-s","tb_m08_m085_staged_page_admission",
                "-o",str(exe),str(RTL/"m08_m085_staged_page_admission.v"),
                str(RTL/"tb_m08_m085_staged_page_admission.sv")],
                capture_output=True,text=True,timeout=30)
            self.assertEqual(comp.returncode,0,comp.stdout+comp.stderr)
            self.assertEqual(comp.stderr.strip(),"")
            for case in cases:
                with self.subTest(case=case):
                    sim=subprocess.run(["vvp",str(exe),f"+CASE={case}"],capture_output=True,text=True,timeout=15)
                    self.assertEqual(sim.returncode,0,sim.stdout+sim.stderr)
                    self.assertEqual(sim.stderr.strip(),"")
                    marker={0:"M08_5_REAL_IVERILOG_256B_GUARD_TWO_TRANSFERS_PASS",22:"M085_STAGED_METADATA_IMMUTABLE_PASS"}.get(case,f"M08_5_REAL_IVERILOG_GUARD_NEGATIVE_PASS case={case}")
                    self.assertIn(marker,sim.stdout)
    def test_original_legal_range_and_response_cases(self):
        self.run_cases(range(19))
    def test_live_authority_and_metadata_capture_races(self):
        self.run_cases(range(19,29))
    def test_local_timer_exact_boundary(self):
        self.run_cases([29])
