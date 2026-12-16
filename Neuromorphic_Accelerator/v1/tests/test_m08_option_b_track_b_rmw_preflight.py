"""Offline repaired preflight guards; no board or debugger required."""
from pathlib import Path
import tempfile
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_track_b_rmw_preflight as f


class PreflightTests(unittest.TestCase):
    def test_distinct_guard(self):
        self.assertNotEqual(f.ATTEMPT,f.old.ATTEMPT)
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            f.unused(base)
            (base/f.old.ATTEMPT).write_bytes(b"historical")
            f.unused(base)
            (base/f.ATTEMPT).write_bytes(b"consumed")
            with self.assertRaises(ValueError):f.unused(base)
            self.assertEqual((base/f.old.ATTEMPT).read_bytes(),b"historical")

    def test_invalid_original(self):
        with self.assertRaises(ValueError):f.validate(b"invalid",f.REV)

if __name__=="__main__":unittest.main()
