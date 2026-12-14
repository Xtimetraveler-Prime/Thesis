#!/usr/bin/env python3
"""Offline Track B trace-off bit/XSA export from exact reviewed route; no hardware access."""
import argparse
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import tarfile
import zipfile

import m08_application_track_b_trace_off_route as route
import m08_application_native_export as prior
import re
import tempfile
from m08_m085_qualified_physical_session import records
from m08_m085_diagnostic_export import parse_bit

ROOT = route.ROOT
SELF = "scripts/m08_application_track_b_trace_off_export.py"
TEST = "tests/test_m08_application_track_b_trace_off_export.py"
PASS = "M08_TRACK_B_TRACE_OFF_EXPORT_REVIEW_ONLY"
ARCHIVE = "original_application_track_b_trace_off_native_export.tar.gz"
ROUTE_SHA = "b6867143841c1856f83ae4bc0c4e051e961464b4bcd813b3938c4a1629b19030"
ROUTE_REV = "2cc2aa0e5a05bdd91c01dedbef223331838c89ef"
DCP_SHA = "de77674ff45704633e2d8a770062c1d16f529f64882732589889a699aaf2ae03"
DCP_BYTES = 8319659
ROUTE_BYTES = 10135478
TOP = "nps1_application_route_wrapper"
PROJECT = "nps1_application_route"
DCP = f"project/{PROJECT}.runs/impl_1/{TOP}_routed.dcp"
XPR = f"project/{PROJECT}.xpr"
TCL = "scripts/m08_application_track_b_trace_off_export.tcl"
INPUTS = tuple(dict.fromkeys((*route.INPUTS,TCL,SELF,TEST,
    "scripts/m08_application_native_export.py","scripts/m08_application_native_export.tcl",
    "scripts/m08_m085_diagnostic_export.py")))
sha = route.sha


def review_reports(d):
    """Inspect original full reports before any vendor export."""
    status=d["route_status.rpt"].decode("ascii")
    for key,expected in (("# of logical nets",24166),("# of routable nets",13587),
                         ("# of fully routed nets",13587),("# of nets with routing errors",0)):
        hits=re.findall(re.escape(key)+r"\.*\s*:\s*(\d+)\s*:",status)
        if hits!=[str(expected)]:
            raise ValueError("route report: "+key)
    for name in ("route_drc.rpt","route_methodology.rpt"):
        if re.findall(rb"Checks found:\s*(\d+)\s*(?:\n|$)",d[name])!=[b"0"]:
            raise ValueError("nonclean "+name)
    timing=d["route_timing.rpt"].decode("ascii")
    # Vivado Design Timing Summary: WNS, TNS, failing endpoints, total,
    # WHS, THS, failing endpoints, total, WPWS, TPWS, failing, total.
    rows=re.findall(r"^\s*(1\.672)\s+(0\.000)\s+(0)\s+(\d+)\s+(0\.015)\s+(0\.000)\s+(0)\s+(\d+)\s+(-?\d+\.\d+)\s+(0\.000)\s+(0)\s+(\d+)\s*$",timing,re.M)
    if len(rows)!=1 or rows[0][3]!="32209" or rows[0][7]!="32209" or rows[0][8]!="3.500" or rows[0][11]!="9679":
        raise ValueError("full design timing summary not exact clean setup/hold/pulse")
    categories=("no_clock","constant_clock","pulse_width_clock","unconstrained_internal_endpoints",
                "no_input_delay","no_output_delay","multiple_clock","generated_clocks","loops",
                "partial_input_delay","partial_output_delay","latch_loops")
    checks=re.findall(r"^\s*(\d+)\. checking (\w+) \((\d+)\)\s*$",timing,re.M)
    expected=[(str(i),name,"0") for i,name in enumerate(categories,1)]
    if checks!=expected+expected:
        raise ValueError("trace-off timing coverage categories")
    util=d["route_utilization.rpt"]
    if not re.search(rb"\| nps1_application_route_wrapper\s*\|\s*\(top\)\s*\|\s*11756\s*\|\s*11084\s*\|\s*672\s*\|\s*0\s*\|\s*9004\s*\|\s*0\s*\|\s*0\s*\|\s*0\s*\|\s*0\s*\|",util):
        raise ValueError("missing utilization report")
    for name in ("route_clocks.rpt","route_cdc.rpt","clock_interaction.rpt","route_io.rpt",
                 "validated_interfaces.txt","route_active.txt","synth_active.txt",
                 "fan_routed.txt","console_ps.txt","impl_status.txt"):
        if not d[name].strip():raise ValueError("missing "+name)
    return dict(setup_ns=1.672,hold_ns=0.015,pulse_width_slack_ns=float(rows[0][8]),
                routed_nets=13587,drc_checks=0,methodology_checks=0,timed_endpoints=32209,
                pulse_endpoints=9679,zero_check_timing_categories=12,total_luts=11756,flip_flops=9004,
                utilization_sha256=sha(util),cdc_report_sha256=sha(d["route_cdc.rpt"]))


