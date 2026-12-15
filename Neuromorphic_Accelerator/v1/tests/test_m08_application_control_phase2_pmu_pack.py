"""Offline binding and package invariants; no compiler or board."""
from pathlib import Path
import copy
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_phase2_pmu_pack as p

class Phase2PmuPackTests(unittest.TestCase):
    def test_wrong_native_original_refused(self):
        with patch.object(p.q,"records") as read:
            with self.assertRaises(ValueError):p.pmu_original(b"bad")
            read.assert_not_called()

    def test_binding_only_delta(self):
        rec={"binding_sha256":p.pack.BINDING_SHA,"binding":{
            "outer_sha256":{"pmu":p.pmu.prior.PMU_SHA,"fsbl":"unchanged"},
            "boot":[{"sha256":"unchanged"}],"physical_authorized":False}}
        original=copy.deepcopy(rec)
        c=lambda s: ",".join("0x"+s[i:i+2] for i in range(0,64,2)).encode()
        header=b"prefix"+c(p.pack.BINDING_SHA)+b"suffix"
        with patch.object(p.q,"sha",side_effect=[p.pack.BINDING_SHA,p.BINDING_SHA]), \
             patch.object(p.q,"exact",side_effect=lambda v,*args:v):
            new,h=p.rebind(rec,header)
        self.assertEqual(rec,original)
        self.assertEqual(new["binding"]["boot"],rec["binding"]["boot"])
        self.assertEqual(new["binding"]["outer_sha256"]["pmu"],p.PMU_SHA)
        self.assertEqual(h,b"prefix"+c(p.BINDING_SHA)+b"suffix")
        with self.assertRaises(ValueError):p.rebind(rec,b"bad")

    def test_rx_refuses_any_other_byte_change(self):
        a=b"a"*64;b=b"b"*64;table=b"c"*192
        timestamp=b"Built : 12:34:56, Dec 11 2026"
        before=(a+table+timestamp).ljust(61440,b"\0")
        after=before.replace(a,b,1)
        with patch.object(p.pack.previous,"descriptor",side_effect=lambda obj,digest:a if digest==p.pack.BINDING_SHA else b), \
             patch.object(p.pack,"boot_table",return_value=table):
            self.assertEqual(p.rx_review(before,after,{}, {})["unexpected_bytes"],0)
            with self.assertRaises(ValueError):p.rx_review(before,after[:-1]+b"x",{}, {})
            with self.assertRaises(ValueError):p.rx_review(before,b"",{}, {})

    def test_loader_only_pmu_and_rx(self):
        names=("pmufw.elf","fsbl.elf","bl31_load0.bin","bl31_load1.bin","bl33_load0.bin","linux_Image.bin","linux.dtb","initramfs.cpio")
        sizes=(876036,416976,61440,126976,152,6356992,46312,3332)
        addr=(None,None,4096,65536,134217728,33554432,100663296,102760448)
        values={n:bytes(z) for n,z in zip(names,sizes)}
        rows=[dict(name=n,bytes=z,sha256=p.q.sha(values[n]),**({"address":a} if a is not None else {})) for n,z,a in zip(names,sizes,addr)]
        runner=("# M08.5 distinct NPS1 Track A full1024 control snapshot, XSDB 2025.2.\n"+
            "\n".join("%s %d %s"%(r["name"],r["bytes"],r["sha256"]) for r in rows)).encode()
        values["pmufw.elf"]=bytes(p.PMU_BYTES)
        values["bl31_load0.bin"]=b"x"*61440
        with patch.object(p.q,"exact",side_effect=lambda v,*args:v):
            new,m=p.derive(runner,{"payloads":rows},values,"elf","rev")
        self.assertEqual(m["payloads"][1],rows[1])
        self.assertEqual(m["payloads"][3:],rows[3:])
        self.assertEqual(m["payloads"][0]["bytes"],p.PMU_BYTES)
        self.assertIn(b"exact-read PMU snapshot",new)
        with self.assertRaises(ValueError):p.derive(b"bad",{"payloads":rows},values,"elf","rev")

if __name__=="__main__":unittest.main()
