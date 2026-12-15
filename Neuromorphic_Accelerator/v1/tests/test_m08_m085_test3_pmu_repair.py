"""Targeted recovery of failed native backup guard; no board operations."""
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_pmu_repair as repair

class Test3PmuRepairTests(unittest.TestCase):
    def test_exact_guard_only_and_sticky_backup_failure(self):
        pm=(b"#if defined(ENABLE_RECOVERY)\n#error unsupported\n#endif\n"+
            repair.PM_GUARD.encode()+b"VENDOR_PM();\n")
        common=(b'#include "xpfw_mod_wdt.h"\n'
                b"\t\tStatus = XPfw_StoreFsblToDDR();\n\t\tif (XST_SUCCESS != Status) {\n"
                b"VENDOR_ERROR();\n}\n")
        out=repair.repair_sources(pm,common)
        self.assertNotIn(repair.PM_GUARD.encode(),out["xpfw_mod_pm.c"])
        self.assertIn(b"#if defined(ENABLE_RECOVERY)\n#error unsupported",out["xpfw_mod_pm.c"])
        self.assertEqual(out["xpfw_mod_pm.c"].count(b"VENDOR_PM();"),1)
        self.assertEqual(out["xpfw_mod_common.c"].count(b"XPfw_StoreFsblToDDR();"),1)
        self.assertIn(b"M085Test3CommonFailed = 1U;\nVENDOR_ERROR();",out["xpfw_mod_common.c"])
        with self.assertRaises(ValueError):repair.repair_sources(pm+pm,common)
        with self.assertRaises(ValueError):repair.repair_sources(pm,common+common)

    @unittest.skipUnless(shutil.which("cc"),"C preprocessor required")
    def test_real_preprocessor_bounds(self):
        for base,size,ok in ((0x7ff00000,170*1024,True),(0x7fe00000,170*1024,False),
                             (0x7ff80000,170*1024,False),(0x7ff00000,1,False)):
            # Vendor offset 0x80000, full 170 KiB copy.
            s=("#define USE_DDR_FOR_APU_RESTART\n#define ENABLE_SECURE\n"
               f"#define XPAR_MICROBLAZE_DDR_RESERVE_SA {base:#x}U\n"
               "#define FSBL_STORE_ADDR (XPAR_MICROBLAZE_DDR_RESERVE_SA + 0x80000U)\n"
               f"#define FSBL_IMAGE_SIZE {size}U\n"+repair.COMMON_GUARD)
            r=subprocess.run(["cc","-E","-x","c","-"],input=s,text=True,capture_output=True)
            self.assertEqual(r.returncode==0,ok,r.stderr)
        s="#define USE_DDR_FOR_APU_RESTART\n#define ENABLE_SECURE\n"+repair.COMMON_GUARD
        self.assertNotEqual(subprocess.run(["cc","-E","-x","c","-"],input=s,text=True,
                            capture_output=True).returncode,0)
        self.assertEqual(subprocess.run(["cc","-E","-x","c","-"],input=repair.COMMON_GUARD,
                         text=True,capture_output=True).returncode,0)

    def test_wrong_receipt_rejected(self):
        with self.assertRaises(ValueError):repair.validate_failed({})
        with self.assertRaises(ValueError):
            repair.validate_failed(dict.fromkeys(("receipt/owner_revision.txt",*
                ("dummy"+str(i) for i in range(47))),b"wrong revision\n"))
