#!/usr/bin/env python3
"""Export only the accepted guarded Track A routed checkpoint; no board."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

import m08_option_b_native_route as route
import m08_option_b_stage_guarded_linux as stage
import m08_option_b_build_guarded_linux as linux
import zipfile
from m08_application_track_b_native_export import checked_file, inspect_xsa
from m08_m085_diagnostic_export import parse_bit
from m08_m085_qualified_physical_session import exact, records, git_bytes

ROOT = route.ROOT
ROUTE_SHA = stage.ROUTE_SHA
ROUTE_REV = stage.ROUTE_REV
LINUX_SHA = "f4b3c288e525674d6cef42b601d6c0e5f95f9ec20c3fc7fbf0d00b24259e7a53"
LINUX_REV = "db231592cef23daea6af5c2f4f15ed16b4a16213"
LINUX_BYTES = 7670341
DCP_SHA = stage.DCP_SHA
DCP_BYTES = stage.DCP_BYTES
PROJECT = "nbo1_option_b_route"
TOP = PROJECT + "_wrapper"
DCP = f"project/{PROJECT}.runs/impl_1/{TOP}_routed.dcp"
XPR = f"project/{PROJECT}.xpr"
TCL = "scripts/m08_option_b_guarded_export.tcl"
ARCHIVE = "original_option_b_guarded_export.tar.gz"
PASS = "M08_OPTION_B_GUARDED_OFFLINE_EXPORT_REVIEW_ONLY"
INPUTS = tuple(sorted(set(stage.INPUTS) | {
    TCL, "scripts/m08_option_b_guarded_export.py",
    "tests/test_m08_option_b_guarded_export.py",
    "scripts/m08_option_b_build_guarded_linux.py",
    "scripts/m08_application_track_b_native_export.py",
    "scripts/m08_m085_diagnostic_export.py",
    "scripts/m08_m085_qualified_physical_session.py",
}))
sha = route.sha


def review_reports(d):
    status = d["route_status.rpt"].decode("ascii")
    for key, value in (("# of routable nets", 18546),
                       ("# of fully routed nets", 18546),
                       ("# of nets with routing errors", 0)):
        if re.findall(re.escape(key) + r"\.*\s*:\s*(\d+)\s*:", status) != [str(value)]:
            raise ValueError("route status: " + key)
    for name in ("route_drc.rpt", "route_methodology.rpt"):
        if re.findall(rb"Checks found:\s*(\d+)\s*(?:\n|$)", d[name]) != [b"0"]:
            raise ValueError("nonclean " + name)
    pattern = (r"^\s*0\.973\s+0\.000\s+0\s+(\d+)\s+0\.011\s+0\.000"
               r"\s+0\s+(\d+)\s+(-?\d+\.\d+)\s+0\.000\s+0\s+(\d+)\s*$")
    rows = re.findall(pattern, d["route_timing.rpt"].decode("ascii"), re.M)
    if len(rows) != 1 or float(rows[0][2]) < 0 or any(int(rows[0][i]) <= 0 for i in (0, 1, 3)):
        raise ValueError("accepted timing summary differs")
    return dict(setup_ns=0.973, hold_ns=0.011, routed_nets=18546,
                drc_checks=0, methodology_checks=0)


def verify_sources(d, names, original_rev, rev):
    observed = {k.removeprefix("inputs/"): v for k, v in d.items() if k.startswith("inputs/")}
    if set(observed) != set(names):
        raise ValueError("input set differs")
    for n, v in observed.items():
        if v != git_bytes(original_rev, n) or v != git_bytes(rev, n) or v != (ROOT / n).read_bytes():
            raise ValueError("source identity differs: " + n)


def verify_receipts(raw, linux_raw, rev):
    binding = stage.review_route(raw)
    d = records(exact(raw, ROUTE_SHA, "guarded compact route archive", stage.ROUTE_BYTES))
    l = records(exact(linux_raw, LINUX_SHA, "guarded compact Linux archive", LINUX_BYTES))
    if len(d) != 133 or len(l) != 124 or l["owner_revision.txt"].decode().strip() != LINUX_REV:
        raise ValueError("original receipt counts/revision")
    verify_sources(l, set(stage.INPUTS) | {"scripts/m08_option_b_build_guarded_linux.py"}, LINUX_REV, rev)
    if l["accepted_guarded_route.tar.gz"] != raw or json.loads(l["route_binding.json"]) != binding:
        raise ValueError("Linux nested route binding")
    if json.loads(d["routed_checkpoints.json"]) != [dict(path=DCP, bytes=DCP_BYTES, sha256=DCP_SHA)]:
        raise ValueError("checkpoint receipt differs")
    lr = json.loads(l["result.json"])
    if (lr.get("status") != "M08_OPTION_B_GUARDED_LINUX_BUILD_ONLY_PASS" or
            lr.get("linux_built") is not True or "error" in lr or lr.get("route_binding") != binding or
            any(lr.get(k) is not False for k in ("physical_authorized","board_access","vivado_run",
                "owner_enabled","dt_enabled","bl31_built","console_route_final"))):
        raise ValueError("Linux scope")
    w = json.loads(l["workload.json"])
    meta = lr["layout"]
    if meta["layout"] != w or any(w.get(k) != v for k,v in dict(
            hidden=32,lanes=16,trace=0,frames=1024,first=0,
            weight_sha256="702fc63eb1686a1da03392a481b0db6d32ba0dbc1c632df1bb9476f85a0d8781",
            pixels_sha256="739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e").items()):
        raise ValueError("Linux workload identity")
    if any(meta.get(k)!=v for k,v in dict(abi=0x20000,frame_bytes=344,capture_bytes=352256,
            trace_cap=1,trace_mode=0,route_archive_sha256=ROUTE_SHA,
            routed_checkpoint_sha256=DCP_SHA,capture_path="option_b_profile_capture_v2").items()):
        raise ValueError("Linux capture identity")
    for name,digest in {
        "Image":"67c8f6194a438177671362bdc10137de9909bf1f8c250da605832f9941edbb3b",
        "linux_Image_padded.bin":"fc3f79d9abda780cc95f0859cc9d05d772493df71b910e72c9a5271767126bde",
        "application_disabled.dtb":"1251c916246316bd22efed92fe0d00494f41db4db1292d702dfc44662aedaaf1",
        "initramfs.cpio":"9eb93b33cc8d92bd6bfadbcd09e5be137ccd24b202405284c3e1143eb5a70c54",
        "bl33.bin":"e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb",
    }.items():
        exact(l[name],digest,name)
    linux.validate_dt(l["application_disabled.dtb"])
    stage.check_owner_binary(l["owner.o"])
    stage.check_symbols(l["owner_readelf.txt"].decode(),32)
    stage.check_pid1(l["init_readelf.txt"].decode(),l["init.elf"])
    return d,l,review_reports(d)


def verify_ps_init(path,d):
    with zipfile.ZipFile(path) as z:
        result={}
        for name in ("psu_init.c","psu_init.h","psu_init.tcl"):
            candidates=[v for n,v in d.items() if n.startswith("project/") and Path(n).name==name]
            members=[n for n in z.namelist() if Path(n).name==name]
            if len(members)!=1 or not candidates or z.read(members[0]) not in candidates:
                raise ValueError("XSA PS initialization differs: "+name)
            result[name]=sha(z.read(members[0]))
        return result


def verify_project(root, d):
    exact(checked_file(root, DCP).read_bytes(), DCP_SHA, "routed DCP", DCP_BYTES)
    checked_file(root, XPR)
    pins = {n: v for n, v in d.items() if n.startswith("project/")}
    if not any(n.endswith(".bd") for n in pins) or not any(n.endswith(".hwh") for n in pins):
        raise ValueError("missing BD/HWH evidence")
    for n,v in d.items():
        if n.startswith("rtl_snapshot/"):
            pins["receipt/" + n] = v
    for n in ("fan.xdc", "generated_wrapper.v"):
        pins[n] = d[n]
    for n, v in pins.items():
        if checked_file(root, n).read_bytes() != v:
            raise ValueError("original project drift: " + n)


def copy_project(root, work, d):
    verify_project(root, d)
    for name in ("project", "receipt/rtl_snapshot"):
        src = root / name
        if src.is_symlink() or not src.is_dir():
            raise ValueError("invalid project directory")
        for path in src.rglob("*"):
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise ValueError("unsafe project member: " + str(path))
        (work / name).parent.mkdir(parents=True,exist_ok=True)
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
        raw = checked_file(original, "original_option_b_guarded_native_route.tar.gz").read_bytes()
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
        if rc or "M08_OPTION_B_GUARDED_EXACT_EXPORT_COMPLETE" not in (receipt / "vivado_stdout.txt").read_text(errors="replace").splitlines():
            raise ValueError("native export incomplete")
        verify_project(original, d)
        verify_project(work, d)
        bit = (receipt / "nbo1_option_b.bit").read_bytes()
        header = parse_bit(bit)
        if header["design"].split(";")[0] != TOP:
            raise ValueError("bit design identity")
        xsa = receipt / "nbo1_option_b.xsa"
        identity = inspect_xsa(xsa, bit, d)
        identity["ps_init_sha256"] = verify_ps_init(xsa,d)
        reopened = review_reports({n:(receipt / ("export_"+n.removeprefix("route_") if n!="route_status.rpt" else "export_route_status.rpt")).read_bytes()
                                   for n in ("route_status.rpt","route_drc.rpt","route_methodology.rpt","route_timing.rpt")})
        if reopened != review:
            raise ValueError("reopened route report differs")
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
            not out.name.startswith("m08_option_b_guarded_export_") or
            not out.is_dir() or any(out.iterdir())):
        ap.error("fresh separate M08 export directory required")
    return export(out, original, a.linux_archive.resolve(strict=True))


if __name__ == "__main__":
    raise SystemExit(main())
