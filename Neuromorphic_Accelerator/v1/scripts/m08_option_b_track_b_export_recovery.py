#!/usr/bin/env python3
"""Recover the exact completed scaled export from its immutable incomplete receipt.
No Vivado, hardware, reroute, boot or mutation of accepted originals.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tarfile

import m08_option_b_track_b_export as e

ROOT = e.ROOT
ORIGINAL_SHA = "b94fdc438e434d4b7e9b1af39928acf492dbe86498334518810a3ae5a1b5c39a"
ORIGINAL_BYTES = 3143520
ORIGINAL_REV = "2abea61a2fd8790531ac5ae12c07fc4d4eaf89ca"
BIT_SHA = "01717bb9d8951596b1447fd3e76493e06ea44890c8a37857b8ffd1d89c263563"
XSA_SHA = "14ac0c43a99d0ecd0957e029ba864062c2781b42c268789472061eabe7f4d14a"
HWH_SHA = "3268188ed00619d53e4addbcb321ec56fb4a6c9f39c867935d48657ae2274ba8"
PASS = "M08_OPTION_B_TRACK_B_EXPORT_RECOVERED_REVIEW_ONLY"
ARCHIVE = "original_option_b_track_b_export_recovery.tar.gz"
INPUTS = ("scripts/m08_option_b_track_b_export_recovery.py",
          "tests/test_m08_option_b_track_b_export_recovery.py", *e.INPUTS)


def verify(raw, rev):
    d = e.records(e.exact(raw, ORIGINAL_SHA, "original scaled export", ORIGINAL_BYTES))
    if len(d) != 42 or d["owner_revision.txt"].decode().strip() != ORIGINAL_REV:
        raise ValueError("original export identity")
    observed = {k.removeprefix("inputs/"): v for k, v in d.items() if k.startswith("inputs/")}
    if set(observed) != set(e.INPUTS):
        raise ValueError("original input set")
    for n, v in observed.items():
        if v != e.git_bytes(ORIGINAL_REV, n):
            raise ValueError("original export source identity: " + n)
        # Only the Python verifier and its tests were repaired.
        if n not in ("scripts/m08_option_b_track_b_export.py", "tests/test_m08_option_b_track_b_export.py"):
            if v != e.git_bytes(rev, n) or v != (ROOT / n).read_bytes():
                raise ValueError("unchanged export input differs: " + n)
    old = json.loads(d["result.json"])
    expected = dict(status="INCOMPLETE", physical_release=False, physical_authorized=False,
                    boot_authorized=False, arm_authorized=False, board_access=False, reroute=False,
                    route_sha256=e.ROUTE_SHA, route_revision=e.ROUTE_REV, hidden=1000,
                    checkpoint_sha256=e.DCP_SHA, linux_binding=False,
                    error="[Errno 2] No such file or directory: '/home/dna/Thesis_Evidence/M08/m08_option_b_track_b_export_Npx7ysVn/receipt/export_status.rpt'")
    if old != expected:
        raise ValueError("not the reviewed filename-only failure")
    route, review = e.verify_receipt(d["accepted_original_route.tar.gz"], rev)
    if json.loads(d["route_review.json"]) != review:
        raise ValueError("original route review mismatch")
    e.exact(d["nbo1_option_b.bit"], BIT_SHA, "exported bit", 7797839)
    e.exact(d["nbo1_option_b.xsa"], XSA_SHA, "exported XSA", 1815077)
    identity = e.review_export_artifacts(d, route, review)
    if identity["xsa"]["hwh_sha256"] != HWH_SHA:
        raise ValueError("HWH identity")
    return dict(original_sha256=ORIGINAL_SHA, original_revision=ORIGINAL_REV,
                route_sha256=e.ROUTE_SHA, route_revision=e.ROUTE_REV, hidden=1000,
                checkpoint_sha256=e.DCP_SHA, route_review=review, **identity)


def recover(out, archive):
    receipt = out / "receipt"
    receipt.mkdir()
    result = dict(status="INCOMPLETE", physical_release=False, physical_authorized=False,
                  boot_authorized=False, arm_authorized=False, board_access=False,
                  reroute=False, vivado_run=False, linux_binding=False)
    try:
        rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        (receipt / "owner_revision.txt").write_text(rev + "\n")
        for n in INPUTS:
            data = (ROOT / n).read_bytes()
            if data != e.git_bytes(rev, n):
                raise ValueError("uncommitted recovery input: " + n)
            dest = receipt / "inputs" / n
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        raw = archive.read_bytes()
        identity = verify(raw, rev)
        (receipt / "accepted_original_export.tar.gz").write_bytes(raw)
        result.update(identity, status=PASS)
    except Exception as exc:
        result["error"] = str(exc)
    finally:
        (receipt / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        rows = [e.sha(f.read_bytes()) + "  " + f.relative_to(receipt).as_posix()
                for f in sorted(receipt.rglob("*")) if f.is_file()]
        (receipt / "SHA256SUMS").write_text("\n".join(rows) + "\n")
        with tarfile.open(out / ARCHIVE, "x:gz") as ar:
            ar.add(receipt, arcname="receipt")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == PASS else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--archive", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    base = (Path.home() / "Thesis_Evidence/M08").resolve()
    out = a.out.resolve(strict=True)
    archive = a.archive.resolve(strict=True)
    if (out.parent != base or not out.name.startswith("m08_option_b_track_b_export_recovery_")
            or not out.is_dir() or any(out.iterdir()) or a.archive.is_symlink()
            or not archive.is_file() or not archive.is_relative_to(base)
            or archive == out or archive.is_relative_to(out)):
        ap.error("existing original archive and fresh separate recovery directory required")
    return recover(out, archive)


if __name__ == "__main__":
    raise SystemExit(main())