def check_linux_review(archived,current,rev):
    # Replaying the same original at a later commit changes only review_revision.
    if archived.get("review_revision")!=ROUTE_REV or current.get("review_revision")!=rev:
        raise ValueError("Linux review revision provenance")
    route.prior.exact_json(archived,dict(current,review_revision=ROUTE_REV),"Linux review")


def verify_receipts(raw,linux,rev):
    route.q.exact(raw,ROUTE_SHA,"exact independently reviewed trace-off route archive",ROUTE_BYTES)
    d=records(raw)
    if len(d)!=124 or d["owner_revision.txt"].decode().strip()!=ROUTE_REV:
        raise ValueError("route receipt revision")
    if d["accepted_original_track_b_linux_build.tar.gz"]!=linux:
        raise ValueError("nested Linux original mismatch")
    w,files,script,review=route.verify_linux(linux,rev)
    route.prior.exact_json(json.loads(d["workload.json"]),w,"route workload")
    check_linux_review(json.loads(d["linux_review.json"]),review,rev)
    if d["accepted_linux_sha256.txt"].decode().strip()!=route.LINUX_SHA:
        raise ValueError("Linux digest mismatch")
    if set(route.prior.subset(d,"inputs/"))!=set(route.INPUTS):
        raise ValueError("route input set")
    for name,v in route.prior.subset(d,"inputs/").items():
        if v!=route.q.git_bytes(ROUTE_REV,name) or v!=route.q.git_bytes(rev,name) or v!=(ROOT/name).read_bytes():
            raise ValueError("route source drift "+name)
    expected={Path(name).name:v for name,v in files.items() if name.startswith("rtl/")}
    if route.prior.subset(d,"rtl_snapshot/")!=expected or d[route.SCRIPT]!=script:
        raise ValueError("route source snapshot mismatch")
    r=json.loads(d["result.json"])
    if (r.get("status")!=route.PASS or r.get("profile")!="trace_off" or r.get("frames")!=3 or
        r.get("trace") is not False or r.get("route_observed") is not True or
        r.get("timing_nonnegative") is not True or "error" in r or
        any(r.get(k) is not False for k in ("physical_release","arm_authorized","board_access",
            "bitstream_created","native_acceptance","physical_authorized"))):
        raise ValueError("route receipt scope")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"native_route_result.txt";path.write_bytes(d["native_route_result.txt"])
        native=route.parse_route(path)
    route.prior.exact_json(r["native"],native,"native result")
    if any(native[k]!=v for k,v in (("register_setup_slack_ns","1.672"),("global_setup_slack_ns","1.672"),
        ("register_hold_slack_ns","0.015"),("global_hold_slack_ns","0.015"))):
        raise ValueError("reported slack identity")
    if json.loads(d["routed_checkpoints.json"])!=[dict(path=DCP,bytes=DCP_BYTES,sha256=DCP_SHA)]:
        raise ValueError("checkpoint receipt identity")
    if not d["vivado_stdout.txt"].endswith(b"\nexit=0\n"):
        raise ValueError("route process exit")
    return d,review_reports(d)


def checked_file(root, name):
    path = root
    for part in PurePosixPath(name).parts:
        if part in ("..", "/", "."):
            raise ValueError("unsafe input path")
        path = path / part
        if path.is_symlink():
            raise ValueError("symlink input: " + name)
    if not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("missing/escaped input: " + name)
    return path


def verify_project(root, d):
    checkpoint = checked_file(root, DCP)
    if checkpoint.stat().st_size != DCP_BYTES or sha(checkpoint.read_bytes()) != DCP_SHA:
        raise ValueError("original routed DCP identity mismatch")
    checked_file(root, XPR)
    pins = {n: b for n, b in d.items() if n.startswith("project/")}
    if not any(n.endswith(".bd") for n in pins) or not any(n.endswith(".hwh") for n in pins):
        raise ValueError("missing accepted BD/HWH evidence")
    pins.update({n:v for n,v in d.items() if n.startswith("rtl_snapshot/")})
    for name in ("fan.xdc", "generated_wrapper.v"):
        pins[name] = d[name]
    for name, data in pins.items():
        if checked_file(root, name).read_bytes() != data:
            raise ValueError("original project identity mismatch: " + name)
    return pins


def copy_project(root, work, d):
    verify_project(root, d)
    for name in ("project", "rtl_snapshot"):
        src = root / name
        if src.is_symlink() or not src.is_dir():
            raise ValueError("invalid project tree")
        for path in src.rglob("*"):
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise ValueError("unsupported project member: " + str(path))
        shutil.copytree(src, work / name)
    for name in ("fan.xdc", "generated_wrapper.v"):
        shutil.copyfile(checked_file(root, name), work / name)
    verify_project(work, d)


