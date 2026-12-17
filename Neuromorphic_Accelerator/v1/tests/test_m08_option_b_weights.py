"""NWB1 format, exact signed sums and malformed input rejection."""
import hashlib
import io
from pathlib import Path
import struct
import sys
import tarfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"scripts")]
from neuromorphic_accelerator_v1 import m08_option_b_weights as w
import m08_option_b_weight_admission as a


class WeightTests(unittest.TestCase):
    def test_exact_known_bytes_and_transpose(self):
        weights=((-128,0,127),(7,-1,-8))
        raw=w.encode(weights);layer=w.decode(raw)
        self.assertEqual(w.HEADER.size,64)
        self.assertEqual((layer.sources,layer.destinations,layer.width,layer.stride),(3,2,1,16))
        self.assertEqual(raw[64:],b"\x80\x07"+bytes(14)+b"\x00\xff"+bytes(14)+b"\x7f\xf8"+bytes(14))
        self.assertEqual(layer.dense(),weights)
        for mask in range(8):
            active=tuple(i for i in range(3) if mask>>i&1)
            self.assertEqual(layer.gather(active),tuple(sum(r[i] for i in active) for r in weights))
        self.assertEqual(layer.gather((2,0)),(-1,-1))
        for bad in ((0,0),(-1,),(3,),(True,)):
            with self.assertRaises(ValueError):layer.gather(bad)

    def test_precision_and_subset_bounds(self):
        for lo,hi,width,bits in ((-128,127,1,8),(-129,128,2,9),
                                  (-32768,32767,2,16),(-32769,32768,4,17),
                                  (w.MIN24,w.MAX24,4,24),(0,0,1,1)):
            layer=w.decode(w.encode(((lo,hi),)))
            self.assertEqual(layer.width,width)
            self.assertEqual(layer.statistics()["accumulator_bits"],bits)
            self.assertEqual(layer.dense(),((lo,hi),))
        for bad in (((w.MAX24+1,),),((True,),),((1,),(1,2)),()):
            with self.assertRaises(ValueError):w.encode(bad)

    def test_malformed_even_with_recomputed_digest(self):
        raw=w.encode(((1,-2),(3,4)))
        for bad in (raw[:-1],raw+b"\x00",b"BAD!"+raw[4:],
                    raw[:64]+bytes([9])+raw[65:]):
            with self.assertRaises(ValueError):w.decode(bad)
        parts=list(w.HEADER.unpack_from(raw))
        payload=bytearray(raw[64:]);payload[2]=1
        parts[-1]=hashlib.sha256(payload).digest()
        with self.assertRaises(ValueError):w.decode(w.HEADER.pack(*parts)+payload)
        parts=list(w.HEADER.unpack_from(raw));parts[7]=1
        with self.assertRaises(ValueError):w.decode(w.HEADER.pack(*parts)+raw[64:])
        payload=struct.pack("<ii",1,2)+bytes(8)
        noncanonical=w.HEADER.pack(w.MAGIC,1,4,1,2,16,16,0,0,hashlib.sha256(payload).digest())+payload
        with self.assertRaises(ValueError):w.decode(noncanonical)

    def test_full_geometry_and_layout(self):
        for hidden in (32,1000):
            original=tuple(tuple(((d*7+i*3)%43)-21 for i in range(784)) for d in range(hidden))
            output=tuple(tuple(((d+i)%17)-8 for i in range(hidden)) for d in range(10))
            images=(("input",w.encode(original)),("output",w.encode(output)))
            report=w.layout(images)
            self.assertTrue(report["weights_only_fit_1mib"])
            self.assertFalse(report["physical_mapping_authorized"])
            self.assertEqual(report["aligned_weight_bytes"],26112 if hidden==32 else 806656)
            for (_,raw),reference in zip(images,(original,output)):
                layer=w.decode(raw)
                self.assertEqual(layer.dense(),reference)
                for active in ((),tuple(range(layer.sources)),tuple(range(0,layer.sources,7))):
                    self.assertEqual(layer.gather(active),tuple(sum(r[i] for i in active) for r in reference))
                stats=layer.statistics()
                self.assertEqual(stats["subset_min"],min(sum(min(0,x) for x in r) for r in reference))
                self.assertEqual(stats["subset_max"],max(sum(max(0,x) for x in r) for r in reference))

    def test_archive_readonly_exact_header(self):
        def archive(entries):
            out=io.BytesIO()
            with tarfile.open(fileobj=out,mode="w:gz") as t:
                for name,value in entries:
                    m=tarfile.TarInfo(name);m.size=len(value);t.addfile(m,io.BytesIO(value))
            return out.getvalue()
        header=b"pinned header"
        inner=archive([("receipt/m08_application_workload.h",header)])
        outer=archive([("receipt/accepted_original_test.tar.gz",inner)])
        self.assertEqual(a.find_header(outer,a.sha(header)),header)
        for bad in (archive([("../unsafe",b"x")]),archive([("a",b"x"),("a",b"y")])):
            with self.assertRaises(ValueError):a.find_header(bad,a.sha(header))
        with self.assertRaises(ValueError):a.find_header(outer,a.sha(b"wrong"))
        with self.assertRaises(ValueError):a.find_header(outer,a.sha(header),budget=1)

    def test_header_parser_geometry(self):
        def arr(name,count):
            return ("static const na_s32 "+name+"[] = {"+("1,"*count)+"};\n").encode()
        header=b"#define APP_HIDDEN 32U\n"+arr("app_input_weights",32*784)+arr("app_output_weights",320)
        x,y=a.matrices(header,32)
        self.assertEqual((len(x),len(x[0]),len(y),len(y[0])),(32,784,10,32))
        with self.assertRaises(ValueError):a.matrices(header,1000)
        with self.assertRaises(ValueError):a.matrices(header.replace(b"1,",b"1;",1),32)


if __name__=="__main__":
    unittest.main()
