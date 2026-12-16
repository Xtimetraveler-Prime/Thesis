#!/usr/bin/env python3
"""Export only the accepted Option B Track B routed checkpoint; no board."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

import m08_option_b_native_route as route
from m08_application_track_b_native_export import checked_file, inspect_xsa
from m08_m085_diagnostic_export import parse_bit
from m08_m085_qualified_physical_session import exact, records, git_bytes

ROOT = route.ROOT
ROUTE_SHA = "451e9d4f8ada967fd1c42c8a5fea99049a2cb77cbe58d811c3628ce2ff0c8848"
ROUTE_REV = "1e0d8cbe45bc350ab7446f461c94ce68bf738132"
ROUTE_BYTES = 592220
DCP_SHA = "8ab6be5a83bb98748b8d7f6d449992ad8e81fa6e5b82d55f6af69997f8dc02cc"
DCP_BYTES = 13394984
PROJECT = "nbo1_option_b_route"
TOP = PROJECT + "_wrapper"
DCP = f"project/{PROJECT}.runs/impl_1/{TOP}_routed.dcp"
XPR = f"project/{PROJECT}.xpr"
TCL = "scripts/m08_option_b_track_b_rmw_export.tcl"
ARCHIVE = "original_option_b_track_b_rmw_export.tar.gz"
PASS = "M08_OPTION_B_TRACK_B_RMW_OFFLINE_EXPORT_REVIEW_ONLY"
INPUTS = (TCL, "scripts/m08_option_b_track_b_rmw_export.py",
          "tests/test_m08_option_b_track_b_rmw_export.py",
          "scripts/m08_application_track_b_native_export.py",
          "scripts/m08_m085_diagnostic_export.py",
          "scripts/m08_m085_qualified_physical_session.py",
          *route.INPUTS)
sha = route.sha


def review_reports(d):
    status = d["route_status.rpt"].decode("ascii")
    for key, value in (("# of routable nets", 27388),
                       ("# of fully routed nets", 27388),
                       ("# of nets with routing errors", 0)):
        if re.findall(re.escape(key) + r"\.*\s*:\s*(\d+)\s*:", status) != [str(value)]:
            raise ValueError("route status: " + key)
    drc = d["route_drc.rpt"].decode("ascii")
    rows = re.findall(r"^\|[ \t]*(\S+)[ \t]*\|[ \t]*(.*?)[ \t]*\|[ \t]*(.*?)[ \t]*\|[ \t]*(\d+)[ \t]*\|[ \t]*$", drc, re.M)
    expected = [("DPOP-3", "Warning", "PREG Output pipelining", "1"),
                ("DPOP-4", "Warning", "MREG Output pipelining", "1")]
    if (re.findall(r"Checks found:\s*(\d+)\s*(?:\n|$)", drc) != ["2"] or
            rows != expected or
            re.findall(r"^(DPOP-\d+)#1 Warning$", drc, re.M) != ["DPOP-3", "DPOP-4"] or
            drc.count("accumulator/reader/req_offset1/P[47:0]") != 2 or
            re.search(r"Critical Warning|LUTLP-1|^.*#\d+ Error", drc, re.M)):
        raise ValueError("DRC differs from the two reviewed DSP pipeline warnings")
    if re.findall(rb"Checks found:\s*(\d+)\s*(?:\n|$)", d["route_methodology.rpt"]) != [b"0"]:
        raise ValueError("nonclean methodology")
    timing = d["route_timing.rpt"].decode("ascii")
    pattern = (r"^\s*0\.237\s+0\.000\s+0\s+52489\s+0\.011\s+0\.000"
               r"\s+0\s+52489\s+3\.500\s+0\.000\s+0\s+17240\s*$")
    if len(re.findall(pattern, timing, re.M)) != 1 or "All user specified timing constraints are met." not in timing:
        raise ValueError("accepted timing summary differs")
    checks = re.findall(r"^\d+\. checking (\w+) \((\d+)\)$", timing, re.M)
    names = {"no_clock", "constant_clock", "pulse_width_clock", "unconstrained_internal_endpoints",
             "no_input_delay", "no_output_delay", "multiple_clock", "generated_clocks",
             "loops", "partial_input_delay", "partial_output_delay", "latch_loops"}
    if set(checks) != {(n, "0") for n in names} or len(checks) != 24:
        raise ValueError("timing coverage differs")
    clocks = re.findall(r"^(clk_pl_\d+)\s+10\.000\s+\{0\.000 5\.000\}\s+P\s+", d["route_clocks.rpt"].decode(), re.M)
    if clocks != ["clk_pl_0", "clk_pl_1"]:
        raise ValueError("clock report identity")
    pairs = re.findall(r"^(clk_pl_\d+)\s+(clk_pl_\d+)\s+rise - rise\s+0\.24\s+0\.00\s+0\s+52489\s+10\.00\s+Clean\s+Timed\s*$", d["clock_interaction.rpt"].decode(), re.M)
    if pairs != [("clk_pl_0", "clk_pl_0")]:
        raise ValueError("clock interaction differs")
    return dict(setup_ns=0.237, hold_ns=0.011, routed_nets=27388,
                timed_endpoints=52489, drc_checks=2, reviewed_warnings=["DPOP-3", "DPOP-4"],
                methodology_checks=0)


# Explicit names shared by native export and offline recovery.
REPORT_FILES = {
    "route_status.rpt": "export_route_status.rpt",
    "route_drc.rpt": "export_drc.rpt",
    "route_methodology.rpt": "export_methodology.rpt",
    "route_timing.rpt": "export_timing.rpt",
    "route_clocks.rpt": "export_clocks.rpt",
    "clock_interaction.rpt": "export_clock_interaction.rpt",
}


def review_export_artifacts(d, original_route, review):
    """Review only already produced files. No vendor execution."""
    if review_reports({name: d[path] for name, path in REPORT_FILES.items()}) != review:
        raise ValueError("reopened route review differs")
    if d["export_checks.txt"] != b"max=0.237\nmin=0.011\nfan=GND_OBUF_A12\naccumulator_ramb18=16\nphysical_release=NO\n":
        raise ValueError("export check identity")
    log = d["vivado_stdout.txt"].decode(errors="replace").splitlines()
    if log.count("M08_OPTION_B_TRACK_B_RMW_EXACT_EXPORT_COMPLETE") != 1 or log[-1:] != ["exit=0"]:
        raise ValueError("native export incomplete")
    bit = d["nbo1_option_b.bit"]
    header = parse_bit(bit)
    if header["design"].split(";")[0] != TOP:
        raise ValueError("bit design identity")
    with tempfile.TemporaryDirectory() as tmp:
        xsa = Path(tmp) / "nbo1_option_b.xsa"
        xsa.write_bytes(d["nbo1_option_b.xsa"])
        identity = inspect_xsa(xsa, bit, original_route)
    return dict(bitstream=dict(bytes=len(bit), sha256=sha(bit), header=header),
                xsa=dict(bytes=len(d["nbo1_option_b.xsa"]), sha256=sha(d["nbo1_option_b.xsa"]), **identity))


def verify_sources(d, names, original_rev, rev):
    observed = {k.removeprefix("inputs/"): v for k, v in d.items() if k.startswith("inputs/")}
    if set(observed) != set(names):
        raise ValueError("input set differs")
    for n, v in observed.items():
        if v != git_bytes(original_rev, n) or v != git_bytes(rev, n) or v != (ROOT / n).read_bytes():
            raise ValueError("source identity differs: " + n)


def verify_receipt(raw, rev):
    d = records(exact(raw, ROUTE_SHA, "Track B route archive", ROUTE_BYTES))
    if len(d) != 85 or d["owner_revision.txt"].decode().strip() != ROUTE_REV:
        raise ValueError("original receipt identity")
    verify_sources(d, route.INPUTS, ROUTE_REV, rev)
    r = json.loads(d["result.json"])
    if (r.get("status") != "M08_OPTION_B_NATIVE_ROUTE_REVIEW_ONLY" or r.get("hidden") != 1000
            or r.get("route_observed") is not True or "error" in r or
            any(r.get(k) is not False for k in ("physical_authorized", "board_access", "bitstream_created"))):
        raise ValueError("route scope")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "native_route_result.txt"
        path.write_bytes(d["native_route_result.txt"])
        native = route.parse_route(path, 1000)
    if r.get("native") != native or any(native.get(k) != v for k, v in (
            ("global_setup_slack_ns", "0.237"), ("global_hold_slack_ns", "0.011"),
            ("register_setup_slack_ns", "0.237"), ("register_hold_slack_ns", "0.011"),
            ("pl0_period_ns", "10.000"), ("global_timing_nonnegative", "1"),
            ("register_timing_nonnegative", "1"))):
        raise ValueError("route native timing identity")
    if json.loads(d["routed_checkpoints.json"]) != [dict(path=DCP, bytes=DCP_BYTES, sha256=DCP_SHA)]:
        raise ValueError("checkpoint receipt differs")
    return d, review_reports(d)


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


def export(out, original):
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
        d, review = verify_receipt(raw, rev)
        (receipt / "accepted_original_route.tar.gz").write_bytes(raw)
        (receipt / "route_review.json").write_text(json.dumps(review, indent=2) + "\n")
        result.update(route_sha256=ROUTE_SHA, route_revision=ROUTE_REV, hidden=1000,
                      checkpoint_sha256=DCP_SHA, linux_binding=False)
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
        if rc or "M08_OPTION_B_TRACK_B_RMW_EXACT_EXPORT_COMPLETE" not in (receipt / "vivado_stdout.txt").read_text(errors="replace").splitlines():
            raise ValueError("native export incomplete")
        verify_project(original, d)
        verify_project(work, d)
        files = {name: (receipt / name).read_bytes() for name in
                 (*REPORT_FILES.values(), "export_checks.txt", "vivado_stdout.txt",
                  "nbo1_option_b.bit", "nbo1_option_b.xsa")}
        result.update(status=PASS, **review_export_artifacts(files, d, review))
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
    a = ap.parse_args()
    out = a.out.resolve(strict=True)
    original = a.route_dir.resolve(strict=True)
    base = (Path.home() / "Thesis_Evidence/M08").resolve()
    if (out.parent != base or original.parent != base or out == original or
            not out.name.startswith("m08_option_b_track_b_rmw_export_") or
            not out.is_dir() or any(out.iterdir())):
        ap.error("fresh separate M08 export directory required")
    return export(out, original)


if __name__ == "__main__":
    raise SystemExit(main())
