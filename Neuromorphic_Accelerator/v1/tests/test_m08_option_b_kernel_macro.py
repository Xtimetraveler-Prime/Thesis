"""Reproduce the original native ARM64 current macro collision with real C."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

FIXTURE = r'''
#include <stddef.h>
static int get_current(void) { return 17; }
#define current get_current()
#include "m08_option_b_runtime.h"
#include <assert.h>
_Static_assert(sizeof(struct nb_observation) == 24, "trace extent");
_Static_assert(offsetof(struct nb_observation, received) == 0, "received");
_Static_assert(offsetof(struct nb_observation, saved_current) == 4, "current");
_Static_assert(offsetof(struct nb_observation, voltage) == 8, "voltage");
_Static_assert(offsetof(struct nb_observation, refractory) == 12, "refractory");
_Static_assert(offsetof(struct nb_observation, count) == 16, "count");
_Static_assert(offsetof(struct nb_observation, spike) == 20, "spike");
int main(void)
{
    struct nb_observation row = {-7, -19, -3, 0, 2, 1};
    na_u8 wire[24];
    assert(current == 17); /* do not undefine the kernel macro */
    na_put(wire, (na_u32)row.received);
    na_put(wire + 4, (na_u32)row.saved_current);
    na_put(wire + 8, (na_u32)row.voltage);
    na_put(wire + 12, row.refractory);
    na_put(wire + 16, row.count);
    na_put(wire + 20, row.spike);
    assert(na_get(wire) == (na_u32)-7);
    assert(na_get(wire + 4) == (na_u32)-19);
    assert(na_get(wire + 8) == (na_u32)-3);
    assert(na_get(wire + 12) == 0 && na_get(wire + 16) == 2);
    assert(na_get(wire + 20) == 1);
    return 0;
}
'''


class OptionBKernelMacroTests(unittest.TestCase):
    def test_current_macro_and_capture_layout(self):
        cc = shutil.which("cc")
        self.assertTrue(cc, "real C compiler required")
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "macro.c"
            exe = Path(tmp) / "macro"
            source.write_text(FIXTURE)
            result = subprocess.run([cc, "-std=c11", "-Wall", "-Wextra",
                "-Werror", "-Wstrict-prototypes", "-pedantic", "-O2", "-I",
                str(ROOT / "kernel"), str(source), "-o", str(exe)],
                capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        owner = (ROOT / "kernel/m08_option_b_static_owner.c").read_text()
        self.assertIn("na_put(q+4,(u32)v->saved_current)", owner)
        print("M08_OPTION_B_KERNEL_CURRENT_MACRO_PASS trace_bytes=24")


if __name__ == "__main__":
    unittest.main()
