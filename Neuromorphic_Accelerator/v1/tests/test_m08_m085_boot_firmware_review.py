import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
import m08_m085_boot_firmware_patch as boot


class BootFirmwareTests(unittest.TestCase):
    def test_source_and_config_pins(self):
        for name, patcher in (("pm_core.c", boot.patch_core), ("pm_binding.c", boot.patch_binding),
                              ("xpfw_config.h", boot.patch_safety_config),
                              ("xpfw_mod_overtemp.c", boot.patch_overtemp),
                              ("xfsbl_handoff.c", boot.patch_handoff)):
            with self.assertRaisesRegex(ValueError, "not pinned"):
                patcher(b"untrusted")
        with self.assertRaises(ValueError):
            boot.config_bytes(b"fake")
        with self.assertRaises(ValueError):
            boot.config_header(bytes(1772))

    def test_exact_c_config_match(self):
        if not shutil.which("cc"):
            self.skipTest("no host C compiler")
        source = r'''
#include <assert.h>
#include "m085_pm_config_match.h"
static uint32_t expected[M085_CONFIG_WORDS], input[M085_CONFIG_WORDS], reads;
static uint32_t base;
static uint32_t rd(uint32_t a) { ++reads; return input[(a-base)/4U]; }
int main(void) {
    uint32_t i;
    base=M085_CONFIG_LO;
    for (i=0; i<M085_CONFIG_WORDS; i++) input[i]=expected[i]=i*13U;
    assert(m085_config_match(base,expected,rd) && reads==443U);
    for (i=0; i<M085_CONFIG_WORDS; i++) {
        input[i]^=1U; reads=0;
        assert(!m085_config_match(base,expected,rd) && reads==i+1U);
        input[i]^=1U;
    }
    reads=0;
    assert(!m085_config_match(base+1U,expected,rd));
    assert(!m085_config_match(base-4U,expected,rd));
    assert(!m085_config_match(M085_CONFIG_HI-4U*443U+4U,expected,rd));
    assert(!m085_config_match(0xfffffffcU,expected,rd) && reads==0U);
    base=M085_CONFIG_HI-4U*443U;
    assert(m085_config_match(base,expected,rd) && reads==443U);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td)
            (p/"test.c").write_text(source)
            include = pathlib.Path(__file__).resolve().parents[1]/"firmware/boot"
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror",
                            "-I",str(include),str(p/"test.c"),"-o",str(p/"test")],check=True)
            subprocess.run([str(p/"test")],check=True)

    def test_binding_and_safety_patch_anchors(self):
        src=b"\tPmProcessRequest(master, Payload);"
        with patch.dict(boot.PINS, {"pm_binding.c":boot.git_blob(src)}):
            result=boot.patch_binding(src).decode()
        self.assertIn("IsrMask != 1U",result)
        self.assertIn("Len < 7U",result)
        self.assertIn("Payload[6]",result)
        src=b"/************* User Configurable Options ***************/"
        with patch.dict(boot.PINS, {"xpfw_config.h":boot.git_blob(src)}):
            result=boot.patch_safety_config(src).decode()
        self.assertIn("#define ENABLE_EM",result)
        self.assertIn("#define ENABLE_MOD_OVERTEMP",result)
        self.assertIn("#define BOARD_SHUTDOWN_PIN 2",result)
        self.assertNotIn("#define ENABLE_RUNTIME_OVERTEMP",result)
        self.assertNotIn("#define ENABLE_RECOVERY",result)


if __name__=="__main__":
    unittest.main()
