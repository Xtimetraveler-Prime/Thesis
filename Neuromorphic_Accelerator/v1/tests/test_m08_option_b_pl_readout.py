"""Guarded PL readout projection and actual RTL replay."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_pl_readout as r

class GuardedSourceTests(unittest.TestCase):
    def test_projection(self):
        data=r.sources()
        self.assertEqual(len(data),20)
        self.assertEqual(r.sha(data["m08_m085_normal_control_bridge.v"]),r.sha((r.p.RTL/"m08_m085_normal_control_bridge.v").read_bytes()))
        self.assertEqual(r.sha(data["m08_option_b_native_pspl_top.v"]),r.sha((r.p.RTL/"m08_option_b_native_pspl_top.v").read_bytes()))

class GuardedRTLTests(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(len(r.replay()["executions"]),5)
