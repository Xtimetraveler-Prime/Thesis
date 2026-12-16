"""Offline population preparation admission tests."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_scaled_population_prepare as p

class PopulationPrepTests(unittest.TestCase):
    def test_invalid_linux(self):
        with self.assertRaises(ValueError):p.accepted_linux(b"invalid","rev")
    def test_invalid_oracle(self):
        with self.assertRaises(ValueError):p.oracle_compact(b"{}")
    def test_staging_arithmetic(self):
        self.assertEqual(p.DDR_BYTES,57344+126976+152+7667712+46312+3316)

if __name__=="__main__":unittest.main()
