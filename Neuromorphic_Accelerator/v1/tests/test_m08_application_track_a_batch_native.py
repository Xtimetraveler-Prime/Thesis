"""Offline checks of four-frame binding, linked objects, and loader derivation."""
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_batch_native as n


class BatchNativeTests(unittest.TestCase):
    def test_wrong_original_refused_before_parsing(self):
        with patch.object(n.q,"records") as records:
            with self.assertRaisesRegex(ValueError,"accepted four-frame input original"):
                n.batch_records(b"bad",b"bad","rev",{}, {})
            records.assert_not_called()

    def test_linked_binding_objects_and_geometry(self):
        rows=[{"base":a,"bytes":i+1,"sha256":n.q.sha(bytes([i]))}
              for i,a in enumerate((0x2000000,0x6000000,0x6200000,0x8000000))]
        boot=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4) for r in rows)
        desc=bytes.fromhex(n.BINDING_SHA)+struct.pack("<IIIIQQ",32,8,1,4608,0x7fe00000,0x100000)
        rx=(boot+desc).ljust(57344,b"\0")
        segments=[(0x1000,rx,5),(0xf000,bytes(126976),6)]
        with patch.object(n.native,"load_segments",return_value=segments):
            self.assertEqual(n.check_linked(b"elf",{"boot":rows}),segments)
        for bad in ([(0x1000,rx,7),segments[1]],
                    [(0x1000,bytes(57344),5),segments[1]],
                    [(0x1000,(boot+boot+desc).ljust(57344,b"\0"),5),segments[1]]):
            with patch.object(n.native,"load_segments",return_value=bad),self.assertRaises(ValueError):
                n.check_linked(b"elf",{"boot":rows})

    def test_exact_aligned_loader_changes(self):
        old={}
        for name,addr in n.pack.ADDR.items():
            size={"bl31_load0.bin":57344,"bl31_load1.bin":126976,
                  "bl33_load0.bin":152,"linux_Image.bin":5242880,
                  "linux.dtb":46312,"initramfs.cpio":3356}.get(name,4)
            old[name]=bytes(size)
        rows=[]
        for name,data in old.items():
            r={"name":name,"bytes":len(data),"sha256":n.q.sha(data)}
            if n.pack.ADDR[name] is not None:r["address"]=n.pack.ADDR[name]
            rows.append(r)
        loader=("# M08.5 distinct NPS1 Track A application candidate, XSDB 2025.2.\n"+n.pack.GATE+
            "\n".join("%s %d %s"%(r["name"],r["bytes"],r["sha256"]) for r in rows)+
            "\nmwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n    nps1_wait $uart\n").encode()
        vals=dict(old,**{"linux_Image.bin":bytes(5308416),"initramfs.cpio":b"x"*3356})
        with patch.object(n.physical,"transport",return_value=(loader,old,{"payloads":rows})):
            runner,new=n.derive({}, {},vals)
            self.assertIn(n.batch.gate().encode(),runner)
            self.assertNotIn(n.pack.GATE.encode(),runner)
            self.assertIn(n.q.sha(vals["linux_Image.bin"]).encode(),runner)
            self.assertEqual(sum(r["bytes"] for r in new if "address" in r),n.DDR_BYTES)
            self.assertEqual(runner.count(b"mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"),1)
            for bad in (dict(vals,**{"linux.dtb":bytes(46310)}),
                        dict(vals,**{"linux_Image.bin":bytes(5308420)})):
                with self.assertRaises(ValueError):n.derive({}, {},bad)

    def test_dt_or_bl33_change_refused(self):
        l={"application_disabled.dtb":b"dt","initramfs.cpio":b"1234","bl33.elf":b"elf","bl33.bin":b"raw"}
        old={"initramfs.cpio":b"abcd","bl33.elf":b"elf","bl33.bin":b"raw"}
        with patch.object(n,"DISABLED_DT_SHA",n.q.sha(b"dt")):
            for bad in (dict(l,**{"application_disabled.dtb":b"bad"}),
                        dict(l,**{"initramfs.cpio":b"123"}),
                        dict(l,**{"bl33.bin":b"new"}),
                        dict(l,**{"bl33.elf":b"new"})):
                with self.assertRaisesRegex(ValueError,"unchanged DT/BL33"):
                    n.new_binding(bad,old,b"bit")


if __name__=="__main__":unittest.main()
