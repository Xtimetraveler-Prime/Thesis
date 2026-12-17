"""Repaired one-shot launcher tests; no UART, debugger or hardware access."""
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_track_b_rmw_physical as r


class ReleaseTests(unittest.TestCase):
    def test_exact_preflight_refuses_corruption(self):
        with self.assertRaises(ValueError):r.reviewed_gate(b"invalid","rev",None)
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            with self.assertRaises(ValueError):r.reserve(base,base/"session","rev",b"invalid")
            self.assertEqual(list(base.iterdir()),[])

    def test_single_use_guard(self):
        raw=b"reviewed fixture"
        with tempfile.TemporaryDirectory() as tmp, patch.object(r,"PREFLIGHT",(r.c.sha(raw),len(raw),0)):
            base=Path(tmp)
            old=base/r.old.ATTEMPT;old.write_bytes(b"previous consumed attempt")
            guard=r.reserve(base,base/"session","rev",raw)
            with self.assertRaises((ValueError,FileExistsError)):r.reserve(base,base/"other","rev",raw)
            self.assertEqual((base/r.ATTEMPT).read_bytes(),guard)
            self.assertEqual(old.read_bytes(),b"previous consumed attempt")
            self.assertEqual(r.json.loads(guard)["exchanges_per_live"],96)

    def test_guard_history_must_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            prior={str(i):b"guard" for i in range(16)}
            with patch.object(r.f,"retained_guards",return_value=prior):
                self.assertEqual(r.check_guards(base,"rev",b"failed",prior),prior)
                with self.assertRaises(ValueError):r.check_guards(base,"rev",b"failed",dict(prior,**{"0":b"changed"}))
                (base/r.ATTEMPT).symlink_to(base/"missing")
                with self.assertRaises(ValueError):r.check_guards(base,"rev",b"failed",prior)

    def test_no_host_on_rejected_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);out=base/"out";out.mkdir()
            with patch.object(r.f,"validate",return_value=None),patch.object(r,"reviewed_gate",side_effect=ValueError("bad preflight")),patch.object(r.old,"run_host") as host,patch.object(r.physical,"uart_preflight") as uart:
                self.assertEqual(r.execute(base,out,b"prep",b"preflight",b"failed",base/"uart","rev"),1)
                host.assert_not_called();uart.assert_not_called()
                self.assertFalse((base/r.ATTEMPT).exists())
                self.assertTrue((out/r.ARCHIVE).is_file())


if __name__=="__main__":unittest.main()
