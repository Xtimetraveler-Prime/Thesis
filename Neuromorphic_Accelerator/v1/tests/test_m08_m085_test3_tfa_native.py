"""Test3 profile/source gates, native build remains separately reviewed."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_tfa_native as n

class Test3TfaTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"host C compiler required")
    def test_real_profile_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"profile"
            r=subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                "-I",str(ROOT/"firmware"),"-I",str(ROOT/"firmware/boot"),
                "-I",str(ROOT/"firmware/tfa2025_2"),
                str(ROOT/"tests/m08_m085_test3_profile_test.c"),"-o",str(exe)],
                capture_output=True,text=True,timeout=30)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            r=subprocess.run([str(exe)],capture_output=True,text=True,timeout=10)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertEqual(r.stdout,"M085_TEST3_PROFILE_PASS\n")

    def test_service_transform_preserves_qualification_and_default_deny_source(self):
        raw=b"#define M085_CSR_PROBE 1\n#define M085_STARTUP_QUALIFY 1\n"+(ROOT/n.SERVICE).read_bytes()
        new=n.service_source(raw)
        self.assertIn(b"qualify_once();",new)
        self.assertIn(b'probe_once("EL3_BOOT");\n    t3.boot_ready=1;',new)
        self.assertIn(b'probe_once("LINUX_CLAIM");',new)
        self.assertIn(b"m085_bounded_provider_ops,&t3_provider",new)
        self.assertIn(b"m085_test3_permit(&t3,plat_my_core_pos()",new)
        self.assertNotIn(b"unavailable_lock",new)
        self.assertIn(b"unavailable_lock",raw)
        self.assertNotIn(b"m085_test3_platform.h",raw)
        self.assertEqual(new.count(b"spin_lock(&service_lock);"),1)
        with self.assertRaises(ValueError):n.service_source(raw.replace(b"spin_lock(&service_lock);",b""))

    def test_fixed_mailbox_and_no_retry(self):
        s=n.IPI_HELPER
        self.assertEqual(s.count("pm_ipi_send_common("),1)
        self.assertIn("IPI_NON_BLOCKING",s)
        self.assertIn("read_cntpct_el0()-start>=freq/10U",s)
        self.assertEqual(s.count("panic();"),3)
        self.assertIn("pm_ipi_buff_read(proc,res+1,6U)",s)
        self.assertIn("m085_t3_request_shape(req,7)",s)
        self.assertIn("proc=primary_proc",s)
        self.assertNotIn("pm_ipi_send_sync(",s)
        platform=(ROOT/"firmware/tfa2025_2/m085_test3_platform.h").read_text()
        self.assertEqual(platform.count("mmio_write_32("),1)
        self.assertIn("mmio_write_32(M085_PROVIDER_COMMAND,1U)",platform)
        self.assertIn("m085_test3_arm_word(&t3,word)",platform)
        with self.assertRaises(ValueError):n.patch_ipi(b"not vendor source")
