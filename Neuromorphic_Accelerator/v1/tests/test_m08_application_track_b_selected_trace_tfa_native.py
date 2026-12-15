"""Selected-trace native source-only admission tests."""
from pathlib import Path
import sys
import struct
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_selected_trace_tfa_native as n

class SelectedNativeTests(unittest.TestCase):
    def test_original_hash_before_parse(self):
        with patch.object(n.q,"records") as records:
            with self.assertRaises(ValueError):n.accepted(b"bad",n.ORIGINAL_REV)
            records.assert_not_called()

    def test_linked_trace_enabled_binding(self):
        boot=[dict(base=base,bytes=4,sha256=("%02x"%i)*32) for i,base in enumerate((0x2000000,0x6000000,0x6200000,0x8000000),1)]
        desc=bytes.fromhex(n.BINDING_SHA)+struct.pack("<IIIIQQ",1000,8,1,97536,0x7fe00000,0x100000)
        table=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4) for r in boot)
        load=b"prefix"+desc+b"gap"+table
        self.assertEqual(n.linked_tables(load,dict(boot=boot)),dict(descriptor_offset=6,boot_table_offset=73))
        for bad in (load.replace(desc,desc[:40]+bytes(4)+desc[44:]),load+desc,load[:-1]):
            with self.assertRaises(ValueError):n.linked_tables(bad,dict(boot=boot))

    def test_exact_pins(self):
        for v in (n.ORIGINAL_SHA,n.HEADER_SHA,n.PIXEL_SHA,n.BINDING_SHA,n.DT_SHA,n.FSBL_SHA):
            self.assertRegex(v,r"^[0-9a-f]{64}$")
        self.assertEqual(n.ORIGINAL_BYTES,153035473)

if __name__=="__main__":unittest.main()
