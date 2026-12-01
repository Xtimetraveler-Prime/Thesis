#!/usr/bin/env python3
"""Offline-only exact-receipt FSBL/PMU comparison and minimal BL33 build."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVES = {
    "console": ("original_console_review.tar.gz", "ecef99843a52a5fd820177f8b20b603fa3c987d73440676784d63195c151cac8"),
    "old": ("original_native_boot_review.tar.gz", "e1f95a5e837e210a02f0602b52131e363ffb8d6761810d2207e2d14767336070"),
    "pmu_base": ("original_pmu_review.tar.gz", "412f3888219ba8dddd76227536f82abd34365fc54fa5b5a05872e04306e5b9b1"),
    "pmu": ("original_pmu_resume.tar.gz", "01513b2aed92df1f24f99e5823ce7558cd5d286015734cd627c79b7625db8b87"),
}
OLD_CFG = "9c5da4c0d63217b4c69ff6797d178deec701988a9420e95db91a5a923c19067f"
NEW_CFG = "21b34a139522bfc41f72e3a54423963c058d1be402ddc1c67e2e22c2ee203387"
FSBL_BLOB = "0033e5f1cf4cf65a302dde8453716403d9bac917"
INPUTS = ("scripts/m08_m085_boot_integration_review.py",
          "firmware/boot/m085_linux_entry.S", "firmware/boot/m085_linux_entry.ld",
          "tests/test_m08_m085_boot_integration_review.py")
DT_ADDR, INITRD_ADDR, BL33_ADDR = 0x06000000, 0x06200000, 0x08000000


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def patch_fsbl(data):
    """Require PMU and xilpm/IPI at the exact pinned vendor call site."""
    if git_blob(data) != FSBL_BLOB:
        raise ValueError("FSBL source not pinned 2025.2 blob")
    s = data.decode()
    start = "u32 XFsbl_PmInit(void)\n{\n"
    old = '\t\tXFsbl_Printf(DEBUG_PRINT_ALWAYS,"PMU-FW is not running, certain applications may not be supported.\\n\\r");\n\t\tUStatus = XFSBL_SUCCESS;'
    if s.count(start) != 1 or s.count(old) != 1:
        raise ValueError("FSBL PM initialization anchors changed")
    s = s.replace(start, start + "#if !defined(XPAR_XILPM_ENABLED) || !defined(IPI_DEVICE_ID)\n#error M085 requires the FSBL xilpm and IPI configuration path\n#endif\n", 1)
    return s.replace(old, '\t\tXFsbl_Printf(DEBUG_PRINT_ALWAYS,"M085: required PMU firmware absent\\r\\n");\n\t\tUStatus = XFSBL_ERROR_PM_INIT;', 1).encode()


def read_archive(path, digest):
    if sha(path.read_bytes()) != digest:
        raise ValueError("not the accepted original: " + str(path))
    files, seen = {}, set()
    with tarfile.open(path, "r:gz") as archive:
        for m in archive:
            p = PurePosixPath(m.name)
            if (p.is_absolute() or ".." in p.parts or not p.parts or p.parts[0] != "receipt"
                    or p.as_posix() != m.name or m.name in seen or not (m.isfile() or m.isdir())):
                raise ValueError("unsafe or duplicate archive member")
            seen.add(m.name)
            if m.isfile():
                files[m.name] = archive.extractfile(m).read()
    ledger = files.pop("receipt/SHA256SUMS")
    expected = {}
    for line in ledger.decode().splitlines():
        h, name = line.split("  ", 1)
        key = "receipt/" + name
        if key in expected or not re.fullmatch("[0-9a-f]{64}", h):
            raise ValueError("bad ledger")
        expected[key] = h
    if expected != {n: sha(b) for n, b in files.items()}:
        raise ValueError("ledger mismatch")
    return files


def find_archive(base, name, digest):
    candidates = [p for p in base.glob("*/" + name) if p.is_file() and sha(p.read_bytes()) == digest]
    if len(candidates) != 1:
        raise ValueError("need one exact accepted archive: " + name)
    return candidates[0]


def exact_member(files, name, digest):
    matches = [(n, b) for n, b in files.items() if PurePosixPath(n).name == name and sha(b) == digest]
    if not matches:
        raise ValueError("accepted member absent: " + name)
    return matches[0][1]


def layout(image, dtb, initrd):
    # Linux AArch64 Image header, not the compressed file length.
    if len(image) < 64 or image[56:60] != b"ARM\x64":
        raise ValueError("not an ARM64 Image")
    offset, size, flags = struct.unpack_from("<QQQ", image, 8)
    if flags & 1 or offset >= 0x200000 or size < len(image) or not size:
        raise ValueError("unsupported Image header")
    entry = 0x02000000 + offset
    if entry + size > DT_ADDR:
        raise ValueError("kernel runtime footprint overlaps DT")
    if len(dtb) < 40 or dtb[:4] != b"\xd0\x0d\xfe\xed" or len(dtb) > 0x200000:
        raise ValueError("bad DTB")
    if struct.unpack_from(">I", dtb, 4)[0] != len(dtb):
        raise ValueError("DTB total size mismatch")
    if not initrd or INITRD_ADDR + len(initrd) > BL33_ADDR:
        raise ValueError("initrd overlaps BL33")
    return {"kernel_entry": entry, "image_size": size, "text_offset": offset, "flags": flags,
            "dt": [DT_ADDR, DT_ADDR + len(dtb)], "initrd": [INITRD_ADDR, INITRD_ADDR + len(initrd)],
            "bl33": [BL33_ADDR, BL33_ADDR + 4096],
            "bl31_reserved": [0, 0x200000], "dma_reserved": [0x7fef0000, 0x7ff00000]}


def validate_ranges(used, memory, reserved):
    for name, (lo, hi) in used.items():
        if lo >= hi or not any(a <= lo and hi <= b for a, b in memory):
            raise ValueError("boot region outside realized RAM: " + name)
        if any(lo < b and hi > a for a, b in reserved):
            raise ValueError("boot region overlaps reserved memory: " + name)
        if any(other != name and lo < b and hi > a for other, (a, b) in used.items()):
            raise ValueError("boot region overlaps another payload: " + name)


def prepare_dtb(dtb, initrd, image, receipt):
    """Edit a new offline DTB only, preserving deny-only nodes and reservations."""
    path = receipt / "candidate_linux.dtb"
    path.write_bytes(dtb)
    def get(node, prop, typ="x"):
        return subprocess.check_output(["fdtget", "-t", typ, str(path), node, prop], text=True).strip()
    def children(node):
        return subprocess.check_output(["fdtget", "-l", str(path), node], text=True).splitlines()
    def props(node):
        return subprocess.check_output(["fdtget", "-p", str(path), node], text=True).splitlines()
    def regions(node):
        words = [int(w, 16) for w in get(node, "reg").split()]
        if not words or len(words) % 4:
            raise ValueError("unexpected memory cells: " + node)
        pairs = []
        for a, b, c, d in zip(words[::4], words[1::4], words[2::4], words[3::4]):
            start, length = (a << 32) | b, (c << 32) | d
            if not length or start + length > 1 << 64:
                raise ValueError("invalid memory range: " + node)
            pairs.append((start, start + length))
        return pairs
    for node in ("/", "/reserved-memory"):
        if get(node, "#address-cells") != "2" or get(node, "#size-cells") != "2":
            raise ValueError("unexpected address/size cell count")
    if get("/reserved-memory", "ranges") != "":
        raise ValueError("unexpected reservation translation")
    memory = []
    for name in children("/"):
        node = "/" + name
        if name == "memory" or name.startswith("memory@"):
            if get(node, "device_type", "s") != "memory":
                raise ValueError("unexpected memory node")
            if "status" not in props(node) or get(node, "status", "s") in ("okay", "ok"):
                memory.extend(regions(node))
    reserved = []
    for name in children("/reserved-memory"):
        node = "/reserved-memory/" + name
        if "reg" not in props(node):
            raise ValueError("dynamic reservation: " + node)
        reserved.extend(regions(node))
    for node, bounds in (("/reserved-memory/m085-bl31@0", [(0, 0x200000)]),
                         ("/reserved-memory/m085-ddr-pool@7fef0000", [(0x7fef0000, 0x7ff00000)])):
        if regions(node) != bounds or "no-map" not in props(node):
            raise ValueError("required fixed reservation changed: " + node)
    deny = ("/axi/m085@a4000000", "/cpus/cpu@1", "/cpus/cpu@2", "/cpus/cpu@3",
            "/firmware/zynqmp-firmware")
    for node in deny:
        if get(node, "status", "s") != "disabled":
            raise ValueError("deny-only status changed: " + node)
    reserve_offset = struct.unpack_from(">I", dtb, 16)[0]
    while True:
        if reserve_offset < 40 or reserve_offset + 16 > len(dtb):
            raise ValueError("invalid FDT memory reservation table")
        start, length = struct.unpack_from(">QQ", dtb, reserve_offset)
        reserve_offset += 16
        if not start and not length:
            break
        if not length or start + length > 1 << 64:
            raise ValueError("invalid FDT memory reservation")
        reserved.append((start, start + length))
    for name, value in (("linux,initrd-start", INITRD_ADDR), ("linux,initrd-end", INITRD_ADDR + len(initrd))):
        subprocess.run(["fdtput", "-t", "x", str(path), "/chosen", name, "0", format(value, "x")], check=True)
        if [int(x, 16) for x in get("/chosen", name).split()] != [0, value]:
            raise ValueError("initrd property readback")
    for node in deny:
        if get(node, "status", "s") != "disabled":
            raise ValueError("deny-only status changed after edit")
    plan = layout(image, path.read_bytes(), initrd)
    used = {"kernel": (plan["kernel_entry"], plan["kernel_entry"] + plan["image_size"]),
            "dt": plan["dt"], "initrd": plan["initrd"], "bl33": plan["bl33"]}
    validate_ranges(used, memory, reserved)
    plan["realized_memory"] = memory
    plan["realized_reservations"] = reserved
    plan["candidate_dtb_sha256"] = sha(path.read_bytes())
    return plan


def run(cmd, log):
    p = subprocess.run([str(x) for x in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log.write_bytes(p.stdout)
    if p.returncode:
        raise RuntimeError("command failed: " + str(cmd[0]))


def collect(base, out, cross):
    receipt = out / "receipt"
    receipt.mkdir()
    result = {"status": "INCOMPLETE", "physical_release": False, "arm_enabled": False,
              "pmu_compatibility_accepted": False, "boot_authorized": False}
    try:
        rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        (receipt / "owner_revision.txt").write_text(rev + "\n")
        for name in INPUTS:
            data = (ROOT / name).read_bytes()
            if data != subprocess.check_output(["git", "show", rev + ":Neuromorphic_Accelerator/v1/" + name], cwd=ROOT):
                raise ValueError("uncommitted input: " + name)
            p = receipt / "inputs" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        archives = {}
        origins = {}
        for key, (name, digest) in ARCHIVES.items():
            path = find_archive(base, name, digest)
            archives[key] = read_archive(path, digest)
            origins[key] = {"path": str(path), "sha256": digest}
            (receipt / "origins.json").write_text(json.dumps(origins, indent=2) + "\n")
        old = exact_member(archives["old"], "pm_cfg_obj.c", OLD_CFG)
        new = exact_member(archives["console"], "pm_cfg_obj.c", NEW_CFG)
        (receipt / "old_pm_cfg_obj.c").write_bytes(old)
        (receipt / "console_pm_cfg_obj.c").write_bytes(new)
        (receipt / "configuration.diff").write_text("".join(difflib.unified_diff(
            old.decode().splitlines(True), new.decode().splitlines(True), "old", "console")))
        # Only exact boot-relevant BSP/compile evidence, preserving original paths.
        wanted = {"xparameters.h", "xipipsu_g.c", "xpfw_config.h", "pm_config.h",
                  "pm_defs.h", "pm_cfg_obj.h", "compile_commands.json", "CMakeCache.txt",
                  "pm_core.c", "pm_config.c", "xpfw_mod_pm.c", "pm_master.c"}
        for key, records in archives.items():
            for name, data in records.items():
                p = PurePosixPath(name)
                if p.name in wanted and "qemu" not in p.parts:
                    dst = receipt / "bsp" / key / name
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(data)
        # Read only targeted files not necessarily included in original ledgers.
        # Keep newly observed workspace files separately from archived evidence.
        targeted = {"xparameters.h", "xipipsu_g.c", "xipipsu_hw.h", "xipipsu.h",
                    "xpfw_config.h", "ipi.h", "pm_cfg_obj.h", "pm_api_sys.c",
                    "pm_client.c", "pm_ipi.c", "pm_config.c", "pm_defs.h",
                    "xfsbl_misc_drivers.c", "xfsbl_handoff.c", "xfsbl_config.h",
                    "psu_init.c", "compile_commands.json"}
        observed_bsp = {}
        for key in ("old", "console", "pmu_base"):
            work = Path(origins[key]["path"]).parent / "vitis_workspace"
            observed_bsp[key] = {}
            for name in sorted(targeted):
                for p in sorted(work.rglob(name)):
                    if not p.is_file() or p.is_symlink() or "qemu" in p.parts:
                        continue
                    rel = p.relative_to(work).as_posix()
                    data = p.read_bytes()
                    dst = receipt / "workspace_observed" / key / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(data)
                    observed_bsp[key][rel] = sha(data)
        (receipt / "workspace_observed.json").write_text(json.dumps(observed_bsp, indent=2) + "\n")
        workspace = Path(origins["console"]["path"]).parent / "vitis_workspace"
        candidates = sorted(p for p in workspace.rglob("xfsbl_misc_drivers.c")
                            if p.is_file() and "qemu" not in p.parts)
        observed = {str(p): git_blob(p.read_bytes()) for p in candidates}
        (receipt / "fsbl_source_locations.json").write_text(json.dumps(observed, indent=2) + "\n")
        if candidates:
            if set(observed.values()) != {FSBL_BLOB}:
                raise ValueError("native FSBL source differs from pinned vendor blob")
            source = candidates[0].read_bytes()
            (receipt / "original_xfsbl_misc_drivers.c").write_bytes(source)
            (receipt / "candidate_xfsbl_misc_drivers.c").write_bytes(patch_fsbl(source))
        else:
            result["fsbl_patch_pending"] = "native call site unavailable"
        result["config_comparison_collected"] = True
        console = archives["console"]
        image = exact_member(console, "Image", "7f2fd022e7f0df4132f40cabfb1ae9041ff4b59d512d40f42a41ae1a06bb78a4")
        dtb = exact_member(console, "console_review.dtb", "1505eb47ec7b27430e04eccb6e8121102a1e2790898d973d1168dd108bd77502")
        initrd = exact_member(console, "initramfs.cpio", "e0fa7e34b89279a61083b576284461fb71738372f404ab7d72db27963f92af25")
        plan = layout(image, dtb, initrd)
        (receipt / "proposed_layout.json").write_text(json.dumps(plan, indent=2) + "\n")
        # Keep the accepted DTB unchanged; modify only an offline copy.
        plan = prepare_dtb(dtb, initrd, image, receipt)
        (receipt / "candidate_layout.json").write_text(json.dumps(plan, indent=2) + "\n")
        # No boot partition or image packaging.
        fsbl = exact_member(console, "console_fsbl.elf", "0eae48af892a8032fae0de7097485073c1ca3fcb214638aac3308e099f2063e5")
        pmu = exact_member(archives["pmu"], "patched_pmufw.elf", "be2d4a7c09a86570622198e2e48a92e56bbdba7d5af0c2b7bef3f490786d2001")
        old_matches = {b for b in archives["old"].values()
                       if sha(b) == "b89d227b8d5b3610b95d31e87c10421fd5c0080e9d21d7b4b031eedf659f363f"}
        if len(old_matches) != 1:
            raise ValueError("accepted old FSBL ELF absent")
        old_fsbl = next(iter(old_matches))
        for name, data in (("old_fsbl.elf", old_fsbl), ("console_fsbl.elf", fsbl), ("patched_pmufw.elf", pmu)):
            f = receipt / name
            f.write_bytes(data)
            run([cross + "readelf", "-h", "-lW", "-sW", f], receipt / (name + ".readelf"))
        src = receipt / "inputs/firmware/boot"
        obj, elf = receipt / "entry.o", receipt / "candidate_bl33.elf"
        run([cross + "gcc", "-c", "-DM085_KERNEL_ENTRY=" + hex(plan["kernel_entry"]),
             src / "m085_linux_entry.S", "-o", obj], receipt / "entry_compile.txt")
        run([cross + "ld", "-T", src / "m085_linux_entry.ld", obj, "-o", elf], receipt / "entry_link.txt")
        run([cross + "readelf", "-h", "-lW", elf], receipt / "entry_readelf.txt")
        run([cross + "objdump", "-d", elf], receipt / "entry_disassembly.txt")
        result["status"] = "OFFLINE_BOOT_INPUTS_AND_BL33_BUILT"
        result["candidate_bl33_sha256"] = sha(elf.read_bytes())
    except Exception as exc:
        result["error"] = str(exc)
    finally:
        (receipt / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        ledger = [sha(p.read_bytes()) + "  " + p.relative_to(receipt).as_posix()
                  for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt / "SHA256SUMS").write_text("\n".join(ledger) + "\n")
        with tarfile.open(out / "original_boot_integration_review.tar.gz", "x:gz") as a:
            a.add(receipt, arcname="receipt")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "OFFLINE_BOOT_INPUTS_AND_BL33_BUILT" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-root", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--cross", default="aarch64-linux-gnu-")
    args = parser.parse_args()
    if not args.out.is_dir() or any(args.out.iterdir()):
        parser.error("--out must be a fresh empty directory")
    return collect(args.evidence_root, args.out, args.cross)


if __name__ == "__main__":
    raise SystemExit(main())
