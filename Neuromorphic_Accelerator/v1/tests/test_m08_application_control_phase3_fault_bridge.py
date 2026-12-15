"""Real two-clock RTL simulation, not native CDC qualification."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
REAL=shutil.which("iverilog") and shutil.which("vvp")


class FaultBridgeTests(unittest.TestCase):
    @unittest.skipUnless(REAL,"Icarus real RTL required")
    def test_two_clock_retention_watchdog_and_ordering(self):
        for src,dst in ((7,5),(5,7),(11,3)):
            with self.subTest(src=src,dst=dst), tempfile.TemporaryDirectory() as tmp:
                exe=Path(tmp)/"sim"
                subprocess.run(["iverilog","-g2012","-s","tb_m08_phase3_fault_bridge",
                    f"-Ptb_m08_phase3_fault_bridge.SRC_HALF={src}",
                    f"-Ptb_m08_phase3_fault_bridge.DST_HALF={dst}","-o",str(exe),
                    str(RTL/"m08_phase3_fault_bridge.v"),
                    str(RTL/"m08_phase3_local_interlock.v"),
                    str(RTL/"tb_m08_phase3_fault_bridge.sv")],check=True,timeout=30)
                r=subprocess.run(["vvp",str(exe)],capture_output=True,text=True,check=True,timeout=30)
                self.assertIn("M08_PHASE3_FAULT_BRIDGE_PASS cases=8 cdc_gap=1 invisible_source_pulse=1",r.stdout)

if __name__=="__main__":unittest.main()
