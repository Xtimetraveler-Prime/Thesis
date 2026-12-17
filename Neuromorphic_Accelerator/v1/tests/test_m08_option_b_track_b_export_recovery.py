"""Offline exact export recovery checks (no vendor or board)."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import m08_option_b_track_b_export_recovery as r
from test_m08_option_b_track_b_export import reports


class RecoveryTests(unittest.TestCase):
    def test_original_pin(self):
        with self.assertRaisesRegex(ValueError, "not accepted"):
            r.verify(b"wrong original", r.ORIGINAL_REV)

    def test_report_mapping_and_failure_boundary(self):
        d = {v: reports()[k] for k, v in r.e.REPORT_FILES.items()}
        d["export_checks.txt"] = b"max=0.492\nmin=0.011\nfan=GND_OBUF_A12\nphysical_release=NO\n"
        d["vivado_stdout.txt"] = b"M08_OPTION_B_TRACK_B_EXACT_EXPORT_COMPLETE\nexit=1\n"
        with self.assertRaisesRegex(ValueError, "native export incomplete"):
            r.e.review_export_artifacts(d, {}, r.e.review_reports(reports()))
        d["vivado_stdout.txt"] = b"M08_OPTION_B_TRACK_B_EXACT_EXPORT_COMPLETE\nexit=0\n"
        d["export_checks.txt"] = d["export_checks.txt"].replace(b"physical_release=NO", b"physical_release=YES")
        with self.assertRaisesRegex(ValueError, "export check identity"):
            r.e.review_export_artifacts(d, {}, r.e.review_reports(reports()))
        d.pop("export_route_status.rpt")
        with self.assertRaises(KeyError):
            r.e.review_export_artifacts(d, {}, r.e.review_reports(reports()))

    def test_no_native_runner(self):
        source = (ROOT / "scripts/m08_option_b_track_b_export_recovery.py").read_text()
        for forbidden in ("subprocess.run(", "write_bitstream", "open_hw", "launch_runs", "route_design"):
            self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
