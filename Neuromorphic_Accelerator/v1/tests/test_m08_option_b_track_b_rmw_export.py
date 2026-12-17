"""Track B exact route-only export guards. No Vivado or board."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import m08_option_b_track_b_rmw_export as e


def reports():
    names = ("no_clock constant_clock pulse_width_clock unconstrained_internal_endpoints "
             "no_input_delay no_output_delay multiple_clock generated_clocks loops "
             "partial_input_delay partial_output_delay latch_loops").split()
    checks = "".join(f"{i}. checking {n} (0)\n" for i, n in enumerate(names, 1))
    return {
        "route_status.rpt": b"# of routable nets... : 27388 :\n# of fully routed nets... : 27388 :\n# of nets with routing errors... : 0 :\n",
        "route_drc.rpt": (b"Checks found: 2\n| DPOP-3 | Warning | PREG Output pipelining | 1 |\n"
                          b"| DPOP-4 | Warning | MREG Output pipelining | 1 |\n"
                          b"DPOP-3#1 Warning\naccumulator/reader/req_offset1/P[47:0]\n"
                          b"DPOP-4#1 Warning\naccumulator/reader/req_offset1/P[47:0]\n"),
        "route_methodology.rpt": b"Checks found: 0\n",
        "route_timing.rpt": (checks * 2 + " 0.237 0.000 0 52489 0.011 0.000 0 52489 3.500 0.000 0 17240\n"
                             "All user specified timing constraints are met.\n").encode(),
        "route_clocks.rpt": b"clk_pl_0 10.000 {0.000 5.000} P {PS8/PLCLK[0]}\nclk_pl_1 10.000 {0.000 5.000} P {PS8/PLCLK[1]}\n",
        "clock_interaction.rpt": b"clk_pl_0 clk_pl_0 rise - rise 0.24 0.00 0 52489 10.00 Clean Timed\n",
    }


class ExportTests(unittest.TestCase):
    def test_reports(self):
        d = reports()
        self.assertEqual(e.review_reports(d)["routed_nets"], 27388)
        for n, a, b in (
            ("route_status.rpt", b"27388", b"27736"),
            ("route_drc.rpt", b"DPOP-3", b"LUTLP-1"),
            ("route_drc.rpt", b"Checks found: 2", b"Checks found: 3"),
            ("route_drc.rpt", b"Warning", b"Critical Warning"),
            ("route_drc.rpt", b"req_offset1", b"other"),
            ("route_methodology.rpt", b"0", b"1"),
            ("route_timing.rpt", b"0.237", b"-0.237"),
            ("route_timing.rpt", b"0.011", b"-0.011"),
            ("route_timing.rpt", b"3.500", b"-3.500"),
            ("route_timing.rpt", b"no_clock (0)", b"no_clock (1)"),
            ("route_timing.rpt", b"0.000 0 52489", b"0.001 1 52489"),
            ("route_clocks.rpt", b"10.000", b"11.000"),
            ("clock_interaction.rpt", b"Clean", b"Unsafe")):
            with self.subTest(n=n, a=a), self.assertRaises(ValueError):
                e.review_reports(dict(d, **{n: d[n].replace(a, b)}))

    def test_export_report_names(self):
        actual = dict((path, reports()[name]) for name, path in e.REPORT_FILES.items())
        self.assertEqual(e.REPORT_FILES["route_status.rpt"], "export_route_status.rpt")
        self.assertEqual(e.review_reports({name: actual[path] for name, path in e.REPORT_FILES.items()}),
                         e.review_reports(reports()))
        # Native Tcl filenames, not synthetic aliases, are authoritative.
        for path in e.REPORT_FILES.values():
            self.assertIn(path, (ROOT / e.TCL).read_text())

    def test_original_pins(self):
        with self.assertRaises(ValueError):
            e.verify_receipt(b"not accepted", e.ROUTE_REV)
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
        for forbidden in ("launch_runs", "open_hw", "program_hw", "route_design", "reset_run", "synth_design"):
            self.assertNotIn(forbidden, t)
        for required in ("open_run impl_1", "unrelocated source", "0.237 0.011",
                         "27388", "DPOP-3", "DPOP-4", "timing coverage",
                         "write_bitstream $bit", "write_hw_platform -fixed -include_bit",
                         "M08_OPTION_B_TRACK_B_RMW_EXACT_EXPORT_COMPLETE"):
            self.assertIn(required, t)
        self.assertLess(t.index("timing coverage"), t.index("write_bitstream $bit"))


if __name__ == "__main__":
    unittest.main()
