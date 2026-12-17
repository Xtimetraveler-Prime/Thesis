import sys
from pathlib import Path
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_scaled_population_physical as p

class GateTests(unittest.TestCase):
    def test_reject_unreviewed(self):
        with self.assertRaises(ValueError):p.require_release(b"invalid")
    def test_invalid(self):
        with self.assertRaises(ValueError):p.validate(b"invalid","rev")
    def test_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);p.unused(base)
            (base/p.ATTEMPT).symlink_to(base/"missing")
            with self.assertRaises(ValueError):p.unused(base)
