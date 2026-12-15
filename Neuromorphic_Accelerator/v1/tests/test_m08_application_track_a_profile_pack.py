"""Source-only exact profiling package tests; no physical execution."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_profile_pack as p


def bindings():
    old={"schema":"NPS1_BOOT_BINDING_V1","hidden":32,"lanes":8,"trace":0,"window":4608,
        "base":0x7fe00000,"reservation":0x100000,"physical_authorized":False,
        "workload_header_sha256":p.pn.ex.HEADER_SHA,
        "outer_sha256":{"bitstream":p.BIT_SHA,
            "pmu":"8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f",
            "fsbl":"8a10584728cda8438194e93894fb5a4ca44fc723e272002b8c24af01f70fab21"},
        "boot":[{"name":n,"base":base,"bytes":size,"sha256":sha} for n,base,size,sha in (
            ("image",0x02000000,6160384,p.pn.ex.IMAGE_SHA),
            ("dtb",0x06000000,46310,p.old.DT_SHA),
            ("initrd",0x06200000,3332,p.old.previous.INITRD_SHA),
            ("bl33",0x08000000,152,"e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb"))]}
    new=copy.deepcopy(old)
    new["boot"][0].update(bytes=p.IMAGE_BYTES,sha256=p.IMAGE_SHA)
    new["boot"][2]["sha256"]=p.INITRD_SHA
    return old,new


def rx(b,digest,stamp):
    raw=p.boot_table(b)+p.previous.descriptor(b,digest)+stamp
    return raw+bytes(57344-len(raw))


class ProfilePackTests(unittest.TestCase):
    def test_binding_and_rx_exact_delta(self):
        old,new=bindings()
        a=rx(old,p.previous.BINDING_SHA,b"Built : 01:02:03, Dec 10 2026")
        b=rx(new,p.BINDING_SHA,b"Built : 12:13:14, Dec 11 2026")
        result=p.rx_review(a,b,new)
        self.assertEqual(result["unexpected_bytes"],0)
        self.assertGreater(result["changed_bytes"],0)
        self.assertEqual(p.rx_review(a,b[:-1]+b"x",new)["unexpected_bytes"],1)
        with self.assertRaises(ValueError):p.rx_review(a,b[:-1],new)
        with self.assertRaises(ValueError):p.rx_review(a,b.replace(bytes.fromhex(p.BINDING_SHA),bytes(32)),new)

    def test_linked_objects(self):
        old,new=bindings()
        a=rx(new,p.BINDING_SHA,b"Built : 01:02:03, Dec 11 2026")
        segs=[(0x1000,a,5),(0xf000,bytes(126976),6)]
        with patch.object(p.native,"load_segments",return_value=segs):
            self.assertEqual(p.linked(b"elf",new),segs)
        with patch.object(p.native,"load_segments",return_value=[(0x1000,a[:-1],5),segs[1]]):
            with self.assertRaises(ValueError):p.linked(b"elf",new)
        with patch.object(p.native,"load_segments",return_value=[(0x1000,a[:-32]+bytes.fromhex(p.previous.BINDING_SHA),5),segs[1]]):
            with self.assertRaises(ValueError):p.linked(b"elf",new)

    def test_loader_and_staging_growth(self):
        # Actual gate and exact loader delta anchors; synthetic payloads only.
        values={n:bytes(size) for n,size in (("pmufw.elf",8),("fsbl.elf",8),
            ("bl31_load0.bin",57344),("bl31_load1.bin",126976),("bl33_load0.bin",152),
            ("linux_Image.bin",6160384),("linux.dtb",46312),("initramfs.cpio",3332))}
        bit=bytes(7797842)
        rows=[];lines=["# M08.5 distinct NPS1 Track A full1024 trace-off, XSDB 2025.2.",
                      p.pn.recovery.recovery_gate()]
        for n,v in values.items():
            row=dict(name=n,bytes=len(v),sha256=p.q.sha(v))
            if p.pack.ADDR[n] is not None:row["address"]=p.pack.ADDR[n]
            rows.append(row);lines.append("%s %d %s"%(n,len(v),p.q.sha(v)))
        lines+=["mwr -bypass-cache-sync 0xfffe9e80 0x4d303835","    nps1_wait $uart",""]
        runner="\n".join(lines).encode()
        baseline={p.q.RUNNER:runner,p.q.BIT:bit,"manifest.json":json.dumps({"payloads":rows}).encode()}
        new=dict(values,**{"linux_Image.bin":bytes(p.IMAGE_BYTES),"initramfs.cpio":b"x"+bytes(3331)})
        gate=p.pn.uart_gate(p.pn.recovery.recovery_gate()).encode()
        with patch.object(p.live,"RUNNER_SHA",p.q.sha(runner)),patch.object(p,"BIT_SHA",p.q.sha(bit)), \
             patch.object(p,"IMAGE_SHA",p.q.sha(new["linux_Image.bin"])),patch.object(p,"INITRD_SHA",p.q.sha(new["initramfs.cpio"])):
            out,rows=p.derive(baseline,new,bit,gate)
            self.assertIn(gate,out)
            self.assertIn(b"6356992",out)
            self.assertEqual(sum(r["bytes"] for r in rows if "address" in r),6591108)
            with self.assertRaises(ValueError):p.derive(baseline,new,bit,gate+b"\n")
            with self.assertRaises(ValueError):p.derive(baseline,dict(new,**{"linux.dtb":b"x"+bytes(46311)}),bit,gate)
            with self.assertRaises(ValueError):p.derive(baseline,dict(new,**{"linux_Image.bin":bytes(6160384)}),bit,gate)

    def test_refuse_unreviewed_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):p.verify_native(b"wrong",{},{},"bad",Path(tmp))


import tempfile

if __name__=="__main__":unittest.main()
