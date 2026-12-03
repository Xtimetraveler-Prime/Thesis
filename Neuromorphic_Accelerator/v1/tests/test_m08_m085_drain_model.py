"""Execute the independent offline AXI obligation model, never a hardware grant."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from neuromorphic_accelerator_v1.m08_m085_drain_model import DrainSession, Frame, Cut

GEN = 17
AW = (0, 0x1000, 16)
AR = (0, 0x1100, 16)
B = (0, 0)
PROOF = dict(admission_closed=True, source_idle=True, isolated=True, hidden_empty=True)


def f(ch, payload, ready=True):
    return Frame(**{ch: payload}, ready=frozenset({ch}) if ready else frozenset())


def w(i):
    return f("w", (i, 0xffff, i == 15))


def r(i):
    return f("r", (0, i, 0, i == 15))


class DrainModelTests(unittest.TestCase):
    def session(self):
        s = DrainSession(GEN)
        s.publish()
        return s

    def both(self, s, frame, **kw):
        s.step(frame, frame, **kw)

    def finish(self, s):
        s.step(stop=True)
        s.step(**PROOF)
        s.step(ack=GEN, **PROOF)

    def test_never_shared_and_published_without_grant(self):
        s = DrainSession(GEN)
        self.assertTrue(s.hypothetical_release_eligible)
        s.publish()
        self.assertFalse(s.hypothetical_release_eligible)
        self.finish(s)
        self.assertTrue(s.hypothetical_release_eligible)
        with self.assertRaises(ValueError):
            s.publish()

    def test_aw_w_b_delay_across_cuts(self):
        s = self.session()
        s.step(f("aw", AW))
        s.step(w(0), f("aw", AW))
        for i in range(1, 16):
            s.step(w(i), w(i-1))
        s.step(downstream=w(15), stop=True)
        self.assertTrue(s.source.aw_open)
        s.step(source_idle=True)
        s.step(downstream=f("b", B), source_idle=True)
        self.assertTrue(s.source.aw_open)
        self.assertTrue(s.downstream.empty)
        self.assertFalse(s.hypothetical_release_eligible)
        s.step(source=f("b", B, False))
        self.assertFalse(s.source.empty)
        s.step(source=f("b", B))
        s.step(**PROOF)
        s.step(ack=GEN, **PROOF)
        self.assertTrue(s.hypothetical_release_eligible, s.faults)

    def test_w_before_aw_full_and_partial(self):
        for n in (1, 16):
            with self.subTest(n=n):
                s = self.session()
                for i in range(n):
                    self.both(s, w(i))
                self.assertFalse(s.source.empty)
                self.both(s, f("aw", AW), stop=True)
                for i in range(n, 16):
                    self.both(s, w(i))
                self.both(s, f("b", B))
                self.finish(s)
                self.assertTrue(s.hypothetical_release_eligible, s.faults)

    def test_ar_r_delayed_last(self):
        s = self.session()
        self.both(s, f("ar", AR))
        for i in range(15):
            self.both(s, r(i))
        s.step(stop=True)
        s.step(source_idle=True)
        self.assertEqual(s.source.r_remaining, 1)
        s.step(downstream=r(15))
        self.assertFalse(s.hypothetical_release_eligible)
        s.step(source=r(15))
        self.finish(s)
        self.assertTrue(s.hypothetical_release_eligible, s.faults)

    def test_stalled_aw_survives_stop(self):
        s = self.session()
        self.both(s, f("aw", AW, False))
        self.both(s, f("aw", AW, False), stop=True)
        self.both(s, f("aw", AW))
        for i in range(16):
            self.both(s, w(i))
        self.both(s, f("b", B))
        self.finish(s)
        self.assertTrue(s.hypothetical_release_eligible, s.faults)

    def test_stalled_valid_withdraw_or_mutate(self):
        for changed in (Frame(), f("aw", (0, 0x2000, 16))):
            s = self.session()
            self.both(s, f("aw", AW, False))
            self.both(s, changed, revoke=True)
            self.assertIn("withdrawn_or_changed_aw", s.source.faults)
            self.finish(s)
            self.assertFalse(s.hypothetical_release_eligible)

    def test_reset_retains_accepted_obligations(self):
        for initial in (f("aw", AW), w(0), f("ar", AR)):
            s = self.session()
            self.both(s, initial)
            s.step(reset=True)
            self.assertFalse(s.source.empty)
            self.assertIn("uncertain_lifetime", s.faults)
            self.finish(s)
            self.assertFalse(s.hypothetical_release_eligible)

    def test_timeout_and_revoke_never_release_even_after_late_response(self):
        for signal in ("timeout", "revoke"):
            s = self.session()
            self.both(s, f("aw", AW))
            for i in range(16):
                self.both(s, w(i))
            s.step(**{signal: True})
            self.both(s, f("b", B))
            self.assertTrue(s.source.empty)
            self.finish(s)
            self.assertFalse(s.hypothetical_release_eligible)

    def test_false_ack_outstanding_or_hidden_or_unisolated(self):
        for pending, missing in ((True, None), (False, "hidden_empty"),
                                 (False, "isolated"), (False, "admission_closed"),
                                 (False, "source_idle")):
            s = self.session()
            if pending:
                self.both(s, f("ar", AR))
            s.step(stop=True)
            s.step()
            proof = dict(PROOF)
            if missing:
                proof[missing] = False
            s.step(ack=GEN, **proof)
            self.assertFalse(s.hypothetical_release_eligible)
            self.assertIn("invalid_drain_ack", s.faults)

    def test_stale_high_and_wrong_generation(self):
        s = self.session()
        s.step(stop=True, ack=GEN)
        for _ in range(3):
            s.step(ack=GEN, **PROOF)
            self.assertFalse(s.hypothetical_release_eligible)
        s.step(**PROOF)
        s.step(ack=GEN-1, **PROOF)
        self.assertFalse(s.hypothetical_release_eligible)
        self.assertIn("invalid_drain_ack", s.faults)
        s.step(ack=GEN, **PROOF)
        self.assertFalse(s.hypothetical_release_eligible)

    def test_new_source_addresses_after_stop(self):
        for frame in (f("aw", AW), f("ar", AR), w(0)):
            s = self.session()
            s.step(stop=True)
            self.both(s, frame)
            self.assertTrue(s.source.faults)
            self.assertFalse(s.hypothetical_release_eligible)

    def test_downstream_forwarding_after_stop_not_new_source_work(self):
        s = self.session()
        s.step(f("ar", AR))
        s.step(stop=True, downstream=f("ar", AR))
        for i in range(16):
            s.step(downstream=r(i))
            s.step(source=r(i))
        self.finish(s)
        self.assertTrue(s.hypothetical_release_eligible, s.faults)

    def test_cross_cut_counts_must_match_even_if_empty(self):
        s = self.session()
        s.step(f("ar", AR))
        for i in range(16):
            s.step(source=r(i))
        self.assertTrue(s.source.empty and s.downstream.empty)
        self.finish(s)
        self.assertFalse(s.hypothetical_release_eligible)

    def test_orphan_early_wrong_id_response_and_last(self):
        for frame in (f("b", B), r(0)):
            c = Cut()
            c.sample(frame)
            self.assertTrue(c.faults)
        c = Cut()
        c.sample(f("aw", AW))
        c.sample(f("b", B))
        self.assertIn("early_or_orphan_b", c.faults)
        for frame in (f("r", (1, 0, 0, False)), f("r", (0, 0, 0, True)),
                      f("r", (0, 0, 2, False))):
            c = Cut()
            c.sample(f("ar", AR))
            c.sample(frame)
            self.assertIn("bad_r", c.faults)

    def test_late_traffic_or_lost_isolation_invalidates_proof(self):
        for kwargs in (dict(downstream=f("b", B)), dict(isolated=False)):
            s = self.session()
            self.finish(s)
            self.assertTrue(s.hypothetical_release_eligible)
            proof = dict(PROOF, ack=GEN)
            proof.update(kwargs)
            s.step(**proof)
            self.assertFalse(s.hypothetical_release_eligible)

    def test_unpublished_traffic_fails_closed(self):
        s = DrainSession(GEN)
        self.both(s, f("ar", AR))
        self.assertFalse(s.hypothetical_release_eligible)
        with self.assertRaises(ValueError):
            s.publish()


if __name__ == "__main__":
    unittest.main()
