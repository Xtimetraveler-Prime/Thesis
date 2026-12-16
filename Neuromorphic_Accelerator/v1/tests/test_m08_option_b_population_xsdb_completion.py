"""Regression of the missing-XSDB-only continuation; never launch hardware."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_population_xsdb_completion as p


class CompletionTests(unittest.TestCase):
    def test_only_missing_xsdb_admitted(self):
        p.check_result(dict(p.EXPECTED_RESULT))
        for change in (dict(error="native replay failed"),dict(native_replayed=False),
                       dict(xsdb_smoke_pass=True),dict(physical_authorized=True),
                       dict(attempt_reserved=True),dict(board_access=0)):
            with self.assertRaises(ValueError):
                p.check_result(dict(p.EXPECTED_RESULT,**change))

    def test_wrong_archive_fails_before_parsing(self):
        with patch.object(p.q,"records") as records:
            with self.assertRaises(ValueError):p.review(b"bad",p.PACK_REV)
            records.assert_not_called()

    def test_missing_and_wrong_xsdb(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(p.host,"check_xsdb") as check:
            d=Path(tmp)
            for path in (None,"/wrong/xsdb"):
                with patch.object(p.shutil,"which",return_value=path):
                    with self.assertRaises(ValueError):p.smoke(d,"/accepted/xsdb")
            check.assert_not_called()
            self.assertEqual(list(d.iterdir()),[])

    def test_smoke_requires_real_marker(self):
        # Mock the already-reviewed smoke helper; this is not vendor evidence.
        with tempfile.TemporaryDirectory() as tmp,patch.object(p.shutil,"which",return_value="/accepted/xsdb"):
            d=Path(tmp)
            with patch.object(p.host,"check_xsdb",return_value=0):
                with self.assertRaises(ValueError):p.smoke(d,"/accepted/xsdb")
            self.assertTrue((d/"xsdb_smoke.log").is_file())
        with tempfile.TemporaryDirectory() as tmp,patch.object(p.shutil,"which",return_value="/accepted/xsdb"):
            d=Path(tmp)
            def simulated():
                print(p.host.SMOKE_MARKER)
                print("Offline XSDB terminal smoke PASS; no board connection attempted.")
                return 0
            with patch.object(p.host,"check_xsdb",side_effect=simulated):
                path,digest=p.smoke(d,"/accepted/xsdb")
            self.assertEqual(path,"/accepted/xsdb")
            self.assertEqual(digest,p.q.sha((d/"xsdb_smoke.log").read_bytes()))


if __name__=="__main__":unittest.main()
