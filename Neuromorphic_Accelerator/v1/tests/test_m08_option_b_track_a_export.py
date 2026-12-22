"""Track A exact export guards, no Vivado/board."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import m08_option_b_track_a_export as e


class ExportTests(unittest.TestCase):
    def test_reports(self):
        d = {"route_status.rpt": b"# of routable nets... : 16962 :\n# of fully routed nets... : 16962 :\n# of nets with routing errors... : 0 :\n",
             "route_drc.rpt": b"Checks found: 0\n", "route_methodology.rpt": b"Checks found: 0\n",
             "route_timing.rpt": b" 0.116 0.000 0 100 0.012 0.000 0 100 3.500 0.000 0 100\n"}
        self.assertEqual(e.review_reports(d)["routed_nets"], 16962)
        for n, a, b in (("route_status.rpt", b"16962", b"16961"),
                        ("route_drc.rpt", b"0", b"1"),
                        ("route_methodology.rpt", b"0", b"1"),
                        ("route_timing.rpt", b"0.116", b"-0.116"),
                        ("route_timing.rpt", b"0.012", b"-0.012"),
                        ("route_timing.rpt", b"3.500", b"-3.500")):
            with self.subTest(n=n, a=a), self.assertRaises(ValueError):
                e.review_reports(dict(d, **{n: d[n].replace(a, b)}))

    def test_original_pins(self):
        with self.assertRaises(ValueError):
            e.verify_receipts(b"not accepted", b"not accepted", e.ROUTE_REV)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / e.DCP
            p.parent.mkdir(parents=True)
            p.write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                e.verify_project(root, {})
            p.unlink()
            p.symlink_to(root / "missing")
            with self.assertRaises(ValueError):
                e.verify_project(root, {})

    def test_source_set_and_drift(self):
        with self.assertRaises(ValueError):
            e.verify_sources({}, ["x"], "old", "new")
        with patch.object(e, "git_bytes", return_value=b"different"):
            with self.assertRaises(ValueError):
                e.verify_sources({"inputs/x": b"old"}, ["x"], "old", "new")

    def test_export_only_tcl(self):
        t = (ROOT / e.TCL).read_text()
        prior = (ROOT / "scripts/m08_application_track_b_native_export.tcl").read_text()
        self.assertEqual(t, prior.replace("nps1_application_route", "nbo1_option_b_route")
                         .replace("nps1_application.", "nbo1_option_b.")
                         .replace("17829", "16962").replace("0.373 0.016", "0.116 0.012")
                         .replace("M08_TRACK_B_EXACT_EXPORT_COMPLETE", "M08_OPTION_B_TRACK_A_EXACT_EXPORT_COMPLETE"))
        for forbidden in ("launch_runs", "open_hw", "program_hw", "route_design"):
            self.assertNotIn(forbidden, t)
        self.assertIn("write_bitstream $bit", t)
        self.assertIn("write_hw_platform -fixed -include_bit", t)


if __name__ == "__main__":
    unittest.main()
