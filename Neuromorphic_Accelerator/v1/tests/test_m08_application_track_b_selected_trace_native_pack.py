"""Source-only selected offline transport tests; no actual XSDB."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_selected_trace_native_pack as p

class SelectedPackTests(unittest.TestCase):
    def fixture(self):
        lengths=dict(zip(p.NAMES,(876036,417328,57344,126976,152,8978432,46312,3372)))
        old={};values={}
        for name,key in p.NAMES.items():
            v=bytes(lengths[name]);values[key]=v
            old[name]=dict(bytes=len(v),sha256=p.q.sha(v))
            if p.ADDR[name] is not None:old[name]["address"]=p.ADDR[name]
        raw=("# M08.5 distinct NPS1 Track B trace-one application candidate, XSDB 2025.2.\n"+
            "\n".join("%s %d %s"%(name,r["bytes"],r["sha256"]) for name,r in old.items())+
            "\nmwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n    nps1_wait $uart\n").encode()
        return raw,old,values

    def test_selected_exact_delta(self):
        raw,old,values=self.fixture()
        key=p.NAMES["linux_Image.bin"]
        values[key]=b"x"+values[key][1:]
        runner,rows=p.derive(raw,old,values)
        self.assertIn(b"selected ordinal1023",runner)
        self.assertEqual(len(rows),8)
        self.assertEqual(sum(r["bytes"] for r in rows if "address" in r),9212588)
        self.assertIn(p.q.sha(values[key]).encode(),runner)
        self.assertNotIn(old["linux_Image.bin"]["sha256"].encode(),runner)

    def test_refuse_changed_outer_or_geometry(self):
        raw,old,values=self.fixture()
        for name in ("fsbl.elf","linux.dtb","initramfs.cpio"):
            key=p.NAMES[name]
            with self.assertRaises(ValueError):p.derive(raw,old,dict(values,**{key:b"x"+values[key][1:]}))
        key=p.NAMES["bl31_load0.bin"]
        with self.assertRaises(ValueError):p.derive(raw,old,dict(values,**{key:values[key]+bytes(4)}))
        with self.assertRaises(ValueError):p.derive(raw+b"\nmwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n",old,values)

if __name__=="__main__":unittest.main()
