"""Compile the real application provider and check its separation from Test4."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class ApplicationProviderTests(unittest.TestCase):
    def test_actual_c_provider(self):
        cc=shutil.which("cc")
        self.assertTrue(cc,"real C compiler required")
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"nps"
            c=subprocess.run([cc,"-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                "-I",str(ROOT/"firmware/tfa2025_2"),
                str(ROOT/"tests/m08_application_provider_test.c"),"-o",str(exe)],
                capture_output=True,text=True,timeout=30)
            self.assertEqual(c.returncode,0,c.stdout+c.stderr)
            c=subprocess.run([str(exe)],capture_output=True,text=True,timeout=20)
            self.assertEqual(c.returncode,0,c.stdout+c.stderr)
            self.assertRegex(c.stdout,r"^M08_APPLICATION_PROVIDER_PASS layouts=3 negatives=\d+\n$")
            self.assertEqual(c.stderr,"")
            print(c.stdout)

    def test_separation_and_native_gate(self):
        fw=ROOT/"firmware/tfa2025_2";rtl=ROOT/"rtl/m08"
        for name in ("m085_custom_svc.c","m085_bounded_provider.h","m085_test3_platform.h","custom_pkg.mk"):
            self.assertNotIn("m08_application_provider", (fw/name).read_text())
        old=(rtl/"m08_m085_secure_authority.v").read_text()
        new=(rtl/"m08_application_secure_authority.v").read_text()
        top=(rtl/"m08_application_hpm_control.v").read_text()
        self.assertIn("s_axi_wdata[31:0]==32'd1 && arm_possible",old)
        self.assertNotIn("s_axi_wdata[31:0]==32'd1 && arm_possible",new)
        self.assertIn("ARM_WORD=32'h4e504101",new)
        self.assertIn("m08_application_secure_authority #(",top)
        self.assertNotIn("m08_m085_secure_authority #(",top)
        self.assertIn("parameter integer ENABLE_APPLICATION=0",top)
        self.assertIn("parameter [63:0] POOL_BASE=0",top)
        print("M08_APPLICATION_PROVIDER_ISOLATION_PASS")
