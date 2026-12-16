"""Source-only distinct timed population, actual portable C runtime."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_stage_population as stage
import m08_option_b_prepare_package as pkg
import m08_option_b_timed_capture as cap


class TimedPopulationTests(unittest.TestCase):
    def test_actual_c(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"test"
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                "-I",str(ROOT/"kernel"),str(ROOT/"tests/m08_option_b_timed_runtime_test.c"),"-o",str(exe)],check=True,timeout=30)
            result=subprocess.run([str(exe)],capture_output=True,text=True,check=True,timeout=30)
            self.assertIn("M08_OPTION_B_TIMED_RUNTIME_PASS frames=1024 negatives=3",result.stdout)
            print(result.stdout,end="")

    def test_population_overlay(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);pool=d/"pixels";pool.write_bytes(bytes(1024*784));pins=[]
            for layer in pkg.m.plan(32)["layers"]:
                raw=pkg.w.encode([[0]*layer["sources"] for _ in range(layer["destinations"])])
                (d/("track_a_"+layer["name"]+".nwb")).write_bytes(raw);pins.append(pkg.sha(raw))
            with patch.dict(pkg.m.PINS,{32:tuple(pins)}),patch.object(pkg,"POOL_SHA",pkg.sha(pool.read_bytes())):
                out=d/"population";pkg.prepare(d,pool,32,0,0,1024,out)
                files,meta=stage.kernel_overlay(out,d,pool,{"drivers/misc/Makefile":b"# vendor\n"})
                self.assertEqual((meta["capture_bytes"],meta["trace_cap"],meta["trace_mode"]),(86016,1,0))
                self.assertFalse(meta["owner_enabled"])
                self.assertIn(b'status = "disabled"',files["review/m08_option_b_review.dtso"])
                self.assertIn(b"APP_TRACE_CAP",files[stage.OWNER_BASE+"m08_option_b_static_owner.c"])
                pilot=d/"pilot";pkg.prepare(d,pool,32,1,0,1,pilot)
                with self.assertRaises(ValueError):stage.check_workload(pilot,d,pool)

    def test_linked_extents(self):
        sizes={"app_weight_image":26112,"app_pixels":802816,"capture":86016}
        text="\n".join(f"{i}: 00000000 {size} OBJECT LOCAL DEFAULT 1 {name}"
                        for i,(name,size) in enumerate(sizes.items()))
        self.assertEqual(stage.check_symbols(text,32),sizes)
        with self.assertRaises(ValueError):stage.check_symbols(text+"\n4: 0000 24 OBJECT LOCAL DEFAULT 1 trace_rows",32)
        with self.assertRaises(ValueError):stage.check_symbols(text.replace("86016","69632"),32)

    def test_capture(self):
        compact=b"".join(struct.pack("<17I",i+1,*([0]*16)) for i in range(1024))
        raw=b"".join(compact[i*68:(i+1)*68]+struct.pack("<QQ",100+20*i,110+20*i) for i in range(1024))
        result=cap.compare(raw,compact)
        self.assertEqual((result["median_ns"],result["p95_ns"],result["gap_ns"]),(10,10,10230))
        with self.assertRaises(ValueError):cap.compare(raw[:-1],compact)
        for offset,value in ((0,9),(84+68,1),(76,0)):
            bad=bytearray(raw);bad[offset]=value
            with self.assertRaises(ValueError):cap.compare(bad,compact)
        with self.assertRaises(ValueError):cap.expected(b"{}")


if __name__=="__main__":unittest.main()
