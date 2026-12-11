"""Phase 2B native gate tests (no vendor tool or physical access)."""
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_phase2_pmu_native as p

def elf(addr=0xffdc0000,ms=8,flags=7,entry=0xffdc0000):
    data=bytearray(88)
    data[:7]=b"\x7fELF\x01\x01\x01"
    struct.pack_into("<HHIIIIIHHHHHH",data,16,2,189,1,entry,52,0,0,52,32,1,0,0,0)
    struct.pack_into("<8I",data,52,1,84,addr,addr,4,ms,flags,4)
    data[84:]=b"abcd"
    return bytes(data)

class Phase2PmuNativeTests(unittest.TestCase):
    def test_load_materialization_and_bounds(self):
        e,segs=p.loads(elf())
        self.assertEqual(e,0xffdc0000)
        self.assertEqual(segs,[(e,b"abcd"+bytes(4),7,4)])
        for raw in (elf(addr=0xffdbfffc),elf(addr=0xffddfffc),elf(ms=3),elf(flags=6),elf(entry=0xffdc0010)):
            with self.assertRaises(ValueError):p.loads(raw)

    def test_source_transform_exact_anchors(self):
        raw=(b"static uint32_t M085Test3ReadWord(uint32_t address)\n{\n    return XPfw_Read32(address);\n}\n"
             b"return m085_t3_final_record(M085Test3ReadWord);\n")
        with self.assertRaises(ValueError):p.specialize(raw)
        with patch.object(p.q,"exact",side_effect=lambda b,*a:b):
            out=p.specialize(raw)
            self.assertEqual(out.count(b"XPfw_Read32("),35)
            self.assertIn(b"return M085Test3FinalRecordFast();",out)
            with self.assertRaises(ValueError):p.specialize(raw+raw)

    def test_build_log_actual_compile_link(self):
        log=("Vitis v2025.2\nBuilding C object xpfw_mod_pm.c.obj\n"
             "Linking C executable m085_pmu_app.elf\nBuild Finished successfully\n"
             "M085_EXISTING_PATCHED_PMU_BUILD_RETURNED\nexit=0\n")
        self.assertTrue(p.build_log_ok(log))
        for bad in (log.replace("xpfw_mod_pm.c.obj","other.c.obj"),
                    log.replace("Linking C executable","not linking"),log.replace("exit=0","exit=1"),
                    log.replace("Build Finished successfully","error: failed")):
            self.assertFalse(p.build_log_ok(bad))

    def test_audit_source_drift(self):
        old={"receipt/expected_app_hashes.json":json.dumps({p.PM:p.OLD_SHA}).encode()}
        with self.assertRaises(ValueError):p.admission(old,{})
        manifest={p.PM:p.OLD_SHA,**{"src/mock%d.c"%i:"x" for i in range(154)}}
        old["receipt/expected_app_hashes.json"]=json.dumps(manifest).encode()
        with self.assertRaises(ValueError):p.admission(old,{})

    def test_workspace_exact_variants_and_no_mutation(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            app=Path(tmp);(app/"src").mkdir()
            elf=app/"pmu.elf";elf.write_bytes(b"baseline")
            key=p.PM
            (app/key).write_bytes(b"original")
            expected={key:p.q.sha(b"original")}
            old={"receipt/test3_pmufw.elf":b"baseline"}
            self.assertEqual(p.workspace_admission(app,old,expected,app,elf,False)[0],"accepted_test3")
            (app/key).write_bytes(b"changed")
            elf.write_bytes(b"other")
            with self.assertRaises(RuntimeError):p.workspace_admission(app,old,expected,app,elf,False)
            manifest={key:p.q.sha(b"changed")}
            original=p.FF_CHANGED
            with patch.object(p,"FF_CHANGED",manifest), \
                 patch.object(p,"find_archive",return_value=elf), \
                 patch.object(p,"first_fault_sources",return_value=(manifest,{key:b"original"},b"other")):
                self.assertEqual(p.workspace_admission(app,old,expected,app,elf,True)[0],"accepted_first_fault")
                self.assertEqual((app/key).read_bytes(),b"changed")
                self.assertEqual(elf.read_bytes(),b"other")
                elf.write_bytes(b"unexpected")
                with self.assertRaises(ValueError):p.workspace_admission(app,old,expected,app,elf,True)
                (app/"src/extra.c").write_bytes(b"unknown")
                with self.assertRaises(RuntimeError):p.workspace_admission(app,old,expected,app,elf,True)
            self.assertEqual(p.FF_CHANGED,original)

    def test_first_fault_wrong_archive_refused(self):
        with patch.object(p.q,"records") as records:
            with self.assertRaises(ValueError):p.first_fault_sources(b"wrong",{}, {})
            records.assert_not_called()

if __name__=="__main__":unittest.main()
