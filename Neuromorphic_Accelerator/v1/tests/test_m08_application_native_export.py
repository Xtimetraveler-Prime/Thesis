"""Source-only validation of exact export gates; synthetic files, no Vivado."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import m08_application_native_export as ex


class NativeExportTests(unittest.TestCase):
    def test_wrong_archive_fails_before_linux_review(self):
        with patch.object(ex.route, "verify_linux") as linux:
            with self.assertRaisesRegex(ValueError, "exact accepted route"):
                ex.verify_receipts(b"wrong archive", b"unused")
            linux.assert_not_called()

    def test_project_pins_and_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "original"
            work = Path(tmp) / "copy"
            root.mkdir()
            work.mkdir()
            d = {"project/example.bd": b"bd", "project/example.hwh": b"hwh",
                 "fan.xdc": b"fan", "generated_wrapper.v": b"wrap"}
            files = dict(d)
            for name in ex.route.SOURCES:
                d["inputs/" + name] = name.encode()
                files["rtl_snapshot/" + Path(name).name] = name.encode()
            files.update({ex.DCP: b"dcp", ex.XPR: b"xpr"})
            for name, data in files.items():
                f = root / name
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(data)
            with patch.multiple(ex, DCP_BYTES=3, DCP_SHA=ex.sha(b"dcp")):
                ex.copy_project(root, work, d)
                for name in (ex.DCP, "project/example.bd", "project/example.hwh", "fan.xdc",
                             "rtl_snapshot/" + Path(ex.route.SOURCES[0]).name):
                    with self.subTest(name=name):
                        f = work / name
                        old = f.read_bytes()
                        f.write_bytes(b"mutated")
                        with self.assertRaises(ValueError):
                            ex.verify_project(work, d)
                        f.write_bytes(old)
                f = work / ex.DCP
                f.unlink()
                f.symlink_to(root / ex.DCP)
                with self.assertRaises(ValueError):
                    ex.verify_project(work, d)
                self.assertEqual((root / ex.DCP).read_bytes(), b"dcp")

    def test_xsa_embedded_bit_hwh_and_rejections(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.xsa"
            bit = b"synthetic bit"
            hwh = b"accepted hwh"
            d = {"project/accepted.hwh": hwh}
            good = [("top.bit", bit), ("top.hwh", hwh)]
            def make(rows):
                with zipfile.ZipFile(path, "w") as z:
                    for name, data in rows:
                        z.writestr(name, data)
            make(good)
            self.assertEqual(ex.inspect_xsa(path, bit, d)["hwh_sha256"], ex.sha(hwh))
            for rows in ([("top.bit", b"wrong"), good[1]], [good[0], ("top.hwh", b"wrong")],
                         good[:1], good[1:], good + [("other.bit", bit)],
                         good + [("other.hwh", hwh)], good + [("../bad", b"x")],
                         good + [("/absolute", b"x")], good + [("a\\b", b"x")]):
                with self.subTest(rows=rows):
                    make(rows)
                    with self.assertRaises(ValueError):
                        ex.inspect_xsa(path, bit, d)

    def test_tcl_scope(self):
        t = (ex.ROOT / ex.TCL).read_text()
        for token in ("open_run impl_1", "write_bitstream $bit", "write_hw_platform -fixed -include_bit",
                      "15664", "GND_OBUF_A12", "unrelocated source"):
            self.assertIn(token, t)
        for token in ("launch_runs", "synth_design", "route_design", "open_hw_manager",
                      "program_hw_devices", "set_false_path"):
            self.assertNotIn(token, t)
