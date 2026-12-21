"""Focused guarded offline FSBL recovery tests; no Vitis or board."""
from pathlib import Path
import sys
import os
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import m08_option_b_guarded_protected_fsbl as f


class ProtectedFsblTests(unittest.TestCase):
    def test_wrong_archive_stops_before_recovery(self):
        with patch.object(f.q, "records") as records:
            with self.assertRaisesRegex(ValueError, "exact successful guarded Option B boot-input"):
                f.recover(b"wrong archive",f.BASE_REV)
            records.assert_not_called()

    def test_exact_fsbl_header_wrapper_only(self):
        init = {"psu_init.c": b"c source", "psu_init.h": b"header"}
        d = {f.PREFIX+n: v for n,v in init.items()}
        for i in range(5):
            d.update({f"vitis_workspace/path{i}/"+n: v for n,v in init.items()})
        wrapped = f.WRAPPED + init["psu_init.h"]
        d[f.PREFIX+"psu_init.h"] = wrapped
        with patch.object(f, "HEADER_SHA", f.q.sha(wrapped)):
            f.verify_init(d, init)
            for n, v in ((f.PREFIX+"psu_init.h", init["psu_init.h"]),
                         (f.PREFIX+"psu_init.h", wrapped+b" "),
                         (f.PREFIX+"psu_init.c", b"changed"),
                         ("vitis_workspace/path0/psu_init.h", wrapped)):
                with self.subTest(name=n, value=v):
                    old = d[n]; d[n] = v
                    with self.assertRaises(ValueError):
                        f.verify_init(d, init)
                    d[n] = old
            del d["vitis_workspace/path4/psu_init.c"]
            with self.assertRaises(ValueError):
                f.verify_init(d, init)

    def test_native_workspace_mutation_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            d = {f.PREFIX+n:n.encode() for n in ("build/fsbl.elf", "psu_init.c", "psu_init.h",
                "xfsbl_handoff.c", "xfsbl_misc_drivers.c", "build/compile_commands.json", "build/CMakeCache.txt")}
            for n,v in d.items():
                p = root/n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(v)
            fsbl = f.check_workspace(root, d)
            self.assertEqual(fsbl, root/f.PREFIX)
            for n in d:
                p = root/n; p.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    f.check_workspace(root, d)
                p.write_bytes(d[n])
            (fsbl/Path(f.HEADERS[0]).name).write_bytes(b"already patched")
            with self.assertRaises(ValueError):
                f.check_workspace(root, d)

    def test_exact_baseline_scope_and_workload(self):
        import json
        r=dict(status=f.b.PASS,baseline_fsbl_built=True,baseline_fsbl_linked=True,
               dt_candidate_created=True,pmu_config_compatible=True,physical_release=False,
               boot_authorized=False,arm_authorized=False,board_access=False,
               protected_firmware_built=False,pmu_rebuilt=False,physical_authorized=False,
               owner_enabled=False,dt_enabled=False,bl31_built=False,
               dt_sha256=f.DT_SHA,baseline_fsbl_sha256=f.ELF_SHA,pm_config_sha256=f.CONFIG_SHA,
               pm_config_address=f.BASE_CONFIG_ADDRESS,pmu_sha256=f.prior.PMU_SHA)
        f.check_result(r)
        for k,v in r.items():
            with self.assertRaises(ValueError):
                f.check_result(dict(r,**{k:not v}))
        header=b"synthetic header"
        w=dict(hidden=32,lanes=16,trace=0,first=0,frames=1024,weight_bytes=26112,
               reservation_bytes=1048576,physical_authorized=False,boot_package=False,
               weight_sha256="702fc63eb1686a1da03392a481b0db6d32ba0dbc1c632df1bb9476f85a0d8781",
               pixels_sha256="739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e",
               header_sha256=f.q.sha(header))
        d={"workload.json":json.dumps(w).encode(),"m08_option_b_workload.h":header}
        with patch.object(f.q,"exact",return_value=header):
            self.assertEqual(f.verify_workload(d),w)
            for k,v in (("hidden",1000),("frames",3),("trace",1),("physical_authorized",True),("boot_package",True)):
                with self.assertRaises(ValueError):
                    f.verify_workload(dict(d,**{"workload.json":json.dumps(dict(w,**{k:v})).encode()}))

    def test_patch_order(self):
        d = {f.PREFIX+"xfsbl_misc_drivers.c":b"misc", f.PREFIX+"xfsbl_handoff.c":b"handoff"}
        with patch.object(f, "patch_fsbl", return_value=b"protected misc") as misc, \
             patch.object(f.harden, "patch_handoff", return_value=b"protected handoff") as hard, \
             patch.object(f.volatile, "patch_volatile", return_value=b"volatile handoff") as vol:
            self.assertEqual(f.patch_sources(d), {"xfsbl_misc_drivers.c":b"protected misc",
                                                  "xfsbl_handoff.c":b"volatile handoff"})
            misc.assert_called_once_with(b"misc")
            hard.assert_called_once_with(b"handoff")
            vol.assert_called_once_with(b"protected handoff")

    def test_optional_accepted_baseline(self):
        path = os.environ.get("M08_GUARDED_BOOT_ARCHIVE")
        if not path:
            self.skipTest("owner-local exact boot input original required")
        raw = Path(path).read_bytes()
        rev = f.q.current_revision()
        d,rates,words = f.recover(raw,rev)
        f.review_nested(d,rev)
        self.assertEqual(rates,(99999001,99999001))
        self.assertEqual(len(words),1772)
        self.assertEqual(f.q.sha(words),f.CONFIG_SHA)
        self.assertEqual(f.verify_workload(d)["frames"],1024)
        changed=f.patch_sources(d)
        self.assertEqual(f.q.sha(changed["xfsbl_misc_drivers.c"]),
                         "dec390be4a779ead4b321aa6da4a948717ce355e2ebc4e65de72cd8a574586c6")
        self.assertIn(b"M085 JTAG FINAL DENY HANDOFF",changed["xfsbl_handoff.c"])
        self.assertNotEqual(changed["xfsbl_handoff.c"],d[f.PREFIX+"xfsbl_handoff.c"])
        with self.assertRaises(ValueError):f.recover(raw[:-1],rev)
        print("M08_OPTION_B_GUARDED_PROTECTED_FSBL_ORIGINALS_PASS")


if __name__ == "__main__":
    unittest.main()
