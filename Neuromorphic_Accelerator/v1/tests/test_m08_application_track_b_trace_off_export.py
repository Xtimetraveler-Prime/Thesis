"""Distinct trace-off offline export gate tests; synthetic reports, no Vivado."""
import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_track_b_trace_off_export as e


class TraceOffExportTests(unittest.TestCase):
    def reports(self):
        d={"route_status.rpt":b"# of logical nets... : 24166 :\n# of routable nets... : 13587 :\n# of fully routed nets... : 13587 :\n# of nets with routing errors... : 0 :\n",
           "route_drc.rpt":b"Checks found: 0\n","route_methodology.rpt":b"Checks found: 0\n",
           "route_timing.rpt":b" 1.672 0.000 0 32209 0.015 0.000 0 32209 3.500 0.000 0 9679\n",
           "route_utilization.rpt":b"| nps1_application_route_wrapper | (top) | 11756 | 11084 | 672 | 0 | 9004 | 0 | 0 | 0 | 0 |"}
        for n in ("route_clocks.rpt","route_cdc.rpt","clock_interaction.rpt","route_io.rpt",
                  "validated_interfaces.txt","route_active.txt","synth_active.txt",
                  "fan_routed.txt","console_ps.txt","impl_status.txt"):
            d[n]=b"fixture"
        categories=("no_clock","constant_clock","pulse_width_clock","unconstrained_internal_endpoints",
                    "no_input_delay","no_output_delay","multiple_clock","generated_clocks","loops",
                    "partial_input_delay","partial_output_delay","latch_loops")
        d["route_timing.rpt"]+=("".join(f"{i}. checking {n} (0)\n" for i,n in enumerate(categories,1))*2).encode()
        return d

    def test_clean_report_and_mutations(self):
        d=self.reports()
        self.assertEqual(e.review_reports(d)["routed_nets"],13587)
        self.assertEqual(e.review_reports(d)["zero_check_timing_categories"],12)
        for n,a,b in (("route_status.rpt",b"13587",b"13586"),
                      ("route_drc.rpt",b"0",b"1"),
                      ("route_methodology.rpt",b"0",b"1"),
                      ("route_timing.rpt",b"1.672",b"-1.672"),
                      ("route_timing.rpt",b"3.500",b"-3.500"),
                      ("route_timing.rpt",b"0 32209",b"1 32209"),
                      ("route_timing.rpt",b"no_clock (0)",b"no_clock (1)"),
                      ("route_timing.rpt",b"12. checking latch_loops (0)",b""),
                      ("route_utilization.rpt",b"11756",b"16150")):
            with self.subTest(n=n,a=a),self.assertRaises(ValueError):
                e.review_reports(dict(d,**{n:d[n].replace(a,b)}))

    def test_linux_review_revision_only(self):
        archived=dict(review_revision=e.ROUTE_REV, profile="trace_off",frames=3)
        current=dict(archived,review_revision="a"*40)
        e.check_linux_review(archived,current,"a"*40)
        for changed in (dict(current,frames=1),dict(current,review_revision=e.ROUTE_REV)):
            with self.assertRaises(ValueError):
                e.check_linux_review(archived,changed,"a"*40)
        with self.assertRaises(ValueError):
            e.check_linux_review(dict(archived,review_revision="b"*40),current,"a"*40)

    def test_wrong_route_archive(self):
        with self.assertRaises(ValueError):
            e.verify_receipts(b"wrong",b"wrong",e.ROUTE_REV)

    def test_export_script_exact_delta(self):
        old=(ROOT/"scripts/m08_application_track_b_native_export.tcl").read_text()
        new=(ROOT/e.TCL).read_text()
        self.assertEqual(new,old.replace("17829","13587").replace("0.373 0.016","1.672 0.015")
            .replace("M08_TRACK_B_EXACT_EXPORT_COMPLETE","M08_TRACK_B_TRACE_OFF_EXACT_EXPORT_COMPLETE"))
        self.assertNotIn("launch_runs",new)
        self.assertNotIn("open_hw",new)


if __name__=="__main__":unittest.main()
