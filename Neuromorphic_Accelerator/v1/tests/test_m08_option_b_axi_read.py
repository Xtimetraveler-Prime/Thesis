"""Source-only AXI4 actual RTL and full-frame replay."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_axi_replay as r


@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
class AXIReadTests(unittest.TestCase):
    def test_read_boundary_and_default_deny(self):
        rtl=ROOT/"rtl/m08"
        for enable,marker in ((0,"M08_OPTION_B_AXI_DEFAULT_DENY_PASS"),
                              (1,"M08_OPTION_B_AXI_READ_PASS fault_cases=11 poisoned=3")):
            with self.subTest(enable=enable), tempfile.TemporaryDirectory() as tmp:
                exe=Path(tmp)/"sim"
                subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_axi_read",
                    f"-Ptb_m08_option_b_axi_read.ENABLE={enable}","-o",str(exe),
                    str(rtl/"m08_option_b_axi_read.v"),str(rtl/"tb_m08_option_b_axi_read.sv")],
                    check=True,timeout=30)
                x=subprocess.run(["vvp",str(exe)],check=True,capture_output=True,text=True,timeout=30)
                self.assertIn(marker,x.stdout)
                print(x.stdout,end="")

    def test_axi_autonomous_frames(self):
        for hidden in (32,1000):
            with self.subTest(hidden=hidden):
                report=r.compare(hidden)
                self.assertEqual(len(report),3)
                self.assertGreater(report[0]["logical"],0)
                self.assertEqual(report[2]["backing"],0)
                print("M08_OPTION_B_AXI_FRAME_PARITY_PASS",hidden,report)


if __name__=="__main__":unittest.main()
