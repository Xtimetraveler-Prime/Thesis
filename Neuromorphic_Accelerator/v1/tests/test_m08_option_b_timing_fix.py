"""Actual fixed-profile LIF equivalence; full frame regressions are separate."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"


@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
class TimingFixTests(unittest.TestCase):
    def test_fixed_profile_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"sim"
            subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_full_decay",
                "-o",str(exe),*(str(RTL/n) for n in ("m08_application_lif24.v",
                "m08_option_b_tick_engine.v","tb_m08_option_b_full_decay.sv"))],check=True,timeout=30)
            x=subprocess.run(["vvp",str(exe)],capture_output=True,text=True,timeout=60)
            self.assertEqual(x.returncode,0,x.stdout+x.stderr)
            self.assertIn("M08_OPTION_B_FIXED_DECAY_EQUIVALENCE_PASS cases=16420",x.stdout)
            print(x.stdout,end="")


if __name__=="__main__":unittest.main()
