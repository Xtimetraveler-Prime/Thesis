#!/usr/bin/env python3
"""Offline NPS1 bit/XSA export from the exact accepted route; no hardware access."""
import argparse
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import tarfile
import zipfile

import m08_application_native_route as route
from m08_m085_qualified_physical_session import records
from m08_m085_diagnostic_export import parse_bit

ROOT = route.ROOT
ROUTE_SHA = "a7649aa2c45b3f65c523bbc7510b6b7d6475d05faaaef52bb513f974c38804e6"
ROUTE_REV = "5d9b6b9dedb77ddfd601ca5bb454602b6f293be1"
DCP_SHA = "310ca2e775d1eea88c2dc0a63886cd3f1fd0b732d103706b982d3ce2a8ab193b"
DCP_BYTES = 9008493
TOP = "nps1_application_route_wrapper"
PROJECT = "nps1_application_route"
DCP = f"project/{PROJECT}.runs/impl_1/{TOP}_routed.dcp"
XPR = f"project/{PROJECT}.xpr"
TCL = "scripts/m08_application_native_export.tcl"
INPUTS = [TCL, "scripts/m08_application_native_export.py",
          "scripts/m08_application_native_route.py",
          "scripts/m08_m085_qualified_physical_session.py",
          "scripts/m08_m085_diagnostic_export.py",
          "tests/test_m08_application_native_export.py"]
sha = route.sha


def verify_receipts(raw, linux):
    if len(raw) != 538095 or sha(raw) != ROUTE_SHA:
        raise ValueError("require exact accepted route archive")
    workload = route.verify_linux(linux)
    d = records(raw)
    if len(d) != 81 or d["owner_revision.txt"].decode().strip() != ROUTE_REV:
        raise ValueError("route receipt identity")
    if d["accepted_linux_sha256.txt"].decode().strip() != route.LINUX_SHA or json.loads(d["workload.json"]) != workload:
        raise ValueError("route/Linux workload disagreement")
    if {n for n in d if n.startswith("inputs/")} != {"inputs/" + n for n in route.INPUTS}:
        raise ValueError("route source set mismatch")
    for n in route.INPUTS:
        if d["inputs/" + n] != route.git_bytes(ROUTE_REV, n):
            raise ValueError("route source identity: " + n)
    r = json.loads(d["result.json"])
    if (r.get("status") != "M08_APPLICATION_NATIVE_ROUTE_REVIEW_ONLY" or r.get("route_observed") is not True or
            any(r.get(k) is not False for k in ("physical_release", "arm_authorized", "board_access", "bitstream_created"))):
        raise ValueError("route receipt scope")
    if json.loads(d["routed_checkpoints.json"]) != [{"path": DCP, "bytes": DCP_BYTES, "sha256": DCP_SHA}]:
        raise ValueError("checkpoint receipt mismatch")
    return d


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
    for name in route.SOURCES:
        pins["rtl_snapshot/" + Path(name).name] = d["inputs/" + name]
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
    result = {"status": "INCOMPLETE", "physical_release": False, "boot_authorized": False,
              "arm_authorized": False, "board_access": False, "reroute": False}
    try:
        rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        (receipt / "owner_revision.txt").write_text(rev + "\n")
        for name in INPUTS:
            data = (ROOT / name).read_bytes()
            if data != route.git_bytes(rev, name):
                raise ValueError("uncommitted export input: " + name)
            dest = receipt / "inputs" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        d = verify_receipts((original / "original_application_native_route.tar.gz").read_bytes(),
                            linux_archive.read_bytes())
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
        if rc or "M08_NPS1_EXACT_EXPORT_COMPLETE" not in (receipt / "vivado_stdout.txt").read_text(errors="replace").splitlines():
            raise ValueError("native export incomplete")
        verify_project(original, d)
        verify_project(work, d)
        bit = (receipt / "nps1_application.bit").read_bytes()
        header = parse_bit(bit)
        if header["design"].split(";")[0] != TOP:
            raise ValueError("bitstream design mismatch")
        xsa = receipt / "nps1_application.xsa"
        identity = inspect_xsa(xsa, bit, d)
        result.update(status="M08_NPS1_OFFLINE_EXPORT_REVIEW_ONLY",
                      bitstream={"bytes": len(bit), "sha256": sha(bit), "header": header},
                      xsa={"bytes": xsa.stat().st_size, "sha256": sha(xsa.read_bytes()), **identity})
    except Exception as exc:
        result["error"] = str(exc)
    finally:
        (receipt / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        rows = [sha(f.read_bytes()) + "  " + f.relative_to(receipt).as_posix() for f in sorted(receipt.rglob("*")) if f.is_file()]
        (receipt / "SHA256SUMS").write_text("\n".join(rows) + "\n")
        with tarfile.open(out / "original_application_native_export.tar.gz", "x:gz") as ar:
            ar.add(receipt, arcname="receipt")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "M08_NPS1_OFFLINE_EXPORT_REVIEW_ONLY" else 1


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
            not out.name.startswith("m08_application_native_export_") or
            not out.is_dir() or any(out.iterdir())):
        ap.error("fresh separate M08 export directory required")
    return export(out, original, a.linux_archive.resolve(strict=True))


if __name__ == "__main__":
    raise SystemExit(main())
