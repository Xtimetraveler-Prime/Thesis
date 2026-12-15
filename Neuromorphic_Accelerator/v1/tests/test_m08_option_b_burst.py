"""Real RTL burst fault and paired frame replay."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_burst_replay as r


@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
class BurstTests(unittest.TestCase):
    def test_burst_buffer_faults(self):
        rtl=ROOT/"rtl/m08"
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"sim"
            subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_burst_buffer",
                "-o",str(exe),str(rtl/"m08_option_b_burst_buffer.v"),
                str(rtl/"tb_m08_option_b_burst_buffer.sv")],check=True,timeout=30)
            x=subprocess.run(["vvp",str(exe)],check=True,capture_output=True,text=True,timeout=30)
            self.assertIn("M08_OPTION_B_BURST_BUFFER_PASS requests=10 fault_cases=8 poisoned=2",x.stdout)
            print(x.stdout,end="")

    def test_matched_burst_frames(self):
        for hidden in (32,1000):
            with self.subTest(hidden=hidden):
                report=r.compare(hidden)
                self.assertGreater(report["baseline"][0]["logical"],0)
                self.assertEqual(report["burst"][2]["backing"],0)
                print("M08_OPTION_B_BURST_PAIRED_PASS",hidden,report)


if __name__=="__main__":unittest.main()
