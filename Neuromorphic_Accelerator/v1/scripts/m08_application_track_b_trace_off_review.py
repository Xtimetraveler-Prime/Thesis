#!/usr/bin/env python3
"""Read-only preflight and receipt review for Track B trace-off / three images.

No build, Vivado, programming, release, or acceptance of a new route.
The supplied archive digest is an observation, not a committed acceptance pin.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import m08_application_track_b_linux as l
import m08_application_track_b_native_route as prior

q = l.q
ROOT = l.n.ROOT
PROFILE = "trace_off"
TRACE, FRAMES = False, 3
PREFLIGHT = "M08_TRACK_B_TRACE_OFF_BUILD_INPUTS_ONLY_PASS"
REVIEW = "M08_TRACK_B_TRACE_OFF_LINUX_RECEIPT_REVIEW_ONLY_PASS"
FALSE_FLAGS = ("physical_authorized", "board_access", "vivado_run", "owner_enabled",
               "firmware_binding", "bitstream_created", "dt_enabled",
               "console_route_final", "bl31_built")
LOGS = ("clone", "checkout", "config", "kernel_build", "owner_readelf",
        "owner_disassembly", "vmlinux_readelf", "image_replay", "base_dtb_build",
        "dtc", "dt_merge", "dt_decompile", "init_compile", "init_readelf",
        "init_disassembly", "entry_compile", "entry_link", "entry_binary",
        "entry_readelf")


def check_result(row):
    if (row.get("status") != l.PASS or row.get("profile") != PROFILE or
            any(row.get(k) is not True for k in ("linux_built", "route_prepared")) or
            any(row.get(k) is not False for k in FALSE_FLAGS) or "error" in row):
        raise ValueError("not successful disabled three-image trace-off receipt")


def safe_result(status, **data):
    return dict(status=status, profile=PROFILE, frames=FRAMES, trace=TRACE,
                native_route_authorized=False, native_acceptance=False,
                physical_authorized=False, board_access=False, **data)


def preflight(base, admission, staged, cross):
    for path in (admission, staged):
        if path.is_symlink() or not path.is_dir() or path.resolve().parent != base:
            raise ValueError("existing original M08 input directory required")
    if admission.resolve() == staged.resolve():
        raise ValueError("distinct input directories required")
    rev = q.current_revision()
    for name in l.INPUTS:
        if (ROOT / name).read_bytes() != q.git_bytes(rev, name):
            raise ValueError("uncommitted build input " + name)
    manifest = l.verify_staged(staged)
    header, workload = l.workload_bytes(admission, PROFILE)
    q.exact(header, l.n.HEADER_SHA, "unchanged original three-image header")
    config = l.old_build.accepted_config(base)
    q.exact(config, prior.CONFIG_SHA, "accepted closed configuration")
    vendor = l.find_archive(base, "original_static_linux_review.tar.gz", l.console.PRIOR).parent / "linux"
    subprocess.run(["git", "-C", str(vendor), "cat-file", "-e", l.linux.REV + "^{commit}"],
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    for tool in ("git", "make", "gcc", "flex", "bison", "bc", "dtc", "fdtoverlay",
                 *(cross + name for name in ("gcc", "readelf", "objdump", "objcopy", "ld"))):
        if not shutil.which(tool):
            raise ValueError("missing tool " + tool)
    return safe_result(PREFLIGHT, revision=rev, workload=workload,
                       staged_profile=manifest["profiles"][PROFILE],
                       config_sha256=q.sha(config), vendor_revision=l.linux.REV)


def verify_source(d, row, rev):
    owner_rev = d["owner_revision.txt"].decode("ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", owner_rev):
        raise ValueError("invalid owner revision")
    inputs = prior.subset(d, "inputs/")
    if set(inputs) != set(l.INPUTS):
        raise ValueError("Linux receipt input set")
    for name, raw in inputs.items():
        if raw != q.git_bytes(owner_rev, name) or raw != q.git_bytes(rev, name) or raw != (ROOT/name).read_bytes():
            raise ValueError("Linux receipt committed source " + name)
    accepted = q.exact(d["accepted.config"], prior.CONFIG_SHA, "accepted config")
    resolved = d["resolved.config"]
    l.require_config_unchanged(resolved, d["prebuild.config"])
    review = l.review_config(accepted, resolved, d["compiler.txt"])
    prior.exact_json(json.loads(d["config_review.json"]), review, "configuration review")
    prior.exact_json(row["config_review"], review, "result configuration review")
    original = l.n.verify_admission_record(json.loads(d["original_workload.json"]))
    header = q.exact(d["original_workload.h"], l.n.HEADER_SHA, "original workload header")
    selected, pixels = l.select_header(header, TRACE)
    if selected != header:
        raise ValueError("trace-off header changed")
    q.exact(pixels, l.n.SELECTED_SHA, "original three pixel frames", 2352)
    workload = dict(original, profile="NPS1_TRACK_B_DISABLED_LINUX_INPUTS_ONLY",
                    trace=TRACE, frames=FRAMES, header_sha256=l.n.HEADER_SHA,
                    selected_pixels_sha256=l.n.SELECTED_SHA, original_header_sha256=l.n.HEADER_SHA)
    prior.exact_json(json.loads(d["workload.json"]), workload, "trace-off workload")
    prior.exact_json(json.loads(d["source_manifest.json"]), prior.staged_manifest(), "original stage manifest")
    files = l.n.source_files(TRACE)
    if prior.subset(d, "staged/") != files or d["route_only.tcl"] != l.route_tcl(TRACE):
        raise ValueError("trace-off staged RTL or Tcl identity")
    upstream = prior.subset(d, "upstream/")
    if set(upstream) != set(l.linux.PINS) or any(l.n.blob(v) != l.linux.PINS[k] for k, v in upstream.items()):
        raise ValueError("upstream Linux source pins")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, raw in files.items():
            dest = root / PROFILE / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        effective, meta = l.kernel_overlay(header, workload, upstream, root, PROFILE)
    if prior.subset(d, "effective/") != effective:
        raise ValueError("effective Linux overlay identity")
    prior.exact_json(row["layout"], meta, "capture layout")
    return owner_rev, workload, review


def verify_logs(d):
    for name in LOGS:
        if not d[name + ".txt"].endswith(b"\nexit=0\n"):
            raise ValueError("native command not successful " + name)
    log = d["kernel_build.txt"].decode()
    if not re.search(r"\bCC\s+drivers/misc/nps1_application/m08_application_static_owner\.o\b", log) or not re.search(r"\bLD\s+vmlinux\b", log):
        raise ValueError("native owner compile/link missing")
    if not re.search(r"\b_+cond_resched\b", d["owner_disassembly.txt"].decode()):
        raise ValueError("inter-frame rescheduling not linked")
    return l.check_symbols(d["owner_readelf.txt"].decode(), TRACE, FRAMES)


def verify_layout(d, row, sizes):
    image = d["Image"]
    extent = l.n.image_extent(image)
    prior.exact_json(json.loads(d["owner_memory.json"]), dict(symbol_bytes=sizes,
                     image_bytes=len(image), image_runtime_extent=extent), "owner memory review")
    dt, initrd = d["application_disabled.dtb"], d["initramfs.cpio"]
    memory, reserved = l.old_build.validate_dt(dt)
    if initrd != l.console.cpio(d["init.elf"]) or not 0 < len(d["bl33.bin"]) <= 4096:
        raise ValueError("initrd or BL33 extent")
    plan = prior.layout(image, dt, initrd)
    plan["dma_reserved"] = [l.n.BASE, l.n.BASE + l.n.RESERVATION]
    if [plan["kernel_entry"], plan["kernel_entry"] + plan["image_size"]] != extent:
        raise ValueError("Image runtime extent")
    prior.exact_json(json.loads(d["boot_layout.json"]), plan, "archived boot plan")
    used = dict(kernel=extent, dt=plan["dt"], initrd=plan["initrd"], bl33=plan["bl33"])
    prior.exact_json(row["boot_spans"], used, "reported boot spans")
    prior.validate_ranges(used, memory, reserved)
    if d["linux_Image_padded.bin"] != image + bytes(plan["image_size"] - len(image)):
        raise ValueError("Image padding")
    return plan


def verify_linked(d, sizes, cross):
    # Reopen the actual archived binaries with local cross tools; never execute them.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in ("owner.o", "vmlinux", "init.elf", "bl33.elf"):
            (root/name).write_bytes(d[name])
        def command(name, *args):
            return subprocess.check_output([cross + name, *args], cwd=root, stderr=subprocess.STDOUT)
        for name in ("owner.o", "vmlinux"):
            report = command("readelf", "-h", "-sW", name).decode()
            if not all(x in report for x in ("AArch64", "app_probe", "app_capture_read", "sysfs_create_bin_file")):
                raise ValueError("actual linked owner symbols " + name)
            if name == "owner.o" and l.check_symbols(report, TRACE, FRAMES) != sizes:
                raise ValueError("actual owner symbol sizes")
            if name == "vmlinux" and "cdns_uart_probe" not in report:
                raise ValueError("actual UART not linked")
        if not re.search(rb"\b_+cond_resched\b", command("objdump", "-dr", "owner.o")):
            raise ValueError("actual inter-frame rescheduling not linked")
        init_report = command("readelf", "-h", "-lW", "init.elf")
        if b"AArch64" not in init_report or b"INTERP" in init_report or b"/application_capture\0" not in d["init.elf"]:
            raise ValueError("actual PID1 identity")
        command("objcopy", *l.old_build.replay_args(d["Image.cmd"].decode(), cross), "vmlinux", "image.replay")
        if (root/"image.replay").read_bytes() != d["Image"]:
            raise ValueError("independent Image replay mismatch")
        command("objcopy", "-O", "binary", "bl33.elf", "bl33.replay")
        if (root/"bl33.replay").read_bytes() != d["bl33.bin"]:
            raise ValueError("independent BL33 replay mismatch")


def review_archive(raw, digest, rev, cross):
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("explicit original SHA256 required")
    q.exact(raw, digest, "supplied trace-off archive observation")
    d = q.records(raw)
    if any(Path(name).suffix.lower() in (".bit", ".pdi", ".xsa") for name in d):
        raise ValueError("unexpected programming artifact")
    row = json.loads(d["result.json"])
    check_result(row)
    owner_rev, workload, config = verify_source(d, row, rev)
    sizes = verify_logs(d)
    plan = verify_layout(d, row, sizes)
    verify_linked(d, sizes, cross)
    return safe_result(REVIEW, archive_sha256=digest, ledger_files=len(d),
                       owner_revision=owner_rev, review_revision=rev,
                       workload=workload, config_review=config, symbol_bytes=sizes,
                       boot_layout=plan, image_sha256=q.sha(d["Image"]),
                       dt_sha256=q.sha(d["application_disabled.dtb"]),
                       initrd_sha256=q.sha(d["initramfs.cpio"]),
                       bl33_sha256=q.sha(d["bl33.bin"]),
                       route_tcl_sha256=q.sha(d["route_only.tcl"]),
                       actual_image_and_bl33_replayed=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    a = sub.add_parser("preflight")
    a.add_argument("--admission", type=Path, required=True)
    a.add_argument("--native-source", type=Path, required=True)
    b = sub.add_parser("review")
    b.add_argument("--linux-archive", type=Path, required=True)
    b.add_argument("--sha256", required=True)
    for command in (a, b):
        command.add_argument("--cross", default="aarch64-linux-gnu-")
    args = parser.parse_args()
    try:
        base = (Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        if args.mode == "preflight":
            result = preflight(base, args.admission, args.native_source, args.cross)
        else:
            path = args.linux_archive
            if (path.is_symlink() or not path.is_file() or path.resolve().parent.parent != base
                    or path.name != l.ARCHIVE):
                raise ValueError("existing original M08 Linux archive required")
            result = review_archive(path.read_bytes(), args.sha256, q.current_revision(), args.cross)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps(safe_result("INCOMPLETE", error=str(exc)), indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
