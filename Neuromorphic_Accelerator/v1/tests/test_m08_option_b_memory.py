"""Candidate relative map and real RTL weight reader; no physical access."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from neuromorphic_accelerator_v1 import m08_option_b_memory as m
RTL=ROOT/"rtl/m08"


class MemoryTests(unittest.TestCase):
    def test_capacity_and_no_overlap(self):
        for hidden,off,on in ((32,30976,44544),(1000,842496,1157888)):
            for trace,expected in ((False,off),(True,on)):
                p=m.plan(hidden,trace)
                self.assertEqual(p["required_bytes"],expected)
                self.assertEqual(p["fits"],expected<=m.RESERVATION)
                self.assertFalse(p["physical_authorized"])
                previous=0
                for r in p["regions"]:
                    self.assertEqual(r["offset"],previous)
                    self.assertEqual(r["offset"]%256,0)
                    self.assertLessEqual(r["offset"]+r["bytes"],r["aligned_end"])
                    previous=r["aligned_end"]
                self.assertEqual(previous,expected)
        self.assertEqual(m.plan(32)["max_uncached_weight_bytes_per_frame"],640000)
        self.assertEqual(m.plan(1000)["max_uncached_weight_bytes_per_frame"],20156800)
        with self.assertRaises(ValueError):m.plan(42)
        with self.assertRaises(ValueError):m.plan(32,1)

    def test_every_row_and_mask(self):
        for hidden in (32,1000):
            for layer,l in enumerate(m.plan(hidden)["layers"]):
                end=l["payload_offset"]
                for axon in range(l["sources"]):
                    rows=m.beats(hidden,layer,axon)
                    self.assertEqual(len(rows),l["stride"]//16)
                    for j,(address,dest,mask,last) in enumerate(rows):
                        self.assertEqual(address,end);end+=16
                        self.assertEqual(dest,16*j)
                        self.assertEqual(mask,(1<<min(16,l["destinations"]-dest))-1)
                        self.assertEqual(last,j==len(rows)-1)
                self.assertEqual(end,l["payload_end"])
                for bad in (-1,l["sources"],True):
                    with self.assertRaises(ValueError):m.beats(hidden,layer,bad)

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
    def test_real_reader_all_rows(self):
        for hidden,rows,beats in ((32,816,1600),(1000,1784,50392)):
            with self.subTest(hidden=hidden), tempfile.TemporaryDirectory() as tmp:
                exe=Path(tmp)/"sim"
                subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_weight_reader",
                    f"-Ptb_m08_option_b_weight_reader.HIDDEN={hidden}","-o",str(exe),
                    str(RTL/"m08_option_b_weight_reader.v"),
                    str(RTL/"tb_m08_option_b_weight_reader.sv")],check=True,timeout=30)
                r=subprocess.run(["vvp",str(exe)],capture_output=True,text=True,check=True,timeout=30)
                self.assertIn(f"M08_OPTION_B_WEIGHT_READER_PASS hidden={hidden} rows={rows} beats={beats} fault_cases=8",r.stdout)
                print(r.stdout,end="")


if __name__=="__main__":unittest.main()
