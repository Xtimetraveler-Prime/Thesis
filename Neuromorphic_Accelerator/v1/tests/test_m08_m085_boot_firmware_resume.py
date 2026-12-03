import pathlib
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
import m08_m085_boot_firmware_resume as resume
import m08_m085_boot_firmware_patch as boot


class FirmwareResumeTests(unittest.TestCase):
    def test_watchdog_conditional_regression(self):
        src=(b'#ifdef ENABLE_WDT\n#include "xpfw_mod_wdt.h"\n#endif\n'
             b'\tstatus = PmConfigLoadObject(configAddr, callerIpiMask);')
        with patch.dict(boot.PINS,{"pm_core.c":boot.git_blob(src)}):
            fixed=boot.patch_core(src)
        self.assertIn(b'#include "xpfw_mod_wdt.h"\n#endif\n#include "m085_pm_config_match.h"',fixed)
        self.assertIn(b'M085EmReady',fixed)

    def test_false_success_log(self):
        log=("Vitis v2025.2\nBuilding C object pm_core.c.obj\n"
             "Linking C executable m085_pmu_app.elf\nBuild Finished successfully\n"
             "M085_EXISTING_PATCHED_PMU_BUILD_RETURNED\n")
        self.assertTrue(resume.successful_build(log))
        for suffix in ("FAILED: pm_core.c.obj","ninja: build stopped","[ERROR]: Application Building Failed",
                       "m085_pmu_app build failed","error: undeclared"):
            self.assertFalse(resume.successful_build(log+suffix))
        self.assertFalse(resume.successful_build(log.replace("Linking C executable","old executable")))

    def test_config_must_be_in_load(self):
        words=bytes(range(256))*6+bytes(range(236))
        elf=bytearray(84)
        elf[:6]=b"\x7fELF\x01\x01"
        struct.pack_into("<HH",elf,16,2,189)
        struct.pack_into("<I",elf,28,52)
        struct.pack_into("<HH",elf,42,32,1)
        struct.pack_into("<8I",elf,52,1,84,0xffdc0100,0xffdc0100,len(words),len(words),4,4)
        self.assertEqual(resume.loaded_config(bytes(elf)+words,words),0xffdc0100)
        struct.pack_into("<I",elf,68,0) # zero file-backed bytes
        with self.assertRaises(ValueError):
            resume.loaded_config(bytes(elf)+words,words)


if __name__=="__main__":
    unittest.main()
