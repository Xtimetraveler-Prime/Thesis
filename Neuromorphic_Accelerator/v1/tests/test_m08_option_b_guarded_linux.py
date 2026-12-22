"""Guarded disabled-Linux source, ELF extent and original-route fail-closed checks."""
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_stage_guarded_linux as s
import m08_option_b_build_guarded_linux as build

def symbol(name,size,index="3"):
    return f"  10: 0000000000000000 {size} OBJECT LOCAL DEFAULT {index} {name}\n"

class GuardedLinuxTests(unittest.TestCase):
    def test_overlay_exact_projection(self):
        projected=s.native.sources(32)[2]
        baseline={s.BASE+"m08_option_b_workload.h":b"frozen-input-fixture",
                  s.BASE+"m08_option_b_static_owner.c":b"old owner",
                  "drivers/misc/Makefile":b"unchanged"}
        with patch.object(s.prior,"kernel_overlay",return_value=(baseline.copy(),{"layout":{"hidden":32}})):
            files,meta=s.overlay(None,None,None,None)
        self.assertEqual(files[s.BASE+"m08_option_b_workload.h"],b"frozen-input-fixture")
        self.assertEqual(files["drivers/misc/Makefile"],b"unchanged")
        self.assertEqual(files[s.BASE+"m08_option_b_static_owner.c"],projected["m08_option_b_guarded_owner.c"])
        for name in ("m08_option_b_runtime.h","m08_option_b_profile.h","m08_option_b_snapshot.h",
                     "m08_option_b_timed.h","m08_application_native.h"):
            self.assertEqual(files[s.BASE+name],projected[name])
        self.assertEqual(files[s.BASE+"Makefile"],projected["Kbuild.option_b"])
        self.assertEqual(files["review/m08_option_b_review.dtso"],projected["m08_option_b_review.dtso"])
        self.assertEqual(files["review/m08_option_b_console_init.c"],projected["m08_option_b_console_init.c"])
        self.assertEqual(meta["capture_bytes"],352256)
        self.assertEqual(meta["abi"],0x20000)
        self.assertEqual(meta["route_archive_sha256"],s.ROUTE_SHA)

    def test_symbols_and_binary_identity(self):
        good=symbol("app_weight_image",26112)+symbol("app_pixels",802816)+symbol("capture",352256)
        self.assertEqual(s.check_symbols(good,32)["capture"],352256)
        for bad in (good.replace("352256","86016"),good+symbol("capture",352256),
                    good+symbol("trace_rows",4),good.replace("DEFAULT 3 capture","DEFAULT UND capture")):
            with self.assertRaises(ValueError):s.check_symbols(bad,32)
        with self.assertRaises(ValueError):s.check_symbols(good,1000)
        s.check_owner_binary(b"option_b_profile_capture_v2\0")
        for bad in (b"option_b_capture\0",b"option_b_profile_capture_v2\0option_b_capture\0"):
            with self.assertRaises(ValueError):s.check_owner_binary(bad)
        text="AArch64\n"+symbol("capture",352256)
        raw=(b"/option_b_profile_capture_v2\0M08_OPTION_B_GUARDED_CAPTURE_BEGIN\n"
             b"M08_OPTION_B_GUARDED_CAPTURE_END\n")
        self.assertEqual(s.check_pid1(text,raw)["capture"],352256)
        for a,b in ((text+"INTERP",raw),(text.replace("352256","86016"),raw),
                    (text,raw.replace(b"_END",b"_OLD")),(text,raw+b"/option_b_capture\0")):
            with self.assertRaises(ValueError):s.check_pid1(a,b)

    def test_route_rejects_invalid_original_and_builder_boundaries(self):
        with self.assertRaises(ValueError):s.review_route(b"unaccepted")
        text=(ROOT/"scripts/m08_option_b_build_guarded_linux.py").read_text()
        self.assertLess(text.index("stage.review_route(route_raw)"),text.index("run([\"git\",\"clone\""))
        self.assertIn("memory,reserved=validate_dt(dt.read_bytes())",text)
        self.assertIn("stage.check_owner_binary",text)
        self.assertIn("stage.check_pid1",text)
        self.assertIn("stage.check_symbols",text)
        self.assertIn("M08_OPTION_B_GUARDED_LINUX_BUILD_ONLY_PASS",text)
        self.assertIn("dt_enabled=False",text)
        self.assertIs(build.stage,s)

    def test_optional_original_route(self):
        # Owner may point to immutable external original; CI does not have it.
        path=os.environ.get("M08_GUARDED_ROUTE_ARCHIVE")
        if not path:
            self.skipTest("owner-local accepted route original required")
        raw=Path(path).read_bytes()
        review=s.review_route(raw)
        self.assertEqual(review["routed_checkpoint"]["sha256"],s.DCP_SHA)
        self.assertEqual(review["abi"],0x20000)
        with self.assertRaises(ValueError):s.review_route(raw[:-1]+bytes([raw[-1]^1]))
        print("M08_OPTION_B_GUARDED_LINUX_ROUTE_BINDING_PASS")

if __name__=="__main__":unittest.main()
