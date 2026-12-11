"""Actual host C protocol, source patch shape and native receipt refusal."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_pmu_patch as pp
import m08_m085_test3_pmu_native as pn
from m08_m085_boot_integration_review import git_blob

class Test3LifetimeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"host C compiler required")
    def test_real_protocol(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"lifetime"
            r=subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                "-I",str(ROOT/"firmware/boot"),str(ROOT/"tests/m08_m085_test3_lifetime_test.c"),
                "-o",str(exe)],capture_output=True,text=True,timeout=30)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            r=subprocess.run([str(exe)],capture_output=True,text=True,timeout=10)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertEqual(r.stdout,"M085_TEST3_LIFETIME_PASS cases=57\n")

    def test_core_observation_precedes_original_dispatch(self):
        src=(b"XStatus XPfw_CoreDispatchEvent(u32 EventId)\n{\n"
             b"\tu32 CallCount = 0U;\n\tif ((CorePtr != NULL) && (EventId < XPFW_EV_MAX)) {\n"
             b"VENDOR_EVENT();\n}\n}\n\t\t\t/* Dispatch based on IPI ID (MSB 16 bits of Word-0) of the module */\n"
             b"VENDOR_IPI();\n")
        with patch.dict(pp.PINS,{"xpfw_core.c":git_blob(src)}):
            result=pp.patch_core(src)
            self.assertLess(result.index(b"M085Test3ObserveEvent(EventId)"),result.index(b"VENDOR_EVENT"))
            self.assertLess(result.index(b"M085Test3ObserveIpi(IpiNum"),result.index(b"VENDOR_IPI"))
            self.assertEqual(result.count(b"VENDOR_EVENT"),1)
            self.assertEqual(result.count(b"VENDOR_IPI"),1)
            with self.assertRaises(ValueError):pp.patch_core(src+b"x")

    def test_common_original_actions_preserved_and_failure_sticky(self):
        actions=b''.join(b'\t\tXPfw_Printf(DEBUG_DETAILED,"Common: Set error action for "\n' for _ in range(5))
        src=(b"static const XPfw_Module_t *CommonModPtr;\nstatic void CheckFsblCompletion(void)\n{\n"+
             actions+b"\t\tStatus = XPfw_CoreRemoveTask(CommonModPtr, (u32)CHECK_FSBL_COMPLETION,\n"
             b"\t\t\t\t&CheckFsblCompletion);\n}\nstatic void CommonCfgInit(\n")
        with patch.dict(pp.PINS,{"xpfw_mod_common.c":git_blob(src)}):
            result=pp.patch_common(src)
            self.assertEqual(result.count(b"Common: Set error action for "),5)
            self.assertEqual(result.count(b"M085Test3CommonFailed = 1U;"),6)
            self.assertIn(b"if (!M085Test3CommonFailed && Status == XST_SUCCESS)",result)

    def test_native_success_requires_all_three_objects_and_link(self):
        log=("Vitis v2025.2\nM085_EXISTING_PATCHED_PMU_BUILD_RETURNED\n"
             "Build Finished successfully\n"+
             "".join("Building C object app/"+n+".obj\n" for n in pp.PATCHES)+
             "Linking C executable m085_pmu_app.elf\nexit=0\n")
        self.assertTrue(pn.successful_build(log))
        for name in pp.PATCHES:
            self.assertFalse(pn.successful_build(log.replace("Building C object app/"+name+".obj\n","")))
        self.assertFalse(pn.successful_build(log.replace("exit=0","exit=1")))
        self.assertFalse(pn.successful_build(log.replace("exit=0","FAILED: broken\nexit=0")))

    def test_no_existing_firmware_activation(self):
        for name in ("m085_csr_probe_svc.c","m085_custom_svc.c","custom_pkg.mk"):
            s=(ROOT/"firmware/tfa2025_2"/name).read_text()
            self.assertNotIn("m085_test3_lifetime",s)
        self.assertIn("M085Test3ObserveEvent",pp.PM_ADAPTER)
        self.assertNotIn("PmKillBoardPower",pp.PM_ADAPTER)
        self.assertNotIn("mmio_write",pp.PM_ADAPTER)
