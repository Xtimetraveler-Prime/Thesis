"""Actual integrated reader/accumulator and independent vector arithmetic."""
from pathlib import Path
import shutil
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_accumulator_replay as r


class AccumulatorTests(unittest.TestCase):
    def test_expected_signed_vectors(self):
        dense=(((127,-128)+(0,)*782,(-128,127)+(0,)*782),
               ((-128,127)+(0,)*30,))
        lines=list(r.expected_lines(dense,32))
        self.assertEqual(len(lines),8)
        def values(i):return struct.unpack("<16i",bytes.fromhex(lines[i])[::-1])
        self.assertEqual(values(0),(0,)*16)
        self.assertEqual(values(2),(-1,-1)+(0,)*14)
        self.assertEqual(values(3),(-1,)+(0,)*15)
        self.assertEqual(values(4),(127,-128)+(0,)*14)
        self.assertEqual(values(5),(-128,)+(0,)*15)

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
    def test_integrated_reader_accumulator(self):
        for hidden in (32,1000):
            with self.subTest(hidden=hidden):
                print(r.run(hidden),end="")


if __name__=="__main__":unittest.main()
