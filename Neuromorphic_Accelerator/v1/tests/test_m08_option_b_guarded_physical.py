"""Locked guarded physical launcher tests: never touch target."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_guarded_physical as f


class GuardedPhysicalTests(unittest.TestCase):
    def test_locked_before_archive_or_reservation(self):
        with patch.multiple(f,REVIEWED_PREFLIGHT_SHA=None,REVIEWED_PREFLIGHT_REV=None):
            with patch.object(f.q,"records") as records:
                with self.assertRaisesRegex(ValueError,"LOCKED"):f.admitted(b"wrong","rev")
                records.assert_not_called()
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)
                with self.assertRaises(ValueError):f.reserve(p,"rev",p,b"wrong")
                self.assertFalse((p/f.g.ATTEMPT).exists())

    def test_reserve_once_and_preserve(self):
        raw=b"reviewed fixture"
        with tempfile.TemporaryDirectory() as tmp, patch.object(f,"REVIEWED_PREFLIGHT_SHA",f.q.sha(raw)):
            p=Path(tmp)
            with self.assertRaises(ValueError):f.reserve(p,"rev",p,b"wrong")
            saved=f.reserve(p,"rev",p,raw)
            with self.assertRaises(ValueError):f.reserve(p,"rev",p,raw)
            self.assertEqual((p/f.g.ATTEMPT).read_bytes(),saved)

    def test_host_limit(self):
        self.assertEqual(f.UART_LIMIT,1048576)
        self.assertGreater(f.HOST_BACKSTOP_SECONDS,f.g.WAIT_MS/1000)


if __name__=="__main__":unittest.main()
