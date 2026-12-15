"""Actual direct active native route source contract, no deployment."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_native_route_review as review

class NativeRouteReviewTests(unittest.TestCase):
    def test_active_wrapper_distinct_from_deny_only(self):
        p=ROOT/"rtl/m08"
        active=(p/"m08_m085_native_pspl_route_top.v").read_text()
        deny=(p/"m08_m085_native_pspl_review_top.v").read_text()
        for term in (".ENABLE_REVIEWED_MASTER(1),.ENABLE_NORMAL_MASTER(1)",
                     ".MASTER_MASK(16'h03c0),.MASTER_VALUE(16'h0080)",
                     ".NORMAL_MASK(16'h03c0),.NORMAL_VALUE(16'h0080)",
                     "FREQ_HZ 99999001","AWUSER_WIDTH 1, ARUSER_WIDTH 1"):
            self.assertIn(term,active)
        self.assertIn(".ENABLE_REVIEWED_MASTER(0),.ENABLE_NORMAL_MASTER(0)",deny)
        self.assertNotIn("rtl/m08/m08_m085_native_pspl_review_top.v",review.SOURCES)
        self.assertIn("rtl/m08/m08_m085_native_pspl_route_top.v",review.SOURCES)
    def test_route_scope_and_reports(self):
        t=(ROOT/"scripts/m08_m085_native_pspl_route.tcl").read_text()
        for term in ("connect_bd_intf_net $hpm $ctrl","connect_bd_intf_net $ddr $hp",
                     "launch_runs impl_1 -to_step route_design -jobs 1",
                     "check_active [file join $out route_active.txt]",
                     "report_route_status","report_cdc","report_drc",
                     "report_timing_summary","physical_release=NO","bitstream=NOT_CREATED"):
            self.assertIn(term,t)
        for term in ("write_bitstream","program_hw_devices","write_hw_platform","set_false_path","set_multicycle_path"):
            self.assertNotIn(term,t)


    def test_active_console_fixed_fan_candidate(self):
        t=(ROOT/"scripts/m08_m085_active_console_route.tcl").read_text()
        for token in ("m08_m085_native_pspl_route_top accel",
                      "CONFIG.PSU__UART1__PERIPHERAL__IO {MIO 36 .. 37}",
                      "CONFIG.CONST_WIDTH 1 CONFIG.CONST_VAL 0",
                      "connect_bd_net [pin fan_always_on/dout] $fp",
                      "PACKAGE_PIN A12","profile=CONSOLE_FIXED_FAN","fan_routed.txt",
                      "launch_runs impl_1 -to_step route_design -jobs 1"):
            self.assertIn(token,t)
        for token in ("connect_bd_net [pin ps/emio_ttc0_wave_o]",
                      "write_bitstream","program_hw_devices","write_hw_platform","set_false_path"):
            self.assertNotIn(token,t)
