"""Offline synthetic native package admission; no board or cross-build."""
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_packed_live_pack as n


class PackedLivePackTests(unittest.TestCase):
    def test_export_refusal(self):
        with patch.object(n.q,"records") as records:
            with self.assertRaises(ValueError):
                n.verify_export(b"wrong",{},{},{},{},"rev")
            records.assert_not_called()

    def test_linked_descriptor_and_wrong_trace(self):
        prep=n.native.prep
        _,b,digest=prep.package_header(prep.fmt.Layout(32,8,False),
            {x[0]:b"payload" for x in prep.BOOT},{k:"aa"*32 for k in prep.OUTER},"bb"*32)
        desc=bytes.fromhex(digest)+struct.pack("<IIIIQQ",32,8,0,4608,0x7fe00000,0x100000)
        boot=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4) for r in b["boot"])
        rx=(desc+boot).ljust(57344,b"\0");rw=bytes(126976)
        good=[(0x1000,rx,5),(0xf000,rw,6)]
        with patch.object(n,"BINDING_SHA",digest),patch.object(n.native,"load_segments",return_value=good) as load:
            self.assertEqual(n.linked(b"elf",b),good)
            wrong=dict(b,trace=1)
            with self.assertRaises(ValueError):n.linked(b"elf",wrong)
            for bad in (rx.replace(desc,desc[:40]+struct.pack("<I",1)+desc[44:]),
                        rx.replace(boot,bytes(192)),rx[:-64]+desc):
                load.return_value=[(0x1000,bad,5),(0xf000,rw,6)]
                with self.assertRaises(ValueError):n.linked(b"elf",b)

    def test_machine_delta_and_listing_refusal(self):
        a=b"  1000: 7100041f cmp w0, #1\n  1004: d65f03c0 ret\n"
        b=a.replace(b"7100041f",b"7100001f")
        old={"bl31.elf":b"old","bl31_disassembly.txt":a}
        with patch.object(n.native.old,"code_words",return_value=2) as checked:
            delta=n.machine_delta(b"new",b,old)
            self.assertEqual(delta["changed_words"],1)
            self.assertEqual(delta["differences"],[{"address":"0x1000","before":"7100041f","after":"7100001f"}])
            self.assertTrue(delta["independent_review_required"])
            with self.assertRaises(ValueError):n.machine_delta(b"new",b+b,old)
            checked.return_value=1
            with self.assertRaises(ValueError):n.machine_delta(b"new",b,old)

    def test_rx_delta_strict(self):
        old=bytes.fromhex(n.previous.BINDING_SHA)+bytes.fromhex(n.ex.previous.IMAGE_SHA)+b"Built : 05:54:09, Dec 11 2026"
        new=bytes.fromhex(n.BINDING_SHA)+bytes.fromhex(n.ex.IMAGE_SHA)+b"Built : 07:55:09, Dec 11 2026"
        old=old.ljust(57344,b"\0");new=new.ljust(57344,b"\0")
        binding={"boot":[{"sha256":n.ex.IMAGE_SHA}]}
        self.assertEqual(n.rx_review(old,new,binding)["unexpected_bytes"],0)
        self.assertEqual(n.rx_review(old,new[:-1]+b"x",binding)["unexpected_bytes"],1)
        with self.assertRaises(ValueError):n.rx_review(old,new.replace(b"Built",b"Other"),binding)

    def test_loader_identity_delta_and_unchanged_payloads(self):
        sizes={"bl31_load0.bin":57344,"bl31_load1.bin":126976,"bl33_load0.bin":152,
               "linux_Image.bin":6160384,"linux.dtb":46312,"initramfs.cpio":3332}
        vals={k:bytes(sizes.get(k,4)) for k in n.pack.NAMES}
        rows=[]
        for k,v in vals.items():
            a={"name":k,"bytes":len(v),"sha256":n.q.sha(v)}
            if n.pack.ADDR[k] is not None:a["address"]=n.pack.ADDR[k]
            rows.append(a)
        oldbit=bytes(7797842);bit=b"x"*7797842
        raw=("# M08.5 distinct NPS1 Track A full1024 trace-off, XSDB 2025.2.\n"+
             n.old.recovery.recovery_gate()+"\nm085_check_file $bit 7797842 "+n.q.sha(oldbit)+"\n"+
             "\n".join("%s %d %s"%(r["name"],r["bytes"],r["sha256"]) for r in rows)+
             "\nmwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n    nps1_wait $uart\n").encode()
        baseline={n.q.RUNNER:raw,n.q.BIT:oldbit,"manifest.json":json.dumps({"payloads":rows}).encode()}
        values=dict(vals,**{"bl31_load0.bin":b"y"*57344,"linux_Image.bin":b"z"*6160384})
        with patch.object(n.live,"RUNNER_SHA",n.q.sha(raw)),patch.object(n.previous,"BIT_SHA",n.q.sha(oldbit)),patch.object(n,"BIT_SHA",n.q.sha(bit)):
            runner,derived=n.derive(baseline,values,bit)
            self.assertIn(n.q.sha(bit).encode(),runner)
            self.assertNotIn(n.q.sha(oldbit).encode(),runner)
            self.assertEqual({a["name"] for a,b in zip(derived,rows) if a!=b},{"bl31_load0.bin","linux_Image.bin"})
            self.assertEqual(sum(r["bytes"] for r in derived if "address" in r),6394500)
            for bad in (dict(values,**{"linux.dtb":b"x"*46312}),dict(values,**{"bl31_load1.bin":b"x"*126976}),
                        dict(values,**{"linux_Image.bin":bytes(6160380)})):
                with self.assertRaises(ValueError):n.derive(baseline,bad,bit)
            with self.assertRaises(ValueError):n.derive(baseline,values,oldbit)


if __name__=="__main__":
    unittest.main()
