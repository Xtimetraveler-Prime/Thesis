"""Population binding refuses altered originals, keeps capability separate."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_population_binding as pop
import m08_option_b_population_tfa_native as build

class PopulationBindingTests(unittest.TestCase):
    def test_wrong_original(self):
        with self.assertRaises(ValueError):pop.accepted(b"not archive","unused")

    def test_distinct_identity(self):
        self.assertNotEqual(build.ARCHIVE,pop.n.ARCHIVE)
        self.assertEqual(pop.LINUX_BYTES,6951297)
        self.assertIn("scripts/m08_option_b_population_binding.py",build.INPUTS)
        self.assertEqual(len(set(build.INPUTS)),len(build.INPUTS))
        self.assertIn("kernel/m08_option_b_population_owner.c",build.INPUTS)

    def test_binding_trace_capability(self):
        n=pop.n
        payload={name:b"x" for name,_,_ in n.prep.BOOT}
        outer={name:"ab"*32 for name in n.prep.OUTER}
        header,manifest,digest=n.package_header(payload,outer,pop.HEADER_SHA)
        self.assertEqual(manifest["trace"],1)
        self.assertEqual(manifest["workload_header_sha256"],pop.HEADER_SHA)
        self.assertFalse(manifest["physical_authorized"])
        self.assertEqual(n.binding_digest(manifest),digest)
        self.assertIn(b",32U,16U,1U,",header)
        payload["image"]=b"y"
        self.assertNotEqual(n.package_header(payload,outer,pop.HEADER_SHA)[2],digest)

if __name__=="__main__":unittest.main()
