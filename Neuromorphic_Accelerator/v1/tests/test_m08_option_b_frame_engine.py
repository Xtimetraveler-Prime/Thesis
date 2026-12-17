"""Padded bitmap geometry, frozen admission refusal and actual frame RTL."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
import hashlib

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_frame_replay as r


class FrameTests(unittest.TestCase):
    def test_bitmap_rows(self):
        pixels=bytes([255])+bytes(782)+bytes([255])
        rows=r.bitmap_rows(pixels)
        self.assertEqual(len(rows),25)
        for row in rows:
            self.assertEqual(len(row),112)
            self.assertEqual(int.from_bytes(row,"little"),1|(1<<783))
            self.assertEqual(row[98:],bytes(14))

    def test_frozen_admission(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"pool.bin";raw=bytes(784)+bytes([1])*784+bytes(1022*784)
            p.write_bytes(raw)
            with self.assertRaises(ValueError):r.frozen_pixel(p,1)
            with patch.object(r,"POOL_SHA",hashlib.sha256(raw).hexdigest()):
                self.assertEqual(r.frozen_pixel(p,1),bytes([1])*784)
                for bad in (-1,1024,True):
                    with self.assertRaises(ValueError):r.frozen_pixel(p,bad)

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
    def test_autonomous_frames(self):
        for hidden in (32,1000):
            with self.subTest(hidden=hidden):
                print(r.run(hidden),end="")


if __name__=="__main__":unittest.main()
