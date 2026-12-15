#!/usr/bin/env python3
"""Export only the accepted Option B Track A routed checkpoint; no board."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

import m08_option_b_native_route as route
import m08_option_b_stage_native as stage
from m08_application_track_b_native_export import checked_file, inspect_xsa
from m08_m085_diagnostic_export import parse_bit
from m08_m085_qualified_physical_session import exact, records, git_bytes

ROOT = route.ROOT
ROUTE_SHA = "1460e20f5b546ec67ddbefd926c67836804a659d342bfdb2e6c14633847a5b19"
ROUTE_REV = "2d46b83855b5101de9eca6d66324ca6ef760a8f3"
LINUX_SHA = "72f3c2577948ae8bf1f269a22db412e2f0fdbc44d1450bcfd2cec5fa1cf5b195"
LINUX_REV = "cfe7733db0b90bc3e2493adca9886b4f78e87bb5"
DCP_SHA = "31498a897480202de0dadb507080f87fa0fc88837ce5ffb5d05e75e28db60020"
DCP_BYTES = 8918745
PROJECT = "nbo1_option_b_route"
TOP = PROJECT + "_wrapper"
DCP = f"project/{PROJECT}.runs/impl_1/{TOP}_routed.dcp"
XPR = f"project/{PROJECT}.xpr"
TCL = "scripts/m08_option_b_track_a_export.tcl"
ARCHIVE = "original_option_b_track_a_export.tar.gz"
PASS = "M08_OPTION_B_TRACK_A_OFFLINE_EXPORT_REVIEW_ONLY"
INPUTS = (TCL, "scripts/m08_option_b_track_a_export.py",
          "tests/test_m08_option_b_track_a_export.py",
          "scripts/m08_application_track_b_native_export.py",
          "scripts/m08_m085_diagnostic_export.py",
          "scripts/m08_m085_qualified_physical_session.py",
          *route.INPUTS, "scripts/m08_option_b_stage_native.py")
sha = route.sha


def review_reports(d):
    status = d["route_status.rpt"].decode("ascii")
    for key, value in (("# of routable nets", 16962),
                       ("# of fully routed nets", 16962),
                       ("# of nets with routing errors", 0)):
        if re.findall(re.escape(key) + r"\.*\s*:\s*(\d+)\s*:", status) != [str(value)]:
            raise ValueError("route status: " + key)
    for name in ("route_drc.rpt", "route_methodology.rpt"):
        if re.findall(rb"Checks found:\s*(\d+)\s*(?:\n|$)", d[name]) != [b"0"]:
            raise ValueError("nonclean " + name)
    pattern = (r"^\s*0\.116\s+0\.000\s+0\s+(\d+)\s+0\.012\s+0\.000"
               r"\s+0\s+(\d+)\s+(-?\d+\.\d+)\s+0\.000\s+0\s+(\d+)\s*$")
    rows = re.findall(pattern, d["route_timing.rpt"].decode("ascii"), re.M)
    if len(rows) != 1 or float(rows[0][2]) < 0 or any(int(rows[0][i]) <= 0 for i in (0, 1, 3)):
        raise ValueError("accepted timing summary differs")
    return dict(setup_ns=0.116, hold_ns=0.012, routed_nets=16962,
                drc_checks=0, methodology_checks=0)


def verify_sources(d, names, original_rev, rev):
    observed = {k.removeprefix("inputs/"): v for k, v in d.items() if k.startswith("inputs/")}
    if set(observed) != set(names):
        raise ValueError("input set differs")
    for n, v in observed.items():
        if v != git_bytes(original_rev, n) or v != git_bytes(rev, n) or v != (ROOT / n).read_bytes():
            raise ValueError("source identity differs: " + n)


def verify_receipts(raw, linux, rev):
    d = records(exact(raw, ROUTE_SHA, "Track A route archive", 568283))
    l = records(exact(linux, LINUX_SHA, "Track A Linux archive", 5955596))
    if len(d) != 85 or len(l) != 82:
        raise ValueError("original receipt counts")
    if d["owner_revision.txt"].decode().strip() != ROUTE_REV or l["owner_revision.txt"].decode().strip() != LINUX_REV:
        raise ValueError("original revision")
    verify_sources(d, route.INPUTS, ROUTE_REV, rev)
    verify_sources(l, ("scripts/m08_option_b_build_linux.py", *stage.INPUTS), LINUX_REV, rev)
    r = json.loads(d["result.json"])
    if (r.get("status") != "M08_OPTION_B_NATIVE_ROUTE_REVIEW_ONLY" or r.get("hidden") != 32
            or r.get("route_observed") is not True or "error" in r or
            any(r.get(k) is not False for k in ("physical_authorized", "board_access", "bitstream_created"))):
        raise ValueError("route scope")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "native_route_result.txt"
        path.write_bytes(d["native_route_result.txt"])
        native = route.parse_route(path, 32)
    if r.get("native") != native or any(native.get(k) != v for k, v in (
            ("global_setup_slack_ns", "0.116"), ("global_hold_slack_ns", "0.012"),
            ("pl0_period_ns", "10.000"), ("global_timing_nonnegative", "1"),
            ("register_timing_nonnegative", "1"))):
        raise ValueError("route native timing identity")
    if json.loads(d["routed_checkpoints.json"]) != [dict(path=DCP, bytes=DCP_BYTES, sha256=DCP_SHA)]:
        raise ValueError("checkpoint receipt differs")
    lr = json.loads(l["result.json"])
    if (lr.get("status") != "M08_OPTION_B_LINUX_BUILD_ONLY_PASS" or
            lr.get("linux_built") is not True or "error" in lr or any(lr.get(k) is not False for k in
                ("physical_authorized", "board_access", "vivado_run", "owner_enabled", "dt_enabled", "bl31_built", "console_route_final"))):
        raise ValueError("Linux scope")
    w = json.loads(l["workload.json"])
    if lr["layout"]["layout"] != w or any(w.get(k) != v for k, v in
            (("hidden", 32), ("lanes", 16), ("trace", 1), ("frames", 1), ("first", 0),
             ("weight_sha256", "702fc63eb1686a1da03392a481b0db6d32ba0dbc1c632df1bb9476f85a0d8781"),
             ("pixels_sha256", "5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3"))):
        raise ValueError("Linux workload identity")
    if sha(l["Image"]) != "8f1f16b8c2acdc5225ad044c3a7bcb73d65bcd95523c964e77f702adc0a799f8":
        raise ValueError("Linux Image identity")
    return d, l, review_reports(d)


def verify_project(root, d):
    exact(checked_file(root, DCP).read_bytes(), DCP_SHA, "routed DCP", DCP_BYTES)
    checked_file(root, XPR)
    pins = {n: v for n, v in d.items() if n.startswith("project/")}
    if not any(n.endswith(".bd") for n in pins) or not any(n.endswith(".hwh") for n in pins):
        raise ValueError("missing BD/HWH evidence")
    for n in route.SOURCES:
        pins["rtl_snapshot/" + Path(n).name] = d["inputs/" + n]
    for n in ("fan.xdc", "generated_wrapper.v"):
        pins[n] = d[n]
    for n, v in pins.items():
        if checked_file(root, n).read_bytes() != v:
            raise ValueError("original project drift: " + n)


def copy_project(root, work, d):
    verify_project(root, d)
    for name in ("project", "rtl_snapshot"):
        src = root / name
        if src.is_symlink() or not src.is_dir():
            raise ValueError("invalid project directory")
        for path in src.rglob("*"):
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise ValueError("unsafe project member: " + str(path))
        shutil.copytree(src, work / name)
    for name in ("fan.xdc", "generated_wrapper.v"):
        shutil.copyfile(checked_file(root, name), work / name)
    verify_project(work, d)


def export(out, original, linux_archive):
    receipt = out / "receipt"
    receipt.mkdir()
    result = dict(status="INCOMPLETE", physical_release=False, physical_authorized=False,
                  boot_authorized=False, arm_authorized=False, board_access=False, reroute=False)
    try:
        rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        (receipt / "owner_revision.txt").write_text(rev + "\n")
        for name in INPUTS:
            data = (ROOT / name).read_bytes()
            if data != git_bytes(rev, name):
                raise ValueError("uncommitted export input: " + name)
            dest = receipt / "inputs" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        raw = checked_file(original, "original_option_b_native_route.tar.gz").read_bytes()
        d, l, review = verify_receipts(raw, linux_archive.read_bytes(), rev)
        (receipt / "accepted_original_route.tar.gz").write_bytes(raw)
        (receipt / "accepted_linux_result.json").write_bytes(l["result.json"])
        (receipt / "route_review.json").write_text(json.dumps(review, indent=2) + "\n")
        result.update(route_sha256=ROUTE_SHA, linux_sha256=LINUX_SHA, checkpoint_sha256=DCP_SHA)
        work = out / "workspace"
        work.mkdir()
        copy_project(original, work, d)
        vivado = shutil.which("vivado")
        if not vivado:
            raise ValueError("source Vivado 2025.2 settings")
        cmd = [vivado, "-mode", "batch", "-source", str(receipt / "inputs" / TCL),
               "-log", str(receipt / "vivado.log"), "-journal", str(receipt / "vivado.jou"),
               "-tclargs", str(work), str(receipt)]
        with (receipt / "vivado_stdout.txt").open("xb") as log:
            log.write((json.dumps(cmd) + "\n").encode())
            log.flush()
            rc = subprocess.run(cmd, cwd=work, stdout=log, stderr=subprocess.STDOUT).returncode
            log.write(f"\nexit={rc}\n".encode())
        if rc or "M08_OPTION_B_TRACK_A_EXACT_EXPORT_COMPLETE" not in (receipt / "vivado_stdout.txt").read_text(errors="replace").splitlines():
            raise ValueError("native export incomplete")
        verify_project(original, d)
        verify_project(work, d)
        bit = (receipt / "nbo1_option_b.bit").read_bytes()
        header = parse_bit(bit)
        if header["design"].split(";")[0] != TOP:
            raise ValueError("bit design identity")
        xsa = receipt / "nbo1_option_b.xsa"
        identity = inspect_xsa(xsa, bit, d)
        result.update(status=PASS, bitstream=dict(bytes=len(bit), sha256=sha(bit), header=header),
                      xsa=dict(bytes=xsa.stat().st_size, sha256=sha(xsa.read_bytes()), **identity))
    except Exception as exc:
        result["error"] = str(exc)
    finally:
        (receipt / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        rows = [sha(f.read_bytes()) + "  " + f.relative_to(receipt).as_posix()
                for f in sorted(receipt.rglob("*")) if f.is_file()]
        (receipt / "SHA256SUMS").write_text("\n".join(rows) + "\n")
        with tarfile.open(out / ARCHIVE, "x:gz") as ar:
            ar.add(receipt, arcname="receipt")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == PASS else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--route-dir", type=Path, required=True)
    ap.add_argument("--linux-archive", type=Path, required=True)
    a = ap.parse_args()
    out = a.out.resolve(strict=True)
    original = a.route_dir.resolve(strict=True)
    base = (Path.home() / "Thesis_Evidence/M08").resolve()
    if (out.parent != base or original.parent != base or out == original or
            not out.name.startswith("m08_option_b_track_a_export_") or
            not out.is_dir() or any(out.iterdir())):
        ap.error("fresh separate M08 export directory required")
    return export(out, original, a.linux_archive.resolve(strict=True))


if __name__ == "__main__":
    raise SystemExit(main())
