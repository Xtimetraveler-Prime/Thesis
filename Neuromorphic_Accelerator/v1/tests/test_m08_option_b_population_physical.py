"""PC-only launcher tests; no XSDB or UART device access."""
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_population_physical as p


class PopulationPhysicalTests(unittest.TestCase):
    def test_release_locked_before_reservation(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(p,"REVIEWED_PREFLIGHT_SHA",None):
            base=Path(tmp)
            with self.assertRaisesRegex(ValueError,"LOCKED"):
                p.reserve(base,base,"unused",b"bad")
            self.assertEqual(list(base.iterdir()),[])

    def test_guard_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(p,"require_release"):
            base=Path(tmp)
            p.require_unused_attempt(base)
            first=p.reserve(base,base,"revision",b"test")
            with self.assertRaises(FileExistsError):p.reserve(base,base,"revision",b"test")
            with self.assertRaises(ValueError):p.require_unused_attempt(base)
            self.assertEqual((base/p.ATTEMPT).read_bytes(),first)
            self.assertNotEqual(p.ATTEMPT,p.pilot.ATTEMPT)

    def test_capture_and_timing(self):
        compact=b"".join(struct.pack("<17I",i+1,0,*([0]*10),1,1,0,32,0) for i in range(1024))
        raw=b"".join(compact[i*68:(i+1)*68]+struct.pack("<QQ",1+i*100,51+i*100) for i in range(1024))
        h=raw.hex().encode()
        text=b"M08_OPTION_B_CAPTURE_BEGIN\n"+b"\n".join(h[i:i+128] for i in range(0,len(h),128))+b"\nM08_OPTION_B_CAPTURE_END\n"
        self.assertEqual(p.decode_uart(text),raw)
        stats=p.timed.compare(raw,compact)
        self.assertEqual(stats["median_ns"],50)
        self.assertEqual(stats["matched_counts"],10240)
        for bad in (text.replace(b"CAPTURE_END",b"CAPTURE_BEGIN"),text.replace(h[:128],b"g"+h[1:128],1),
                    text.replace(h[:128]+b"\n",b"",1),text+b"x"*p.UART_LIMIT):
            with self.assertRaises(ValueError):p.decode_uart(bad)
        for bad in (bytes([raw[0]^1])+raw[1:],raw[:68]+bytes(16)+raw[84:],
                    raw[:84+68]+struct.pack("<QQ",25,75)+raw[168:]):
            with self.assertRaises(ValueError):p.timed.compare(bad,compact)

    def test_no_device_without_release(self):
        with patch.object(p,"REVIEWED_PREFLIGHT_SHA",None),patch.object(p,"validate") as validate,patch.object(p,"run_host") as run,patch.object(sys,"argv",["launcher","--run-population","--pack","bad","--completion","bad","--oracle","bad","--out","bad","--approve-cold-population"]):
            self.assertEqual(p.main(),1)
            validate.assert_not_called();run.assert_not_called()

    def test_bound_deadlines_and_distinct_identity(self):
        self.assertGreater(p.HOST_BACKSTOP_SECONDS*1000,p.loader.WAIT_MS)
        self.assertEqual(p.UART_LIMIT,p.loader.UART_LIMIT)
        self.assertNotEqual(p.ARCHIVE,p.pilot.ARCHIVE)
        self.assertNotEqual(p.PACK_SHA,p.pilot.PACK_SHA)


if __name__=="__main__":unittest.main()
