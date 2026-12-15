"""Timing-native workflow source checks; no native Vivado in CI."""
from pathlib import Path
import subprocess
import unittest
ROOT=Path(__file__).resolve().parents[1]
class TimingOOCSourceTests(unittest.TestCase):
    def test_native_scope_and_loop_reporting(self):
        s=(ROOT/"scripts/m08_m085_timing_ooc_build.tcl").read_text()
        for required in ("-generic ENABLE_RETAINED_SOURCE=1","-mode out_of_context",
                         "opt_design","place_design","route_design","LUTLP-1","TIMING-23",
                         "m08_m085_timing_managed_neural_candidate"):
            self.assertIn(required,s)
        for forbidden in ("write_bitstream","ALLOW_COMBINATORIAL_LOOPS","set_false_path",
                          "set_multicycle_path","program_hw_devices"):
            self.assertNotIn(forbidden,s)
        self.assertEqual(subprocess.run(["bash","-n",str(ROOT/"scripts/run_m08_m085_timing_ooc_pc.sh")]).returncode,0)
