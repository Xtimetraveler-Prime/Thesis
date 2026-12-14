"""Native offline admission tests for OBR-only study."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_control_phase2d2_native as n


class Phase2D2Native(unittest.TestCase):
    def test_geometry_refused(self):
        with patch.object(n.native,"load_segments",return_value=[(0x1000,b"x",5)]):
            with self.assertRaisesRegex(ValueError,"LOAD geometry"):
                n.linked(b"elf",{})

    def test_linked_binding(self):
        table=b"T"*192;desc=b"D"*64
        rx=(table+desc).ljust(61440,b"\0")
        segs=[(0x1000,rx,5),(0x10000,b"\0"*126976,6)]
        binding={"binding":{},"binding_sha256":n.prior.BINDING_SHA}
        with patch.object(n.native,"load_segments",return_value=segs), \
             patch.object(n.pack.previous,"descriptor",return_value=desc), \
             patch.object(n.pack,"boot_table",return_value=table):
            self.assertEqual(n.linked(b"elf",binding),segs)
            with self.assertRaises(ValueError):n.linked(b"elf",dict(binding,binding_sha256="bad"))


if __name__=="__main__":unittest.main()