def inspect_xsa(path, bit, d):
    """Require embedded exact bit and accepted hardware handoff, no extraction."""
    with zipfile.ZipFile(path) as z:
        names = set()
        bits, hwh = [], []
        for info in z.infolist():
            name = info.filename
            p = PurePosixPath(name.rstrip("/"))
            mode = info.external_attr >> 16
            if (not p.parts or p.is_absolute() or ".." in p.parts or "\\" in name or
                    p.as_posix() != name.rstrip("/") or p.as_posix() in names or
                    stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)):
                raise ValueError("unsafe/duplicate XSA member: " + name)
            names.add(p.as_posix())
            if info.is_dir():
                continue
            if p.suffix.lower() == ".bit":
                bits.append(info)
            if p.suffix.lower() == ".hwh":
                hwh.append(info)
        if sum(i.file_size for i in z.infolist()) > 256 * 1024 * 1024:
            raise ValueError("oversized XSA")
        if z.testzip() is not None:
            raise ValueError("XSA CRC failure")
        if len(bits) != 1 or z.read(bits[0]) != bit:
            raise ValueError("XSA embedded bit differs")
        accepted = {b for n, b in d.items() if n.startswith("project/") and n.endswith(".hwh")}
        if len(hwh) != 1 or z.read(hwh[0]) not in accepted:
            raise ValueError("XSA HWH differs from accepted project")
        return {"embedded_bit": bits[0].filename, "hwh": hwh[0].filename,
                "hwh_sha256": sha(z.read(hwh[0]))}


def export(out, original, linux_archive):
    receipt = out / "receipt"
    receipt.mkdir()
    result = {"status": "INCOMPLETE", "profile":"trace_off", "frames":3, "trace":False,
              "native_acceptance":False, "physical_authorized":False,
              "physical_release": False, "boot_authorized": False,
              "arm_authorized": False, "board_access": False, "reroute": False}
    try:
        rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        (receipt / "owner_revision.txt").write_text(rev + "\n")
        for name in INPUTS:
            data = (ROOT / name).read_bytes()
            if data != route.q.git_bytes(rev, name):
                raise ValueError("uncommitted export input: " + name)
            dest = receipt / "inputs" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        raw = (original / route.ARCHIVE).read_bytes()
        d, review = verify_receipts(raw, linux_archive.read_bytes(), rev)
        (receipt / "accepted_original_track_b_native_route.tar.gz").write_bytes(raw)
        (receipt / "route_review.json").write_text(json.dumps(review,indent=2)+"\n")
        for name in ("route_utilization.rpt","route_timing.rpt","route_drc.rpt","route_methodology.rpt","route_cdc.rpt","route_status.rpt"):
            (receipt/name).write_bytes(d[name])
        work = out / "workspace"
        work.mkdir()
        copy_project(original, work, d)
        result.update(route_sha256=ROUTE_SHA, linux_sha256=route.LINUX_SHA, checkpoint_sha256=DCP_SHA,
                      local_xpr_sha256=sha((work / XPR).read_bytes()))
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
        if rc or "M08_TRACK_B_TRACE_OFF_EXACT_EXPORT_COMPLETE" not in (receipt / "vivado_stdout.txt").read_text(errors="replace").splitlines():
            raise ValueError("native export incomplete")
        verify_project(original, d)
        verify_project(work, d)
        bit = (receipt / "nps1_application.bit").read_bytes()
        header = parse_bit(bit)
        if header["design"].split(";")[0] != TOP:
            raise ValueError("bitstream design mismatch")
        xsa = receipt / "nps1_application.xsa"
        identity = inspect_xsa(xsa, bit, d)
        result.update(status=PASS,
                      bitstream={"bytes": len(bit), "sha256": sha(bit), "header": header},
                      xsa={"bytes": xsa.stat().st_size, "sha256": sha(xsa.read_bytes()), **identity})
    except Exception as exc:
        result["error"] = str(exc)
    finally:
        (receipt / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        rows = [sha(f.read_bytes()) + "  " + f.relative_to(receipt).as_posix() for f in sorted(receipt.rglob("*")) if f.is_file()]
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
    if (a.out.is_symlink() or a.route_dir.is_symlink() or a.linux_archive.is_symlink() or
            out.parent != base or original.parent != base or out == original or
            not original.name.startswith("m08_track_b_trace_off_native_route_") or
            a.linux_archive.resolve(strict=True).parent.parent != base or
            a.linux_archive.name != route.l.ARCHIVE or
            not out.name.startswith("m08_track_b_trace_off_native_export_") or
            not out.is_dir() or any(out.iterdir())):
        ap.error("fresh separate M08 export directory required")
    return export(out, original, a.linux_archive.resolve(strict=True))


if __name__ == "__main__":
    raise SystemExit(main())
