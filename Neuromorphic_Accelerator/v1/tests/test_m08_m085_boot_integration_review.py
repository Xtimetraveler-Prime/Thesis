import hashlib
import io
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import m08_m085_boot_integration_review as boot


def fixture():
    image = bytearray(64)
    struct.pack_into("<QQQ", image, 8, 0x80000, 0x100000, 0)
    image[56:60] = b"ARM\x64"
    dt = bytearray(40)
    struct.pack_into(">II", dt, 0, 0xd00dfeed, 40)
    return image, dt, b"init"


class BootIntegrationTests(unittest.TestCase):
    def test_image_runtime_footprint(self):
        image, dt, init = fixture()
        self.assertEqual(boot.layout(image, dt, init)["kernel_entry"], 0x02080000)
        struct.pack_into("<Q", image, 16, 0x4000000)
        with self.assertRaises(ValueError):
            boot.layout(image, dt, init)

    def test_reject_header_and_initrd(self):
        image, dt, init = fixture()
        struct.pack_into("<Q", image, 24, 1)
        with self.assertRaises(ValueError):
            boot.layout(image, dt, init)
        image, dt, init = fixture()
        with self.assertRaises(ValueError):
            boot.layout(image, dt, b"")
        dt[0] = 0
        with self.assertRaises(ValueError):
            boot.layout(image, dt, init)

    def test_archive_ledger_and_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.tar.gz"
            def write(duplicate):
                with tarfile.open(path, "w:gz") as a:
                    def add(name, data):
                        info = tarfile.TarInfo(name)
                        info.size = len(data)
                        a.addfile(info, io.BytesIO(data))
                    add("receipt/x", b"x")
                    if duplicate:
                        add("receipt/x", b"x")
                    add("receipt/SHA256SUMS", (hashlib.sha256(b"x").hexdigest() + "  x\n").encode())
            write(False)
            self.assertEqual(boot.read_archive(path, boot.sha(path.read_bytes())), {"receipt/x": b"x"})
            write(True)
            with self.assertRaises(ValueError):
                boot.read_archive(path, boot.sha(path.read_bytes()))

    def test_fsbl_patch_requires_exact_source(self):
        with self.assertRaises(ValueError):
            boot.patch_fsbl(b"not vendor source")
        src = ('u32 XFsbl_PmInit(void)\n{\n'
               '\t\tXFsbl_Printf(DEBUG_PRINT_ALWAYS,"PMU-FW is not running, certain applications may not be supported.\\n\\r");\n'
               '\t\tUStatus = XFSBL_SUCCESS;').encode()
        with patch.object(boot, "FSBL_BLOB", boot.git_blob(src)):
            patched = boot.patch_fsbl(src)
        self.assertIn(b"XFSBL_ERROR_PM_INIT", patched)
        self.assertIn(b"#error M085 requires", patched)

    def test_ranges_reject_overlap_and_non_ram(self):
        used = {"image": (100, 200), "dt": (200, 210)}
        boot.validate_ranges(used, [(0, 1000)], [(0, 100)])
        for memory, reserved in (([(0, 199)], []), ([(0, 1000)], [(199, 201)])):
            with self.assertRaises(ValueError):
                boot.validate_ranges(used, memory, reserved)
        with self.assertRaises(ValueError):
            boot.validate_ranges({"image": (100, 200), "dt": (199, 210)}, [(0, 1000)], [])

    def test_real_dtb_if_available(self):
        if not all(shutil.which(x) for x in ("dtc", "fdtget", "fdtput")):
            self.skipTest("no device-tree compiler/tools")
        dts = """ /dts-v1/;
        / {
          #address-cells = <2>; #size-cells = <2>;
          memory@0 { device_type = "memory"; reg = <0 0 0 0x80000000>; };
          chosen {};
          reserved-memory { #address-cells = <2>; #size-cells = <2>; ranges;
            m085-bl31@0 { reg = <0 0 0 0x200000>; no-map; };
            m085-ddr-pool@7fef0000 { reg = <0 0x7fef0000 0 0x10000>; no-map; };
          };
          axi { m085@a4000000 { status = "disabled"; }; };
          cpus {
            cpu@1 { status = "disabled"; };
            cpu@2 { status = "disabled"; };
            cpu@3 { status = "disabled"; };
          };
          firmware { zynqmp-firmware { status = "disabled"; }; };
        }; """
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            source, dtb = tmp / "a.dts", tmp / "a.dtb"
            source.write_text(dts)
            subprocess.run(["dtc", "-I", "dts", "-O", "dtb", "-o", str(dtb), str(source)], check=True)
            original = dtb.read_bytes()
            image, _, init = fixture()
            plan = boot.prepare_dtb(original, init, image, tmp)
            self.assertEqual(plan["initrd"], [boot.INITRD_ADDR, boot.INITRD_ADDR + len(init)])
            self.assertEqual(dtb.read_bytes(), original)
            source.write_text(dts.replace("0x80000000", "0x04000000"))
            subprocess.run(["dtc", "-I", "dts", "-O", "dtb", "-o", str(dtb), str(source)], check=True)
            with self.assertRaises(ValueError):
                boot.prepare_dtb(dtb.read_bytes(), init, image, tmp)

    def test_real_cross_assembly_if_available(self):
        source = boot.ROOT / "firmware/boot"
        with tempfile.TemporaryDirectory() as tmp:
            obj, elf = Path(tmp) / "entry.o", Path(tmp) / "entry.elf"
            if shutil.which("aarch64-linux-gnu-gcc") and shutil.which("aarch64-linux-gnu-ld"):
                cc, ld = ["aarch64-linux-gnu-gcc"], ["aarch64-linux-gnu-ld"]
            elif shutil.which("clang") and shutil.which("ld.lld"):
                cc, ld = ["clang", "--target=aarch64-none-elf"], ["ld.lld"]
            else:
                self.skipTest("no AArch64 cross assembler/linker")
            subprocess.run(cc + ["-c", "-DM085_KERNEL_ENTRY=0x02080000",
                                  str(source / "m085_linux_entry.S"), "-o", str(obj)], check=True)
            subprocess.run(ld + ["-T", str(source / "m085_linux_entry.ld"),
                                  str(obj), "-o", str(elf)], check=True)
            b = elf.read_bytes()
            self.assertEqual(b[:6], b"\x7fELF\x02\x01")
            self.assertEqual(struct.unpack_from("<H", b, 18)[0], 183)
            self.assertEqual(struct.unpack_from("<Q", b, 24)[0], boot.BL33_ADDR)
            self.assertEqual(struct.unpack_from("<H", b, 56)[0], 1)
            phoff = struct.unpack_from("<Q", b, 32)[0]
            typ, flags, _, va, pa, fs, ms, _ = struct.unpack_from("<IIQQQQQQ", b, phoff)
            self.assertEqual((typ, flags, va, pa), (1, 5, boot.BL33_ADDR, boot.BL33_ADDR))
            self.assertTrue(0 < fs == ms <= 4096)


if __name__ == "__main__":
    unittest.main()
