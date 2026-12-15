"""Focused offline NPS1 recovery tests; no Vitis or board."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import m08_application_track_b_trace_off_protected_fsbl as f


class ProtectedFsblTests(unittest.TestCase):
    def test_wrong_archive_stops_before_recovery(self):
        with patch.object(f.q, "records") as records:
            with self.assertRaisesRegex(ValueError, "^not accepted exact successful scaled trace-off boot-input receipt$"):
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

    def test_exact_baseline_scope_and_binding(self):
        import json
        r=dict(status=f.b.PASS,profile="trace_off",frames=3,trace=False,native_acceptance=False,
               baseline_fsbl_built=True,baseline_fsbl_linked=True,
               dt_candidate_created=True,pmu_config_compatible=True,physical_release=False,
               boot_authorized=False,arm_authorized=False,board_access=False,
               protected_firmware_built=False,pmu_rebuilt=False,physical_authorized=False,
               dt_sha256=f.DT_SHA,baseline_fsbl_sha256=f.ELF_SHA,pm_config_sha256=f.CONFIG_SHA,
               pm_config_address=f.BASE_CONFIG_ADDRESS,pmu_sha256=f.prior.PMU_SHA)
        f.check_result(r)
        for k,v in r.items():
            with self.assertRaises(ValueError):
                f.check_result(dict(r,**{k:not v}))
        header=b"synthetic header"
        w=dict(hidden=1000,lanes=8,trace=False,window=97536,first=0,frames=3,
               selected_pixels_sha256=f.b.route.l.n.SELECTED_SHA,
               physical_authorized=False,header_sha256=f.q.sha(header))
        d={"workload.json":json.dumps(w).encode(),"m08_application_workload.h":header}
        with patch.object(f.b.route.l.n,"HEADER_SHA",f.q.sha(header)):
            self.assertEqual(f.verify_binding_inputs(d).window_bytes,97536)
            for k,v in (("hidden",32),("frames",1),("trace",True),("trace",0),("physical_authorized",True),
                        ("selected_pixels_sha256","0"*64),("header_sha256","0"*64)):
                with self.assertRaises(ValueError):
                    f.verify_binding_inputs(dict(d,**{"workload.json":json.dumps(dict(w,**{k:v})).encode()}))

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


if __name__ == "__main__":
    unittest.main()
