"""Host-compiled Test3 provider; no actual lifetime or platform authority."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CC = shutil.which("cc")


class BoundedProviderTests(unittest.TestCase):
    @unittest.skipUnless(CC, "host C compiler required")
    def test_fixed_provider_and_service_core(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/"provider"
            result = subprocess.run([CC, "-std=c11", "-Wall", "-Wextra", "-Werror",
                                     "-pedantic", "-O2", "-I", str(ROOT/"firmware"),
                                     "-I", str(ROOT/"firmware/tfa2025_2"),
                                     str(ROOT/"tests/m08_m085_bounded_provider_test.c"),
                                     "-o", str(exe)], capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertRegex(result.stdout, r"^M085_BOUNDED_PROVIDER_PASS cases=\d+\n$")
            self.assertEqual(result.stderr, "")

    def test_no_enable_path_in_accepted_deny_profile(self):
        root = ROOT/"firmware/tfa2025_2"
        for name in ("m085_csr_probe_svc.c", "m085_custom_svc.c", "custom_pkg.mk"):
            text = (root/name).read_text()
            self.assertNotIn("m085_bounded_provider", text)
            self.assertNotIn("m085_bounded_platform_ops", text)
        for name in ("m085_csr_probe_svc.c", "m085_custom_svc.c"):
            self.assertIn("unavailable_lock", (root/name).read_text())
        platform = (root/"m085_bounded_provider_platform.h").read_text()
        self.assertEqual(platform.count("mmio_write_32("), 1)
        self.assertIn("mmio_write_32(M085_PROVIDER_COMMAND,word)", platform)
        self.assertIn("word!=1 && word!=2", platform)
        self.assertNotIn("SMC_RET", platform)
        self.assertIn("static int m085_platform_acquire_lifetime(void *);", platform)
        self.assertIn("static int m085_platform_lifetime_live(void *);", platform)
        core = (root/"m085_bounded_provider.h").read_text()
        self.assertIn("UINT32_C(0xa4001000)", core)
        self.assertNotIn("mmio_write_32(", core)
