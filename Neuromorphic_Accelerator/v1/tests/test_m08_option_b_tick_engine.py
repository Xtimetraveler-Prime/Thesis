"""Frozen scalar oracle and real causal RTL regression."""
from pathlib import Path
import shutil
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_tick_replay as r


class CausalTickTests(unittest.TestCase):
    def test_strict_threshold_and_previous_hidden(self):
        hidden=32
        a=tuple((33 if i==0 else 32 if i==1 else -1,)+(0,)*783 for i in range(hidden))
        b=tuple((9,)+(0,)*31 for _ in range(10))
        trace,counts,pred,dropped=r.oracle((a,b),hidden,((0,),)+((),)*25)
        self.assertEqual(trace[0][0],(33,0,0,0,1,1))
        self.assertEqual(trace[0][1],(32,0,32,0,0,0))
        self.assertEqual(trace[0][2],(-1,0,-1,0,0,0))
        self.assertEqual(trace[0][hidden],(0,0,0,0,0,0))
        self.assertEqual(trace[1][hidden],(9,0,0,0,1,1))
        self.assertEqual(trace[2][hidden],(0,0,0,0,1,0))
        self.assertEqual((counts,pred,dropped),((1,)*10,0,()))

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
    def test_causal_rtl_both_geometries(self):
        for hidden in (32,1000):
            with self.subTest(hidden=hidden):
                print(r.run(hidden),end="")


if __name__=="__main__":unittest.main()
