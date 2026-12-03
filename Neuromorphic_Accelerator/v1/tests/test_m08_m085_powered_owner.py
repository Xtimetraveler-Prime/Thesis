"""Compile and execute the portable lifetime contract, not a board driver."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PoweredOwnerTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "host C compiler required")
    def test_real_c_lifetime_transitions(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "owner"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-I", str(ROOT / "kernel"),
                            str(ROOT / "tests/m08_m085_powered_owner_test.c"),
                            "-o", str(exe)], check=True, timeout=30)
            result = subprocess.run([str(exe)], check=True, capture_output=True,
                                    text=True, timeout=10)
            self.assertEqual(result.stdout.strip(), "M085_POWERED_OWNER_PASS cases=60")

    @unittest.skipUnless(shutil.which("cc"), "host C compiler required")
    def test_real_adapter_owner_boundary(self):
        from test_m08_m085_commission import C
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "commission"
            source = exe.with_suffix(".c")
            source.write_text("#define main original_commission_main\n" + C +
                              "\n#undef main\n" + (ROOT / "tests/m08_m085_powered_commission_test.inc").read_text())
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-I", str(ROOT / "kernel"), str(source),
                            "-o", str(exe)], check=True, timeout=30)
            result = subprocess.run([str(exe)], check=True, capture_output=True,
                                    text=True, timeout=10)
            self.assertEqual(result.stdout.strip(), "M085_POWERED_COMMISSION_PASS cases=56")
