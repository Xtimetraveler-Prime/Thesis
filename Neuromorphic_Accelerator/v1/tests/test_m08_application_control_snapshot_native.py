"""Diagnostic native admission/extent regressions; no native build in CI."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_snapshot_native as p


class SnapshotNativeTests(unittest.TestCase):
    def test_refuse_unaccepted_physical(self):
        with patch.object(p.q,"records") as records:
            with self.assertRaises(ValueError):p.physical_receipt(b"bad")
            records.assert_not_called()

    def test_exact_overlay(self):
        a=p.snap.source.SERVICE;b=p.snap.source.IPI
        base={a:b"original service",b:b"original transport","retained":b"unchanged"}
        delta={a:b"profile service",b:b"profile transport"}
        for h in (p.snap.source.HEADER,p.snap.HEADER):
            delta[str(Path(a).with_name(h))]=b"new header"
        out=p.verify_overlay(base,delta)
        self.assertEqual(out["retained"],base["retained"])
        self.assertEqual(len(out),5)
        with self.assertRaises(ValueError):p.verify_overlay(base,dict(delta,retained=b"bad"))
        with self.assertRaises(ValueError):p.verify_overlay(base,dict(delta,**{a:base[a]}))
        with self.assertRaises(ValueError):p.verify_overlay(base,{a:delta[a],b:delta[b]})

    def test_linked_actual_table_required_and_geometry_can_grow(self):
        table=b"x"*192;desc=b"y"*64
        rx=table+desc+bytes(65536-256)
        segs=[(0x1000,rx,5),(0x11000,bytes(126976),6)]
        with patch.object(p.native,"load_segments",return_value=segs), \
             patch.object(p.pack,"boot_table",return_value=table), \
             patch.object(p.pack.previous,"descriptor",return_value=desc):
            self.assertEqual(p.linked(b"elf",{}),segs)
        with patch.object(p.native,"load_segments",return_value=[(0x1000,bytes(65536),5),segs[1]]), \
             patch.object(p.pack,"boot_table",return_value=table), \
             patch.object(p.pack.previous,"descriptor",return_value=desc):
            with self.assertRaises(ValueError):p.linked(b"elf",{})
        with patch.object(p.native,"load_segments",return_value=[(0x1000,rx,5),(0x11000,b"x",6)]):
            with self.assertRaises(ValueError):p.linked(b"elf",{})


if __name__=="__main__":unittest.main()
