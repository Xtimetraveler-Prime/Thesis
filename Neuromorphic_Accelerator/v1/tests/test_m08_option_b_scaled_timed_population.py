"""Scaled timed owner source and independent traffic reference."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_stage_scaled_population as stage
import m08_option_b_track_b_population_oracle as oracle
import m08_option_b_timed_capture as timed


class ScaledTests(unittest.TestCase):
    def test_actual_c(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"test"
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                "-I",str(ROOT/"kernel"),str(ROOT/"tests/m08_option_b_scaled_timed_runtime_test.c"),"-o",str(exe)],check=True,timeout=30)
            r=subprocess.run([str(exe)],capture_output=True,text=True,check=True,timeout=30)
            self.assertIn("M08_OPTION_B_SCALED_TIMED_RUNTIME_PASS frames=1024 negatives=3",r.stdout)
            print(r.stdout,end="")

    def test_symbols(self):
        sizes={"app_weight_image":806656,"app_pixels":802816,"capture":86016}
        text="\n".join(f"{i}: 00000000 {v} OBJECT LOCAL DEFAULT 1 {k}" for i,(k,v) in enumerate(sizes.items()))
        self.assertEqual(stage.check_symbols(text,1000),sizes)
        with self.assertRaises(ValueError):stage.check_symbols(text,32)
        with self.assertRaises(ValueError):stage.check_symbols(text+"\n4: 0000 24 OBJECT LOCAL DEFAULT 1 trace_rows",1000)

    def test_traffic_and_causality(self):
        # One source emits 25 events; hidden neuron 0 fires each tick.
        hidden=[(33,)+(0,)*783]+[(0,)*784]*999
        output=[(9,)+(0,)*999]+[(0,)*1000]*9
        row=oracle.frame(bytes([255])+bytes(783),(hidden,output),0)
        self.assertEqual(row["counts"],[25]+[0]*9)
        self.assertEqual(row["external_events"],25)
        self.assertEqual(row["delivered_hidden_events"],25)
        self.assertEqual(row["axi_bytes"],25*(1008+16))
        self.assertEqual(row["read_bursts"],25*(oracle.INPUT_BURSTS[0]+1))
        self.assertEqual(len(oracle.wire(row)),68)
        self.assertTrue(all(x in (4,5) for x in oracle.INPUT_BURSTS))

    def test_capture(self):
        compact=b"".join(struct.pack("<17I",i+1,*([0]*16)) for i in range(1024))
        raw=b"".join(compact[i*68:(i+1)*68]+struct.pack("<QQ",100+20*i,110+20*i) for i in range(1024))
        self.assertEqual(timed.compare(raw,compact)["median_ns"],10)
        with self.assertRaises(ValueError):timed.compare(raw[:-1],compact)

if __name__=="__main__":unittest.main()
