"""Source-only exact input generator and static owner boundary."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_prepare_package as pkg


class NativeInputsTests(unittest.TestCase):
    def test_exact_package_rejects_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);pool=d/"pool";pool.write_bytes(bytes(1024*784))
            for h,name,size in ((32,"track_a",26112),(1000,"track_b",806656)):
                plan=pkg.m.plan(h);pins=[]
                for layer,region in zip(plan["layers"],plan["regions"]):
                    raw=pkg.w.encode([[0]*layer["sources"] for _ in range(layer["destinations"])])
                    self.assertEqual(len(raw),region["bytes"])
                    (d/(name+"_"+layer["name"]+".nwb")).write_bytes(raw)
                    pins.append(pkg.sha(raw))
                with patch.dict(pkg.m.PINS,{h:tuple(pins)}),patch.object(pkg,"POOL_SHA",pkg.sha(pool.read_bytes())):
                    out=d/name
                    result=pkg.prepare(d,pool,h,1,0,1,out)
                    self.assertEqual(result["weight_bytes"],size)
                    self.assertFalse(result["physical_authorized"])
                    self.assertEqual(result["header_sha256"],pkg.sha((out/"m08_option_b_workload.h").read_bytes()))
                    with self.assertRaises(ValueError):pkg.prepare(d,pool,h,1,0,2,d/"bad")
                    file=d/(name+"_input_hidden.nwb")
                    raw=bytearray(file.read_bytes());raw[-1]^=1;file.write_bytes(raw)
                    with self.assertRaises(ValueError):pkg.prepare(d,pool,h,0,0,1,d/"bad")
                    self.assertFalse((d/"bad").exists())

    def test_owner_source(self):
        owner=(ROOT/"kernel/m08_option_b_static_owner.c").read_text()
        self.assertIn("0xc2002002UL",owner)
        self.assertIn("nb_run(",owner)
        self.assertEqual(owner.count("memcmp(pool_cpu,app_weight_image"),2)
        self.assertNotIn("dma_free_coherent",owner)
        self.assertNotIn("na_run(",owner)
        self.assertIn('status = "disabled"',(ROOT/"kernel/m08_option_b_review.dtso").read_text())


if __name__=="__main__":unittest.main()
