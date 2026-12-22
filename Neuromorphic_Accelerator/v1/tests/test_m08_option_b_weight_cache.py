"""Real RTL cache fault and paired frame replay."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_cache_replay as r


@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
class CacheTests(unittest.TestCase):
    def test_cache_hit_collision_and_fault(self):
        rtl=ROOT/"rtl/m08"
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"sim"
            subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_weight_cache",
                "-o",str(exe),str(rtl/"m08_option_b_weight_cache.v"),
                str(rtl/"tb_m08_option_b_weight_cache.sv")],check=True,timeout=30)
            x=subprocess.run(["vvp",str(exe)],check=True,capture_output=True,text=True,timeout=30)
            self.assertIn("M08_OPTION_B_WEIGHT_CACHE_PASS misses=5 hits=5 fault_cases=10",x.stdout)
            print(x.stdout,end="")

    def test_matched_frame_cache(self):
        for hidden in (32,1000):
            with self.subTest(hidden=hidden):
                report=r.compare(hidden)
                self.assertGreater(report["baseline"][0]["logical"],0)
                self.assertEqual(report["cached"][2]["backing"],0)
                print("M08_OPTION_B_CACHE_PAIRED_PASS",hidden,report)


if __name__=="__main__":unittest.main()
