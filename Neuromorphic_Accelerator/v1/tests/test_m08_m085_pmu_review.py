"""Evidence discrimination for explicit native PMU builds; no vendor emulation."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_pmu_review as pmu

def elf(machine=189,kind=2,encoding=1,klass=1):
    b=bytearray(52)
    b[:6]=b"\x7fELF"+bytes((klass,encoding))
    struct.pack_into(("<" if encoding==1 else ">")+"HH",b,16,kind,machine)
    return bytes(b)

class PmuReviewTests(unittest.TestCase):
    def test_microblaze_executable_header(self):
        for endian in (1,2):
            self.assertTrue(pmu.is_microblaze_elf(elf(encoding=endian)))
        for data in (b"",b"\x7fELF",elf(machine=183),elf(kind=1),elf(klass=2)):
            self.assertFalse(pmu.is_microblaze_elf(data))

    def test_qemu_resource_does_not_qualify(self):
        with tempfile.TemporaryDirectory() as t:
            ws=Path(t)
            q=ws/"m085_pmu_platform/resources/qemu"
            q.mkdir(parents=True)
            (q/"pmufw.elf").write_bytes(elf())
            with self.assertRaisesRegex(RuntimeError,"explicit PMU app"):
                pmu.identify_app(ws)
            (ws/"m085_pmu_app").mkdir()
            with self.assertRaisesRegex(RuntimeError,"no unique native PMU"):
                pmu.identify_app(ws)

    def test_only_exact_native_mapping(self):
        with tempfile.TemporaryDirectory() as t:
            ws=Path(t)
            app=ws/"m085_pmu_app"
            src=app/"src/pm_core.c"
            src.parent.mkdir(parents=True)
            src.write_text("/* test fixture */\n")
            build=app/"build"
            build.mkdir()
            (build/"CMakeCache.txt").write_text("test fixture\n")
            db=build/"compile_commands.json"
            db.write_text(json.dumps([{"directory":str(build),"file":str(src),
                                       "command":"fixture compiler command"}]))
            image=build/"zynqmp_pmufw.elf"
            image.write_bytes(elf())
            self.assertEqual(pmu.identify_app(ws),(src,image,db))
            image.write_bytes(elf(machine=183))
            with self.assertRaises(RuntimeError):
                pmu.identify_app(ws)
            image.write_bytes(elf())
            other=build/"other.elf"
            other.write_bytes(elf())
            with self.assertRaises(RuntimeError):
                pmu.identify_app(ws)
            other.unlink()
            outside=ws/"pm_core.c"
            outside.write_text("/* wrong source */")
            db.write_text(json.dumps([{"directory":str(build),"file":str(outside)}]))
            with self.assertRaises(RuntimeError):
                pmu.identify_app(ws)

    def test_explicit_build_only_scope(self):
        v=(ROOT/"scripts/m08_m085_vitis_pmu_app.py").read_text()
        for token in ('cpu="psu_pmu_0"','template="zynqmp_pmufw"',
                      'no_boot_bsp=True','platform.list_domains()', 'app.build()'):
            self.assertIn(token,v)
        s=(ROOT/"scripts/m08_m085_pmu_review.py").read_text()
        self.assertIn("patch_pm_core(original)",s)
        self.assertIn('if sha(data)!=ACCEPTED_XSA',s)
        self.assertIn("baseline_app_sources",s)
        self.assertIn('"physical_release":False,"arm_enabled":False',s)
        self.assertNotIn("program_hw_devices",s)
        self.assertNotIn("write_hw_platform",s)
        self.assertNotIn("launch_runs",s)
        self.assertEqual(pmu.ACCEPTED_XSA,
                         "3a89e0a490042b7413d7628b6aa681c94050416c7c208b3524af105bb5ae49bd")
