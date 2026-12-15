"""Distinct physical package gate tests, no target access."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_phase2_pmu_physical as p

class Phase2PmuPhysicalTests(unittest.TestCase):
    def test_wrong_package_refused(self):
        with patch.object(p.q,"records") as read:
            with self.assertRaises(ValueError):p.validate(b"wrong","rev",None)
            read.assert_not_called()

    def test_distinct_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            old=p.snapshot.ATTEMPT
            (base/old).write_bytes(b"consumed")
            self.assertNotEqual(p.ATTEMPT,old)
            record=json.loads(p.reserve(base,base/"run","rev"))
            self.assertTrue(record["optimized_pmu"])
            self.assertEqual(record["pack_sha256"],p.PACK_SHA)
            self.assertEqual(record["runner_sha256"],p.RUNNER_SHA)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"again","rev")
            self.assertEqual((base/old).read_bytes(),b"consumed")

    def test_prior_guard_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);phys={"old.json":b"old","attempt.json":b"snapshot"}
            with patch.object(p.snapshot,"prior_guard",return_value={"old.json":b"old"}), \
                 patch.object(p.q,"exact",side_effect=lambda b,*args:b):
                with self.assertRaises(FileNotFoundError):p.prior_guard(base,(None,phys,None))
                (base/p.snapshot.ATTEMPT).write_bytes(b"snapshot")
                self.assertEqual(p.prior_guard(base,(None,phys,None))["consumed_snapshot_attempt.json"],b"snapshot")
                (base/p.snapshot.ATTEMPT).write_bytes(b"wrong")
                with self.assertRaises(ValueError):p.prior_guard(base,(None,phys,None))

if __name__=="__main__":unittest.main()
