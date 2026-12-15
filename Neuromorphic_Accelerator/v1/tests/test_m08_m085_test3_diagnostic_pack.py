"""Source-only diagnostic pack negative tests; no native tools or board."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_diagnostic_pack as p

class DiagnosticPackTests(unittest.TestCase):
    def test_exact_native_and_prior_reject_alternates(self):
        for fn in (p.native_records,p.previous_records):
            with self.assertRaises(ValueError):fn(b"not accepted","bad")

    def test_payloads_replace_only_three_and_calculate_total(self):
        rows=[];prior={}
        for i,(name,addr) in enumerate(p.q.PAYLOAD_ADDRESSES.items()):
            data=bytes([i])*32
            row={"name":name,"bytes":len(data),"sha256":p.q.sha(data)}
            if addr is not None:row["address"]=addr
            rows.append(row);prior["payloads/"+name]=data
        prior["manifest.json"]=json.dumps({"payloads":rows}).encode()
        pmu=b"d"*882368
        with patch.object(p,"PMU_SHA",p.q.sha(pmu)):
            a,z,vs,total=p.payloads(prior,{"accepted_diagnostic_pmufw.elf":pmu},
                                   [(0x1000,b"x"*64,5),(0x2000,b"y"*128,6)])
            self.assertEqual(total,64+128+4*32)
            self.assertEqual({n for n in a if a[n]!=z[n]},
                             {"pmufw.elf","bl31_load0.bin","bl31_load1.bin"})
            for n in set(a)-{"pmufw.elf","bl31_load0.bin","bl31_load1.bin"}:
                self.assertEqual(vs[n],prior["payloads/"+n])
            with self.assertRaisesRegex(ValueError,"overlap"):
                p.payloads(prior,{"accepted_diagnostic_pmufw.elf":pmu},
                           [(0x1000,b"x"*64,5),(0x1000,b"y"*128,6)])
            prior["payloads/linux.dtb"]=b"bad"
            with self.assertRaises(ValueError):
                p.payloads(prior,{"accepted_diagnostic_pmufw.elf":pmu},[])

    def test_no_launch_mode_and_preserve_native_source_set(self):
        self.assertTrue(set(p.native.INPUTS)<=set(p.INPUTS))
        self.assertIn(p.TEST,p.INPUTS)
        self.assertEqual(len(p.LOADS),2)
        self.assertEqual(sum(row[2] for row in p.LOADS),135168)
        s=(ROOT/p.SELF).read_text()
        self.assertNotIn("host.run(",s)
        self.assertNotIn("reserve_attempt(",s)
        self.assertIn("host.check_xsdb()",s)

    def test_failure_receipt_no_smoke_on_bad_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"out";out.mkdir()
            with patch.object(p.q,"current_revision",return_value="bad"), \
                 patch.object(p.q,"git_bytes",side_effect=lambda rev,name:(ROOT/name).read_bytes()), \
                 patch.object(p,"find_archive",side_effect=ValueError("missing native")), \
                 patch.object(p.host,"check_xsdb") as smoke:
                self.assertEqual(p.preflight(Path(tmp),out),1)
                smoke.assert_not_called()
            data=p.q.records((out/p.ARCHIVE).read_bytes())
            result=json.loads(data["result.json"])
            self.assertEqual(result["stage"],"VERIFY_NATIVE")
            self.assertFalse(result["board_access"])
            self.assertFalse(result["boot_authorized"])
            self.assertFalse(result["xsdb_smoke_pass"])
