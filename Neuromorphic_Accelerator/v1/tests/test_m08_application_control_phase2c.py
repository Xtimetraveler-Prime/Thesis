"""Phase 2C conditional model and exact repository-source audit; no board."""
import sys
import tempfile
import tarfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import m08_application_control_phase2c as p
import m08_application_control_phase2c_capture as capture


class Phase2C(unittest.TestCase):
    def qualify(self):
        w = p.StudyWitness()
        self.assertTrue(w.qualify(1, dict.fromkeys(p.FIELDS, True),
                                  owner=True, binding=True, cold=True))
        return w

    def gate(self, w, kind="publish", epoch=1, seq=1, **changes):
        args = dict(ordered=True, owner=True, bounds=True, token=True,
                    deadline=True, protocol=True, publication=True)
        args.update(changes)
        return w.boundary(kind, epoch, seq, **args)

    def test_exact_source_inventory_and_no_release(self):
        r = p.report()
        self.assertEqual(len(r["pmu_predicates"]), 43)
        self.assertEqual(len(r["live_actions"]), 48)
        self.assertEqual(r["accepted_exchanges_per_live"], 96)
        self.assertEqual(r["removed_observations_authorized"], 0)
        self.assertFalse(r["continuous_protection_proved"])
        self.assertFalse(r["native_or_physical_authorized"])
        self.assertEqual(p.OMITTED, tuple(range(2, 96, 2)))
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            path = root / next(iter(p.PINS))
            path.parent.mkdir(parents=True)
            path.write_text("mutated")
            with self.assertRaisesRegex(ValueError, "source drift"):
                p.audit_sources(root)

    def test_all_transient_slots(self):
        self.assertEqual(p.transient_matrix(), dict(
            baseline_detects=2021, unlatched_study_misses=2021,
            ideal_sticky_denies=2021))

    def test_initialization_and_no_rearm(self):
        for field in p.FIELDS:
            for value in (False, None, 1):
                ready = dict.fromkeys(p.FIELDS, True)
                ready[field] = value
                w = p.StudyWitness()
                self.assertFalse(w.qualify(1, ready, owner=True, binding=True, cold=True))
                self.assertFalse(w.qualify(1, dict.fromkeys(p.FIELDS, True),
                                           owner=True, binding=True, cold=True))
                self.assertFalse(self.gate(w))
        for field in ("owner", "binding", "cold"):
            args = dict(owner=True, binding=True, cold=True)
            args[field] = False
            self.assertFalse(p.StudyWitness().qualify(1, dict.fromkeys(p.FIELDS, True), **args))
        w = self.qualify()
        self.assertFalse(w.qualify(2, dict.fromkeys(p.FIELDS, True),
                                   owner=True, binding=True, cold=True))
        self.assertFalse(self.gate(w))

    def test_sticky_pending_and_late_event_order(self):
        for field in p.FIELDS | {"reset", "owner", "protocol", "route", "xmpu", "pl"}:
            for boundary in p.BOUNDARIES:
                for delivered in (True, False):
                    w = self.qualify()
                    w.observe_loss(field, delivered=delivered)
                    self.assertFalse(self.gate(w, boundary))
                    self.assertEqual(w.first_fault, field)
                    w.observe_loss("reset", delivered=True)
                    self.assertEqual(w.first_fault, field)
                    self.assertFalse(self.gate(w))
        # Delayed delivery without a visible pending signal can be too late:
        # a publication is already allowed in the abstract good snapshot.
        w = self.qualify()
        self.assertTrue(self.gate(w))
        w.observe_loss("ams_upper", delivered=True)
        self.assertTrue(w.published)
        self.assertFalse(self.gate(w, "result", seq=2))

    def test_read_only_source_capture_and_drift(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            app = root / "app"
            src = app / "src"
            src.mkdir(parents=True)
            f = src / "pm_config.c"
            f.write_bytes(b"exact synthetic vendor file")
            expected = {"src/pm_config.c": capture.sha(f.read_bytes())}
            files = capture.source_bytes(app, expected)
            out = root / "out"
            out.mkdir()
            archive = capture.seal(out, files)
            with tarfile.open(archive, "r:gz") as t:
                self.assertEqual(set(t.getnames()), {"SHA256SUMS", "src/pm_config.c"})
                self.assertEqual(t.extractfile("src/pm_config.c").read(), f.read_bytes())
                self.assertIn(expected["src/pm_config.c"].encode(),
                              t.extractfile("SHA256SUMS").read())
            with self.assertRaises(ValueError):
                capture.seal(out, files)
            f.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "manifest mismatch"):
                capture.source_bytes(app, expected)
            f.write_bytes(b"exact synthetic vendor file")
            (src / "extra.h").write_bytes(b"unexpected")
            with self.assertRaisesRegex(ValueError, "manifest mismatch"):
                capture.source_bytes(app, expected)
            (src / "extra.h").unlink()
            (src / "alias.c").symlink_to(f)
            with self.assertRaisesRegex(ValueError, "symlink"):
                capture.source_bytes(app, expected)
            fresh = root / "fresh"
            fresh.mkdir()
            with self.assertRaisesRegex(ValueError, "unsafe member"):
                capture.seal(fresh, {"../escape": b"x"})
            self.assertFalse(list(fresh.iterdir()))

    def test_boundary_protocol_and_publication(self):
        for field in ("ordered", "owner", "bounds", "token", "deadline",
                      "protocol", "publication"):
            for kind in p.BOUNDARIES:
                w = self.qualify()
                self.assertFalse(self.gate(w, kind, **{field: False}))
                self.assertFalse(self.gate(w))
        for kind, epoch, seq in (("unknown", 1, 1), ("mmio", 2, 1),
                                 ("dma", 1, 2), ("owner", 1, 0),
                                 ("owner", True, 1), ("owner", 1, True)):
            self.assertFalse(self.gate(self.qualify(), kind, epoch, seq))
        self.assertFalse(self.gate(self.qualify(), "result"))
        w = self.qualify()
        for i, kind in enumerate(p.BOUNDARIES, 1):
            self.assertTrue(self.gate(w, kind, seq=i))
        self.assertFalse(self.gate(w, "result", seq=5))
        self.assertFalse(self.gate(w, "result", seq=6))


if __name__ == "__main__":
    unittest.main()
