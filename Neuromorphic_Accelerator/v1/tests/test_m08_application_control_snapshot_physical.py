"""Source-only diagnostic physical launcher checks; no target access."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_snapshot_physical as p

class SnapshotPhysicalTests(unittest.TestCase):
    def test_wrong_native_refused(self):
        with patch.object(p.q,"records") as records:
            with self.assertRaises(ValueError):p.validate(b"bad","rev",None)
            records.assert_not_called()

    def test_distinct_one_shot_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            names=(p.prior.ATTEMPT,p.prior.live.ATTEMPT,p.pn.packed.ATTEMPT)
            for n in names:(base/n).write_bytes(b"consumed")
            guard=json.loads(p.reserve(base,base/"run","rev"))
            self.assertEqual(guard["pack_sha256"],p.PACK_SHA)
            self.assertTrue(guard["control_snapshot"])
            self.assertNotIn(p.ATTEMPT,names)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"again","rev")
            for n in names:self.assertEqual((base/n).read_bytes(),b"consumed")

    def test_guard_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            phys={"old.json":b"old","attempt.json":b"profile"}
            with patch.object(p.prior,"prior_guard",return_value={"old.json":b"old"}), \
                 patch.object(p.q,"exact",side_effect=lambda b,*a:b):
                with self.assertRaises(FileNotFoundError):p.prior_guard(base,(None,phys,None))
                (base/p.prior.ATTEMPT).write_bytes(b"profile")
                self.assertEqual(p.prior_guard(base,(None,phys,None))["consumed_profile_attempt.json"],b"profile")
                (base/p.prior.ATTEMPT).write_bytes(b"wrong")
                with self.assertRaises(ValueError):p.prior_guard(base,(None,phys,None))

    def test_load_bounds(self):
        self.assertEqual([(a,a+n) for a,n,_,_ in p.LOADS],[(0x1000,0x10000),(0x10000,0x2f000)])
        self.assertEqual(p.DDR_BYTES-p.prior.DDR_BYTES,4096)
        with self.assertRaises(ValueError):p.derive({p.q.RUNNER:b"bad"}, {}, [])

if __name__=="__main__":unittest.main()
