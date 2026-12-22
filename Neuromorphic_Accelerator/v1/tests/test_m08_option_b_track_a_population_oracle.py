import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_track_a_population_oracle as o


class PopulationOracle(unittest.TestCase):
    def setUp(self):
        self.dense = ((tuple([33]+[0]*783),)+((0,)*784,)*31,
                      (tuple([9]+[0]*31),)+((0,)*32,)*9)

    def test_drain_and_traffic(self):
        r = o.frame(bytes([255]+[0]*783), self.dense, 0)
        self.assertEqual(r["counts"], [25]+[0]*9)
        self.assertEqual((r["external_events"], r["delivered_hidden_events"], r["read_bursts"], r["axi_bytes"]), (25,25,50,1200))
        self.assertEqual(o.FRAME.unpack(o.wire(r))[-1], 0)

    def test_threshold_and_reset(self):
        hidden = ((32,)+(0,)*783,)+self.dense[0][1:]
        r = o.frame(bytes([255]+[0]*783), (hidden,self.dense[1]), 1)
        self.assertEqual((r["frame"],r["counts"],r["read_bursts"]), (2,[0]*10,25))
        z = o.frame(bytes(784),self.dense,2)
        self.assertEqual((z["counts"],z["prediction"],z["axi_bytes"]),([0]*10,0,0))

    def test_capture_rejects_corruption(self):
        rows = [o.frame(bytes(784),self.dense,i) for i in range(2)]
        raw = b"".join(map(o.wire,rows))
        self.assertEqual(o.compare(raw,rows),o.sha(raw))
        with self.assertRaisesRegex(ValueError,"extent"):
            o.compare(raw[:-1],rows)
        bad = bytearray(raw);bad[68+60] = 16
        with self.assertRaisesRegex(ValueError,"frame=2 word=15"):
            o.compare(bad,rows)

    def test_invalid_frame(self):
        for pixels,ordinal in ((bytes(783),0),(bytes(784),1024),(bytes(784),True)):
            with self.assertRaises(ValueError):
                o.frame(pixels,self.dense,ordinal)


if __name__ == "__main__":
    unittest.main()
