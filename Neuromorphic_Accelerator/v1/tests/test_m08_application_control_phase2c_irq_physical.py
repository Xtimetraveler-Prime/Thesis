"""Distinct IRQ package gate; no device access."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_phase2c_irq_physical as p


class Phase2CIrqPhysical(unittest.TestCase):
    def test_wrong_package_refused_before_parse(self):
        with patch.object(p.q,"records") as read:
            with self.assertRaises(ValueError):
                p.validate(b"wrong","rev",None)
            read.assert_not_called()

    def test_distinct_exclusive_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            (base/p.previous.ATTEMPT).write_bytes(b"consumed")
            self.assertNotEqual(p.ATTEMPT,p.previous.ATTEMPT)
            r=json.loads(p.reserve(base,base/"new","rev"))
            self.assertTrue(r["singleton_ipi0"])
            self.assertTrue(r["operator_approved_cold_nps1"])
            self.assertEqual(r["pack_sha256"],p.PACK_SHA)
            self.assertEqual(r["runner_sha256"],p.RUNNER_SHA)
            self.assertEqual(r["manifest_sha256"],p.MANIFEST_SHA)
            with self.assertRaises(FileExistsError):
                p.reserve(base,base/"again","rev")
            self.assertEqual((base/p.previous.ATTEMPT).read_bytes(),b"consumed")

    def test_offline_source_extent_refuses_missing_input(self):
        with self.assertRaisesRegex(ValueError,"Phase 2B source extent"):
            p.source_review({}, {}, {}, "rev")

    def test_six_guard_replay_and_missing_guard_refused(self):
        phys={"attempt.json":b"newold","manifest.json":b"{}",
              "binding/binding.json":b"binding",p.q.RUNNER:b"runner",
              "owner_revision.txt":p.candidate.PHYSICAL_OWNER.encode(),
              "application_session_result.json":json.dumps({"status":p.previous.SUCCESS}).encode()}
        guards={"g%d"%i:bytes([i]) for i in range(5)}
        phys.update(guards)
        key="accepted_"+p.candidate.previous.ARCHIVE
        phys[key]=b"old"
        old={"binding/binding.json":b"binding",p.q.RUNNER:b"runner"}
        phys.update({"fill%d"%i:b"" for i in range(203-len(phys))})
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);path=base/"old";path.write_bytes(b"old")
            with patch.object(p,"find_archive",return_value=path), \
                 patch.object(p.q,"exact",side_effect=lambda b,*args:b), \
                 patch.object(p.q,"records",return_value=phys), \
                 patch.object(p.previous,"baseline_bytes",return_value=None), \
                 patch.object(p.previous,"validate",return_value=(old,{},{},"ref")), \
                 patch.object(p.previous,"prior_guard",return_value=guards):
                with self.assertRaises(FileNotFoundError):
                    p.baseline_bytes(base,"rev")
                (base/p.previous.ATTEMPT).write_bytes(b"newold")
                self.assertEqual(len(p.baseline_bytes(base,"rev")[-1]),6)
                self.assertEqual(len(guards),5)  # prior validator return must remain unchanged
                (base/p.previous.ATTEMPT).write_bytes(b"wrong")
                with self.assertRaisesRegex(ValueError,"Phase 2B guard drift"):
                    p.baseline_bytes(base,"rev")


if __name__=="__main__":
    unittest.main()
