"""Real full HPM secure/normal CSR and variable AXI read integration."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
SOURCES=("m08_m085_normal_control_bridge.v","m08_option_b_secure_authority.v",
         "m08_option_b_read_observer.v","m08_option_b_frame_control.v","m08_option_b_hpm_control.v",
         "m08_option_b_weight_reader.v","m08_option_b_accumulator.v","m08_application_lif24.v",
         "m08_option_b_tick_engine.v","m08_option_b_frame_engine.v","m08_option_b_burst_buffer.v",
         "m08_option_b_burst_frame.v","m08_option_b_axi_read.v","m08_option_b_axi_frame.v",
         "tb_m08_option_b_hpm_control.sv")


@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
class ProtectedFrameTests(unittest.TestCase):
    def test_status_capture_and_denial(self):
        for hidden in (32,1000):
            with self.subTest(hidden=hidden),tempfile.TemporaryDirectory() as tmp:
                exe=Path(tmp)/"status"
                subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_status",
                    f"-Ptb_m08_option_b_status.HIDDEN={hidden}","-o",str(exe),
                    str(RTL/"m08_option_b_frame_control.v"),
                    str(RTL/"tb_m08_option_b_status.sv")],check=True,timeout=30)
                result=subprocess.run(["vvp",str(exe)],capture_output=True,text=True,timeout=30)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertIn(f"M08_OPTION_B_STATUS_SNAPSHOT_PASS hidden={hidden} cases=8",result.stdout)
                print(result.stdout,end="")

    def test_actual_hpm(self):
        for hidden,trace,enable,marker in (
            (32,0,0,"M08_OPTION_B_HPM_DEFAULT_DENY_PASS"),
            (32,1,1,"M08_OPTION_B_PROTECTED_FRAME_PASS hidden=32 trace=1 records=1092 cases=6"),
            (1000,0,1,"M08_OPTION_B_PROTECTED_FRAME_PASS hidden=1000 trace=0 records=0 cases=6"),
        ):
            with self.subTest(hidden=hidden,trace=trace,enable=enable),tempfile.TemporaryDirectory() as tmp:
                exe=Path(tmp)/"sim"
                subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_hpm_control",
                    *(f"-Ptb_m08_option_b_hpm_control.{k}={v}" for k,v in
                      (("HIDDEN",hidden),("TRACE",trace),("ENABLE",enable))),
                    "-o",str(exe),*(str(RTL/n) for n in SOURCES)],check=True,timeout=40)
                result=subprocess.run(["vvp",str(exe)],capture_output=True,text=True,timeout=180)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertIn(marker,result.stdout)
                print(result.stdout,end="")


if __name__=="__main__":unittest.main()
