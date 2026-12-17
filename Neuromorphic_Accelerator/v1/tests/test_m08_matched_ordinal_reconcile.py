"""Synthetic exact-format checks, not accepted physical results."""
import io
from pathlib import Path
import struct
import sys
import tarfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_matched_ordinal_reconcile as r

def archive(entries):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode="w:gz") as t:
        for name,data in entries:
            info=tarfile.TarInfo(name);info.size=len(data)
            t.addfile(info,io.BytesIO(data))
    return out.getvalue()

class ReconcileTests(unittest.TestCase):
    def test_archive(self):
        cap=b"abc";raw=archive([("capture.bin",cap),("other",b"v")])
        self.assertEqual(r.capture_from_archive(raw,r.sha(raw),"capture.bin",r.sha(cap),3),cap)
        for bad in (archive([("../capture.bin",cap)]),
                    archive([("a/capture.bin",cap),("b/capture.bin",cap)]),
                    archive([("capture.bin",cap),("capture.bin",cap)])):
            with self.assertRaises(ValueError):
                r.capture_from_archive(bad,r.sha(bad),"capture.bin",r.sha(cap),3)
        with self.assertRaises(ValueError):
            r.capture_from_archive(raw,"wrong","capture.bin",r.sha(cap),3)
        with self.assertRaises(ValueError):
            r.capture_from_archive(raw,r.sha(raw),"capture.bin","wrong",3)

    def test_rows_and_pairs(self):
        for stride in (84,212):
            raw=b"".join(struct.pack("<17IQQ",i+1,0,*([1]*10),1,3,0,80,0,
                100+100*i,150+100*i)+bytes(stride-84) for i in range(1024))
            numbers,intervals=r.accel_rows(raw,stride,1)
            self.assertEqual(numbers[0],[0]+[1]*10)
            s=r.session(intervals,1_000_000_000,None)
            self.assertEqual(s["ordinary1023"]["n"],1023)
            self.assertEqual(s["all1024"]["n"],1024)
            self.assertEqual(r.pair(s,s)["median_ordinal_left_over_right_ratio"],1)
            self.assertEqual(r.pair(s,s)["left_minus_right_ms"]["median_ms"],0)
            for at,val in ((0,2),(4,1),(64,1),(stride+68,1)):
                bad=bytearray(raw);bad[at]=val
                with self.assertRaises(ValueError):
                    r.accel_rows(bad,stride,1)
            with self.assertRaises(ValueError):
                r.accel_rows(raw[:-1],stride,1)

if __name__=="__main__":
    unittest.main()
