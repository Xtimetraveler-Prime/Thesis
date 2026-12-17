"""Offline capture envelope, extent and corruption checks."""
from pathlib import Path
import struct
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_track_b_capture_review as c


class CaptureReviewTests(unittest.TestCase):
    def fixture(self):
        trace=tuple(tuple((0,0,0,0,0,0) for _ in range(1010)) for _ in range(26))
        return c.capture_bytes(trace,(0,)*10,0,((),)*26)[0]

    def test_exact_wire_extent(self):
        raw=self.fixture()
        self.assertEqual(len(raw),630308)
        self.assertEqual(struct.unpack_from("<17I",raw),(1,0,*([0]*10),1,0,0,0,1))
        self.assertEqual(c.compare_capture(raw,raw)["matched_fields"],157560)

    def test_scaled_burst_and_causal_accounting(self):
        self.assertEqual(c.row_traffic(0,(0,)),(4,63))
        self.assertEqual(c.row_traffic(0,(8,)),(5,63)) # 4KiB crossing
        self.assertEqual(c.row_traffic(1,(999,)),(1,1))
        for layer,ids in ((0,(784,)),(1,(1000,)),(0,(1,1)),(2,())):
            with self.subTest(layer=layer,ids=ids), self.assertRaises(ValueError):
                c.row_traffic(layer,ids)
        trace=[[(0,0,0,0,0,0)]*1010 for _ in range(26)]
        trace[0][999]=(33,0,0,0,1,1)
        events=[(8,),(0,)]+[()]*24
        raw,summary=c.capture_bytes(trace,(0,)*10,0,events)
        self.assertEqual((summary["external_events"],summary["delivered_hidden_events"],
                          summary["read_bursts"],summary["read_beats"],summary["axi_bytes"]),(2,1,10,127,2032))
        self.assertEqual(struct.unpack_from("<17I",raw)[13:16],(10,0,2032))
        trace[-1][999]=(33,0,0,0,2,1)
        with self.assertRaisesRegex(ValueError,"nonempty hidden drain"):
            c.capture_bytes(trace,(0,)*10,0,events)

    def test_uart_and_rejection(self):
        raw=self.fixture()
        log=b"boot\r\nM08_OPTION_B_CAPTURE_BEGIN\r\n"+b"\r\n".join(
            raw[i:i+64].hex().encode() for i in range(0,len(raw),64))+b"\r\nM08_OPTION_B_CAPTURE_END\r\n"
        self.assertEqual(c.decode_uart(log),raw)
        for bad in (log+log,log.replace(b"CAPTURE_END",b"OTHER_END"),log.replace(b"0000",b"zz00",1),log.replace(b"0000",b"00",1)):
            with self.assertRaises(ValueError):c.decode_uart(bad)

    def test_corruption_location(self):
        raw=self.fixture()
        for at,message in ((4,"header mismatch word 1"),(68+24*1011+8,"tick=1 neuron=1 field=2")):
            bad=bytearray(raw);bad[at]^=1
            with self.assertRaisesRegex(ValueError,message):c.compare_capture(bytes(bad),raw)
        with self.assertRaises(ValueError):c.compare_capture(raw[:-1],raw)

    def test_header_array(self):
        h=c.pkg.header(1000,1,0,1,b"\x00\xff",bytes(784))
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
