"""Focused offline NPS1 recovery tests; no Vitis or board."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import m08_application_protected_fsbl as f


class ProtectedFsblTests(unittest.TestCase):
    def test_wrong_archive_stops_before_recovery(self):
        with patch.object(f.q, "records") as records:
            with self.assertRaisesRegex(ValueError, "original incomplete boot-input"):
                f.recover(b"wrong archive")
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
