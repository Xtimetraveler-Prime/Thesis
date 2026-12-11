"""Offline inventory tests; no board or privileged reads."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_platform_authority_inventory as m

class PlatformAuthorityInventoryTests(unittest.TestCase):
    def fixture(self,base):
        root=base/"fake";root.mkdir()
        out=base/"evidence";out.mkdir();(out/"observed").mkdir()
        (out/"collector_source.py").write_bytes(Path(m.__file__).read_bytes())
        def put(path,data):
            p=root/path.lstrip("/");p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        put(m.PATHS["model"],b"KV260\0")
        put(m.PATHS["node_reg"],bytes.fromhex("00000000a40000000000000000001000"))
        put(m.PATHS["pool_no_map"],b"")
        put("/lib/modules/test/build/.config",b"CONFIG_STRICT_DEVMEM=y\n# CONFIG_IO_STRICT_DEVMEM is not set\n")
        # Device file is metadata only; never read its contents.
        put(m.META["dev_mem"],b"must not be captured")
        return root,out

    def test_missing_and_zero_length_properties_distinguished(self):
        with tempfile.TemporaryDirectory() as td:
            root,out=self.fixture(Path(td))
            result=m.collect(root,out,"test",{"scope":"synthetic"})
            self.assertEqual(result["records"]["pool_no_map"]["bytes"],0)
            self.assertEqual(result["records"]["pool_reusable"]["status"],"UNAVAILABLE")
            self.assertEqual(result["records"]["kernel_config"]["selected"]["CONFIG_IO_STRICT_DEVMEM"],
                             "# CONFIG_IO_STRICT_DEVMEM is not set")
            self.assertEqual(result["metadata"]["dev_mem"]["status"],"OBSERVED")
            self.assertNotIn("file",result["metadata"]["dev_mem"])
            self.assertFalse(result["control_route_verified"])
            m.ledger(out)
            self.assertEqual(m.verify(out)["status"],"READ_ONLY_INVENTORY_VERIFIED_NOT_AUTHORITY")
            (out/"observed/model.bin").write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError,"digest mismatch"):m.verify(out)

    def test_fabricated_authority_rejected_even_with_valid_ledger(self):
        with tempfile.TemporaryDirectory() as td:
            root,out=self.fixture(Path(td))
            result=m.collect(root,out,"test",{"scope":"synthetic"})
            result["driver_bound_verified"]=True
            (out/"inventory.json").write_text(json.dumps(result))
            m.ledger(out)
            with self.assertRaisesRegex(ValueError,"cannot grant authority"):m.verify(out)
