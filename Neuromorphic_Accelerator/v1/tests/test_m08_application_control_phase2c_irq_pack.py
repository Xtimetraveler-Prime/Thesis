"""Focused negative and exact-delta tests of the offline IRQ package gate."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_control_phase2c_irq_pack as p


class Phase2CIrqPack(unittest.TestCase):
    def test_wrong_native_original_refused(self):
        with self.assertRaises(ValueError):
            p.irq_original(b"not reviewed")

    def test_binding_only_pmu_delta(self):
        m={"outer_sha256":{"pmu":p.previous.PMU_SHA,"bit":"a"*64},
           "physical_authorized":False,"boot":[{"name":"same"}]}
        old={"binding":m,"binding_sha256":p.digest(m)}
        saved=copy.deepcopy(old)
        header=b"before "+p.c_bytes(old["binding_sha256"])+b" after"
        with patch.object(p.previous,"BINDING_SHA",old["binding_sha256"]), \
             patch.object(p.previous,"HEADER_SHA",p.q.sha(header)):
            new,h=p.rebind(old,header)
            self.assertEqual(old,saved)
            self.assertEqual(new["binding"]["outer_sha256"]["pmu"],p.PMU_SHA)
            self.assertEqual(h,header.replace(p.c_bytes(old["binding_sha256"]),p.c_bytes(new["binding_sha256"])))
            expected=copy.deepcopy(m);expected["outer_sha256"]["pmu"]=p.PMU_SHA
            self.assertEqual(new,{"binding":expected,"binding_sha256":p.digest(expected)})
            with self.assertRaises(ValueError):
                p.rebind(old,header+b"drift")
            bad=copy.deepcopy(old);bad["binding"]["physical_authorized"]=True
            with self.assertRaises(ValueError):
                p.rebind(bad,header)

    def test_rx_only_descriptor_and_timestamp(self):
        old={"binding":{},"binding_sha256":"a"*64}
        new={"binding":{},"binding_sha256":"b"*64}
        table=b"T"*192
        stamp=b"Built : 01:02:03, Dec 11 2026"
        base=(table+b"a"*32+stamp).ljust(61440,b"\0")
        target=base.replace(b"a"*32,b"b"*32).replace(b"01:02:03",b"02:02:03")
        with patch.object(p.pack.previous,"descriptor",side_effect=lambda m,h: bytes(h[:32],"ascii")), \
             patch.object(p.pack,"boot_table",return_value=table):
            self.assertEqual(p.rx_review(base,target,old,new)["unexpected_bytes"],0)
            for bad in (target[:-1]+b"x",target.replace(table,b"Q"*192),base):
                with self.assertRaises(ValueError):
                    p.rx_review(base,bad,old,new)

    def test_loader_only_two_payload_rows(self):
        pmu=b"p"*p.PMU_BYTES
        names=["pmufw.elf","bl31_load0.bin","bl31_load1.bin","a","b","c","d","fsbl.elf"]
        values={n:b"x" for n in names};values["pmufw.elf"]=pmu;values["bl31_load0.bin"]=b"r"*61440
        old=dict(values,**{"pmufw.elf":b"o","bl31_load0.bin":b"s"*61440})
        rows=[dict(name=n,bytes=len(old[n]),sha256=p.q.sha(old[n])) for n in names]
        addr=0x1000
        for row in rows[1:7]:
            row["address"]=addr;addr+=row["bytes"]
        runner=("# M08.5 distinct NPS1 Track A full1024 exact-read PMU snapshot, XSDB 2025.2.\n"+
                "\n".join("%s %d %s"%(r["name"],r["bytes"],r["sha256"]) for r in rows)).encode()
        m={"payloads":rows}
        with patch.object(p.prior,"RUNNER_SHA",p.q.sha(runner)), \
             patch.object(p.prior,"DDR_BYTES",addr-0x1000), \
             patch.object(p,"PMU_SHA",p.q.sha(pmu)):
            s,n=p.derive(runner,m,values,"elf","rev","binding")
            self.assertEqual(n["payloads"][2:],rows[2:])
            self.assertEqual(n["binding_sha256"],"binding")
            self.assertIn(p.q.sha(pmu).encode(),s)
            self.assertIn(p.q.sha(values["bl31_load0.bin"]).encode(),s)
            with self.assertRaises(ValueError):
                p.derive(runner,m,dict(values,a=b"drift"),"elf","rev","binding")


if __name__=="__main__":
    unittest.main()
