"""Offline capture envelope, extent and corruption checks."""
from pathlib import Path
import struct
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_track_a_capture_review as c


class CaptureReviewTests(unittest.TestCase):
    def fixture(self):
        trace=tuple(tuple((0,0,0,0,0,0) for _ in range(42)) for _ in range(26))
        return c.capture_bytes(trace,(0,)*10,0,((),)*26)[0]

    def test_exact_wire_extent(self):
        raw=self.fixture()
        self.assertEqual(len(raw),26276)
        self.assertEqual(struct.unpack_from("<17I",raw),(1,0,*([0]*10),1,0,0,0,1))
        self.assertEqual(c.compare_capture(raw,raw)["matched_fields"],6552)

    def test_uart_and_rejection(self):
        raw=self.fixture()
        log=b"boot\r\nM08_OPTION_B_CAPTURE_BEGIN\r\n"+b"\r\n".join(
            raw[i:i+64].hex().encode() for i in range(0,len(raw),64))+b"\r\nM08_OPTION_B_CAPTURE_END\r\n"
        self.assertEqual(c.decode_uart(log),raw)
        for bad in (log+log,log.replace(b"CAPTURE_END",b"OTHER_END"),log.replace(b"0000",b"zz00",1),log.replace(b"0000",b"00",1)):
            with self.assertRaises(ValueError):c.decode_uart(bad)

    def test_corruption_location(self):
        raw=self.fixture()
        for at,message in ((4,"header mismatch word 1"),(68+24*43+8,"tick=1 neuron=1 field=2")):
            bad=bytearray(raw);bad[at]^=1
            with self.assertRaisesRegex(ValueError,message):c.compare_capture(bytes(bad),raw)
        with self.assertRaises(ValueError):c.compare_capture(raw[:-1],raw)

    def test_header_array(self):
        h=c.pkg.header(32,1,0,1,b"\x00\xff",bytes(784))
        self.assertEqual(c.array(h,b"app_weight_image"),b"\x00\xff")
        for bad in (h+h,h.replace(b"0xff",b"0xFFF"),h.replace(b"0xff",b"0x00,0x01")):
            if bad==h:continue
            if b"0x00,0x01" in bad:
                with self.assertRaises(ValueError):c.oracle_inputs(bad)
            else:
                with self.assertRaises(ValueError):c.array(bad,b"app_weight_image")

    def test_wrong_original(self):
        with self.assertRaisesRegex(ValueError,"native Option B TF-A original"):
            c.review_native(b"bad",c.ORIGINAL_REV)


if __name__=="__main__":unittest.main()
