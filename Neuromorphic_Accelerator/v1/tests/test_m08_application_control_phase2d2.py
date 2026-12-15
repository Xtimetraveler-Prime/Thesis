"""OBR-only source study; no hardware."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_control_phase2d2 as s


class Phase2D2(unittest.TestCase):
    def test_exact_single_read_removal(self):
        before=b"prefix\n"+s.OLD+b"suffix\n";after=before.replace(s.OLD,s.NEW)
        with patch.object(s,"ORIGINAL_SHA",s.q.sha(before)), \
             patch.object(s,"CANDIDATE_SHA",s.q.sha(after)):
            self.assertEqual(s.specialize(before),after)
            with self.assertRaises(ValueError):s.specialize(before+b"x")

    def test_actual_helper_differential(self):
        self.assertIn(b"cases=69634 reads=2_to_1",s.differential(s.OLD,s.NEW))
        with self.assertRaises(ValueError):s.differential(s.OLD,s.OLD)

    def test_wrong_physical_original(self):
        with self.assertRaises(ValueError):s.physical_receipt(b"not accepted")

    def test_extra_read_refused(self):
        before=s.OLD+s.READ
        with patch.object(s,"ORIGINAL_SHA",s.q.sha(before)):
            with self.assertRaises(ValueError):s.specialize(before)


if __name__=="__main__":unittest.main()
