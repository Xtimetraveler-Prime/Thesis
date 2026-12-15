"""Actual host C fault capture; vendor patch placement and native gate."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_first_fault_native as f

class FirstFaultTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"host C required")
    def test_actual_fault_latch_and_terminal_queries(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"fault"
            p=subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                "-I",str(ROOT/"firmware/boot"),str(ROOT/f.CTEST),"-o",str(exe)],
                capture_output=True,text=True,timeout=30)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            p=subprocess.run([str(exe)],capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertEqual(p.stdout,"M085_TEST3_FIRST_FAULT_PASS\n")

    def test_vendor_hook_before_ack_and_original_actions_retained(self):
        em=(b"s32 XPfw_EmProcessError(u8 ErrorType)\n{\n"
            b"XPfw_Write32(RegAddress, ErrRegVal);\nVENDOR_HANDLER();\nDone:\n\treturn Status;\n}\n"
            b"s32 XPfw_EmEnablePSError(u8 id)\n{}")
        xpu=(b"void XPfw_XpuIntrAck(void)\n{\n"
             b"XpuIntSts = XPfw_Read32(XpuRegList[Idx].BaseAddress + XPU_ISR_OFFSET);\n"
             b"VENDOR_ACK();\n}")
        with patch.dict(f.PINS,{"xpfw_error_manager.c":f.git_blob(em),"xpfw_xpu.c":f.git_blob(xpu)}):
            e=f.patch_em(em);x=f.patch_xpu(xpu)
            self.assertLess(e.index(b"M085Test3FaultStatus(ErrorType,ErrRegVal)"),e.index(b"XPfw_Write32("))
            self.assertLess(e.index(b"VENDOR_HANDLER"),e.index(b"M085Test3FaultClose(ErrorType)"))
            self.assertEqual(e.count(b"XPfw_Write32("),1)
            self.assertLess(x.index(b"M085Test3FaultXpu(XpuRegList"),x.index(b"VENDOR_ACK"))
            self.assertEqual(x.count(b"VENDOR_ACK"),1)
            with self.assertRaises(ValueError):f.patch_em(em+b"x")

    def test_actual_source_candidate_and_no_physical_authorization(self):
        from m08_m085_test3_pmu_patch import PM_ADAPTER
        from m08_m085_test3_pmu_repair import PM_GUARD,PM_REPLACEMENT
        pm=('#include "m085_test3_lifetime.h"\n'+PM_ADAPTER.replace(PM_GUARD,PM_REPLACEMENT)).encode()
        with patch.object(f,"PM_SHA",f.sha(pm)):
            new=f.patch_pm(pm)
        self.assertLess(new.index(b"m085_t3_fault_begin("),new.index(b"m085_t3_observe(&M085Test3Lifetime,M085_T3_EVENT"))
        self.assertIn(b"m085_t3_fault_note_failure",new)
        self.assertIn(b"m085_t3_fault_page",new)
        self.assertEqual(new.count(b"m085_t3_request(&M085Test3Lifetime"),1)
        self.assertFalse(hasattr(f,"physical_run"))
        with self.assertRaises(ValueError):f.original_failure(b"wrong")

    def test_native_build_gate_requires_real_objects_and_link(self):
        log=("Vitis v2025.2\nM085_EXISTING_PATCHED_PMU_BUILD_RETURNED\n"
             "Build Finished successfully\n"+
             "".join("Building C object app/"+n+".obj\n" for n in f.PATCHES)+
             "Linking C executable m085_pmu_app.elf\nexit=0\n")
        self.assertTrue(f.build_log_ok(log))
        for name in f.PATCHES:
            self.assertFalse(f.build_log_ok(log.replace("Building C object app/"+name+".obj\n","")))
        self.assertFalse(f.build_log_ok(log.replace("exit=0","FAILED: bad\nexit=0")))
