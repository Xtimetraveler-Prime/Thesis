"""Host policy checks and deterministic pinned-source patch preparation."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT/"scripts/m08_m085_build_tfa_review.py"
spec = importlib.util.spec_from_file_location("tfa_review", SCRIPT)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)

class TfaLifecycleTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"host compiler required")
    def test_exact_fid_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/"test"
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic",
                            "-I",str(ROOT/"firmware/tfa2025_2"),
                            str(ROOT/"tests/m08_m085_lifecycle_policy_test.c"),
                            "-o",str(exe)],check=True,capture_output=True,timeout=30)
            r=subprocess.run([str(exe)],check=True,capture_output=True,text=True,timeout=20)
            self.assertIn("M085_TFA_LIFECYCLE_POLICY_PASS encodings=262144",r.stdout)

    def test_dispatch_patch_no_ipi_bypass(self):
        sip = ("#include <custom_svc.h>\n"
               "if (is_pm_fid(smc_fid)) {\n"
               "return pm_smc_handler(smc_fid, x1, x2, x3, x4, cookie, handle, flags);\n}\n"
               "if (is_ipi_fid(smc_fid)) {\n"
               "return ipi_smc_handler(smc_fid, x1, x2, x3, x4, cookie, handle,\n"
               "\t\t\t\t      flags);\n}\n")
        patched = builder.patch_sip(sip)
        self.assertLess(patched.index("!m085_sip_pm_allowed"),patched.index("return pm_smc_handler"))
        self.assertIn("SMC_RET1(handle, PM_RET_ERROR_ACCESS)",patched)
        self.assertNotIn("return ipi_smc_handler",patched)
        self.assertIn("SMC_RET1(handle, SMC_UNK)",patched)
        for malformed in ("", sip+sip, sip.replace("is_pm_fid","is_other_fid")):
            with self.assertRaises(ValueError):
                builder.patch_sip(malformed)

    def test_psci_guard_before_dispatch(self):
        std=("#include <lib/psci/psci.h>\n"
             "if (is_psci_fid(smc_fid)) {\n\t\tuint64_t ret;\n"
             "ret = psci_smc_handler(smc_fid, x1, x2, x3, x4, cookie, handle, flags);\n}")
        patched=builder.patch_std(std)
        self.assertLess(patched.index("!m085_psci_allowed"),patched.index("ret = psci_smc_handler"))
        self.assertIn("PSCI_E_DENIED",patched)
        self.assertIn("!m085_psci_feature_allowed(x1)",patched)
        self.assertIn("PSCI_E_NOT_SUPPORTED",patched)
        with self.assertRaises(ValueError):
            builder.patch_std(std+std)

    def test_concrete_binding_is_build_only(self):
        source=(ROOT/"firmware/tfa2025_2/m085_custom_svc.c").read_text()
        for token in ("custom_smc_handler(", "is_caller_non_secure(flags)",
                      "spin_lock(&service_lock)", "m085_fw_call(&service,&ops,0,1",
                      "spin_unlock(&service_lock)", "unavailable_lock(void *p){(void)p;return 1;}",
                      "void custom_mmap_add(void){}", "ARM disabled"):
            self.assertIn(token,source)
        for token in ("mmio_write_32(", "mmio_read_32(", "mmap_add_region("):
            self.assertNotIn(token,source)
        self.assertEqual(builder.REV,"894ecd0737173617c91748dfbcfa1deca7971439")
        self.assertEqual(len(builder.PINS),7)
        self.assertIn("physical_release",SCRIPT.read_text())
        self.assertIn('"arm_enabled": False',SCRIPT.read_text())
