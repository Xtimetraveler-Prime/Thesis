"""Exact scaled route export gate tests (no Vivado)."""
import sys
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_track_b_native_export as e


class ExportTests(unittest.TestCase):
    def reports(self):
        d={"route_status.rpt":b"# of logical nets... : 29819 :\n# of routable nets... : 17829 :\n# of fully routed nets... : 17829 :\n# of nets with routing errors... : 0 :\n",
           "route_drc.rpt":b"Checks found: 0\n","route_methodology.rpt":b"Checks found: 0\n",
           "route_timing.rpt":b"  0.373 0.000 0 100 0.016 0.000 0 100 3.500 0.000 0 100\n",
           "route_utilization.rpt":b"LUT DSP"}
        for n in ("route_clocks.rpt","route_cdc.rpt","clock_interaction.rpt","route_io.rpt",
                  "validated_interfaces.txt","route_active.txt","synth_active.txt","fan_routed.txt",
                  "console_ps.txt","impl_status.txt"):
            d[n]=b"fixture"
        return d

    def test_clean_report_and_mutations(self):
        d=self.reports()
        self.assertEqual(e.review_reports(d)["routed_nets"],17829)
        for n,a,b in (("route_status.rpt",b"17829",b"17828"),
                      ("route_drc.rpt",b"0",b"1"),
                      ("route_methodology.rpt",b"0",b"1"),
                      ("route_timing.rpt",b"0.373",b"-0.373"),
                      ("route_timing.rpt",b"3.500",b"-3.500"),
                      ("route_timing.rpt",b"0 100",b"1 100"),
                      ("route_utilization.rpt",b"LUT DSP",b"")):
            with self.assertRaises(ValueError):
                e.review_reports(dict(d,**{n:d[n].replace(a,b)}))

    def test_wrong_route_archive(self):
        with self.assertRaises(ValueError):
            e.verify_receipts(b"wrong",b"wrong",e.ROUTE_REV)

    def test_export_script_exact_delta(self):
        old=(ROOT/"scripts/m08_application_native_export.tcl").read_text()
        new=(ROOT/e.TCL).read_text()
        self.assertEqual(new,old.replace("15664","17829").replace("1.219 0.015","0.373 0.016")
            .replace("M08_NPS1_EXACT_EXPORT_COMPLETE","M08_TRACK_B_EXACT_EXPORT_COMPLETE"))
        self.assertNotIn("launch_runs",new)
        self.assertNotIn("open_hw",new)


if __name__=="__main__":unittest.main()
