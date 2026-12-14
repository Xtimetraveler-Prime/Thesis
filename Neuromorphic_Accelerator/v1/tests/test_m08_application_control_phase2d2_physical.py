"""OBR-only matched package gate tests; no device access."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_control_phase2d2_physical as p


class Phase2D2Physical(unittest.TestCase):
    def test_wrong_native_original_refused(self):
        with patch.object(p.q,"records") as parse:
            with self.assertRaises(ValueError):p.validate(b"wrong","rev",None)
            parse.assert_not_called()

    def test_distinct_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            (base/p.previous.ATTEMPT).write_bytes(b"consumed")
            self.assertNotEqual(p.ATTEMPT,p.previous.ATTEMPT)
            r=json.loads(p.reserve(base,base/"new","rev"))
            self.assertTrue(r["fixed_route_polling"])
            self.assertEqual(r["ordered_reads_per_poll"],1)
            self.assertTrue(r["obr_only"])
            self.assertEqual(r["pack_sha256"],p.PACK_SHA)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"again","rev")
            self.assertEqual((base/p.previous.ATTEMPT).read_bytes(),b"consumed")

    def test_source_extent_refusal(self):
        with self.assertRaisesRegex(ValueError,"Phase 2D.1 physical source extent"):
            p.source_review({}, {}, "rev")

    def test_single_changed_payload(self):
        names=["pmufw.elf","fsbl.elf","bl31_load0.bin","bl31_load1.bin","bl33_load0.bin","linux_Image.bin","linux.dtb","initramfs.cpio"]
        original={n:b"x" for n in names}
        original["bl31_load0.bin"]=b"a"*61440
        values=dict(original,**{"bl31_load0.bin":b"b"*61440})
        rows=[dict(name=n,bytes=len(original[n]),sha256=p.q.sha(original[n])) for n in names]
        addr=0x1000
        for row in rows[2:]:
            row["address"]=addr;addr+=row["bytes"]
        runner=("# M08.5 distinct NPS1 Track A full1024 fixed-route A53 polling, XSDB 2025.2.\n"+
                "\n".join("%s %d %s"%(r["name"],r["bytes"],r["sha256"]) for r in rows)).encode()
        m=dict(payloads=rows,physical_release=False,boot_authorized=False,arm_authorized=False)
        with patch.object(p.previous,"RUNNER_SHA",p.q.sha(runner)), \
             patch.object(p.previous,"RX_SHA",p.q.sha(original["bl31_load0.bin"])), \
             patch.object(p,"RX_SHA",p.q.sha(values["bl31_load0.bin"])), \
             patch.object(p,"DDR_BYTES",addr-0x1000):
            new,manifest=p.derive(runner,m,values)
            self.assertEqual([r["name"] for r,z in zip(rows,manifest["payloads"]) if r!=z],["bl31_load0.bin"])
            self.assertEqual(manifest["exchanges_per_live"],96)
            self.assertFalse(manifest["physical_release"])
            self.assertIn(p.q.sha(values["bl31_load0.bin"]).encode(),new)
            with self.assertRaises(ValueError):p.derive(runner,m,dict(values,**{"pmufw.elf":b"y"}))
            with self.assertRaises(ValueError):p.derive(runner,m,dict(values,**{"bl31_load1.bin":b"y"}))

    def test_eighth_guard_missing_changed_and_immutable(self):
        phys={"attempt.json":b"eighth","manifest.json":b"{}","binding/binding.json":b"b",
              p.q.RUNNER:b"r","verified_bundle/"+p.q.BIT:b"bit"}
        old={"binding/binding.json":b"b",p.q.RUNNER:b"r",p.q.BIT:b"bit"}
        phys["accepted_"+p.previous.candidate.ARCHIVE]=b"old"
        guards={"g%d"%i:bytes([i]) for i in range(7)}
        phys.update(guards)
        m={"payloads":[]}
        phys["manifest.json"]=json.dumps(m).encode()
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp);path=base/"old";path.write_bytes(b"old")
            with patch.object(p,"find_archive",return_value=path), \
                 patch.object(p.candidate.s,"physical_receipt",return_value=phys), \
                 patch.object(p.previous,"baseline_bytes",return_value=(guards,)), \
                 patch.object(p.previous,"validate",return_value=(old,m,{},"ref")), \
                 patch.object(p.q,"exact",side_effect=lambda v,*args:v):
                with self.assertRaises(FileNotFoundError):p.baseline_bytes(base,"rev")
                (base/p.previous.ATTEMPT).write_bytes(b"eighth")
                self.assertEqual(len(p.baseline_bytes(base,"rev")[-1]),8)
                self.assertEqual(len(guards),7)
                (base/p.previous.ATTEMPT).write_bytes(b"wrong")
                with self.assertRaisesRegex(ValueError,"Phase 2D.1 guard drift"):
                    p.baseline_bytes(base,"rev")


if __name__=="__main__":unittest.main()
