#!/usr/bin/env python3
"""Recover native reports from the *existing* owner v2 routed project.

No Vivado invocation, synthesis, routing, source mutation, bitstream or board
access. The original project was excluded from the uploaded archive; its
reports/checkpoint are newly observed, NOT part of the earlier pinned ledger.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tarfile
import tempfile

from m08_m085_fixed_integrated_v2_review import EXPECTED, SOURCE_MAP, ROOT
from m08_m085_retained_native_review import digest, regular_under, require

ORIGINAL_NAME = "m08_m085_fixed_integrated_v2_20261129T233036Z_xNY0ZaBK"
ORIGINAL_REV = "cdb0bf06dd4fb8e98bf5aa754c2f935f297ccb08"
ORIGINAL_LEDGER = "4944fd3f516276315a7698cad0a6c4c6c7cf032fdb732b4c6bedb026446f7411"
ORIGINAL_ARCHIVE = "58c7ed68aa978a17ca70f0182ae432bcfdcb2a6186e791f9a3f4ee5c7a1e5201"
TOP = "m08_m085_fixed_integrated_v2_bd_wrapper"
IMPL = "project/m08_m085_fixed_integrated_v2_bd.runs/impl_1"
REPORT_SUFFIXES = ("timing_summary_routed", "route_status", "drc_routed",
                   "methodology_drc_routed", "clock_utilization_routed",
                   "bus_skew_routed")
OPTIONAL_SUFFIXES = ("power_routed", "incremental_reuse_routed")
MARKERS = ("INFO: [Route 35-16] Router Completed Successfully",
           "route_design completed successfully",
           "CRITICAL WARNING: [Timing 38-282] The design failed to meet the timing requirements.",
           "Fixed integrated route failed; preserve original logs")

def verify_original(original):
    require(original.name == ORIGINAL_NAME and original.is_dir() and
            not original.is_symlink(), "wrong original v2 directory")
    ledger = regular_under(original, "99_evidence_sha256.txt")
    require(digest(ledger) == ORIGINAL_LEDGER, "original v2 ledger changed")
    seen = {}
    for line in ledger.read_text().splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (?:\./)?([A-Za-z0-9_./-]+)", line)
        require(match is not None, "invalid ledger row")
        sha, name = match.groups()
        require(name in EXPECTED and name not in seen, "unexpected ledger file")
        require(digest(regular_under(original, name)) == sha, "original hash mismatch: "+name)
        seen[name] = sha
    require(len(seen) == 29 and set(SOURCE_MAP) <= set(seen), "incomplete original ledger")
    for name, source in SOURCE_MAP.items():
        require(digest(ROOT/source) == seen[name], "original source mismatch: "+source)
    actual = set()
    for parent, dirs, files in os.walk(original):
        parent = Path(parent)
        if parent == original and "project" in dirs:
            dirs.remove("project")
        for name in dirs + files:
            require(not (parent/name).is_symlink(), "symlink in original receipt")
        for name in files:
            actual.add((parent/name).relative_to(original).as_posix())
    require(actual == set(seen)|{"99_evidence_sha256.txt"}, "original receipt file-set drift")
    require((original/"02_vivado_exit_status.txt").read_text() == "vivado_exit_status=1\n",
            "wrong original exit status")
    context = (original/"06_context.txt").read_text()
    require("source_revision="+ORIGINAL_REV+"\n" in context and
            "physical_programming_authorized=NO\n" in context, "wrong original context")
    log = (original/"04_stdout.txt").read_text()
    require(all(marker in log for marker in MARKERS), "original route/timing/status markers missing")
    require(TOP+"_routed.dcp' has been generated." in log, "original checkpoint marker missing")
    return seen

def copy_new(source, dest):
    before = digest(source)
    with source.open("rb") as src, dest.open("xb") as out:
        shutil.copyfileobj(src, out)
    require(digest(dest) == before == digest(source), "source changed during copy: "+str(source))
    return before

def timing_summary(path):
    """Read the actual native summary table, never infer from router estimates."""
    lines = path.read_text(errors="replace").splitlines()
    for i, line in enumerate(lines):
        if "WNS(ns)" in line and "TNS(ns)" in line and "WHS(ns)" in line and "THS(ns)" in line:
            for row in lines[i+1:i+8]:
                fields = row.strip().split()
                if len(fields) >= 8 and all(re.fullmatch(r"-?\d+(?:\.\d+)?", s) for s in fields[:8]):
                    return dict(wns_ns=float(fields[0]), tns_ns=float(fields[1]),
                                setup_failing_endpoints=int(fields[2]), setup_total_endpoints=int(fields[3]),
                                whs_ns=float(fields[4]), ths_ns=float(fields[5]),
                                hold_failing_endpoints=int(fields[6]), hold_total_endpoints=int(fields[7]))
    # The raw report is authoritative and should still be returned if format varies.
    return None

def recover(original, output):
    verified = verify_original(original)
    impl = original/IMPL
    checkpoint = regular_under(original, IMPL+"/"+TOP+"_routed.dcp")
    require(checkpoint.stat().st_size > 0, "empty routed checkpoint")
    checkpoint_hash = digest(checkpoint)
    # Verify paths before writing output, retain original report names and bytes.
    required = [TOP+"_"+suffix+".rpt" for suffix in REPORT_SUFFIXES]
    sources = {name: regular_under(original, IMPL+"/"+name) for name in required}
    for suffix in OPTIONAL_SUFFIXES:
        name = TOP+"_"+suffix+".rpt"
        if (impl/name).exists():
            sources[name] = regular_under(original, IMPL+"/"+name)
    if (impl/"runme.log").exists():
        sources["runme.log"] = regular_under(original, IMPL+"/runme.log")
    for name in required:
        require(sources[name].stat().st_size > 0, "empty native report: "+name)
    output.mkdir(mode=0o700, exist_ok=False)
    reports = output/"native_reports"
    reports.mkdir()
    for name, source in sorted(sources.items()):
        copy_new(source, reports/name)
    for name in ("99_evidence_sha256.txt", "02_vivado_exit_status.txt", "06_context.txt", "04_stdout.txt"):
        copy_new(original/name, output/("original_"+name))
    require(digest(checkpoint) == checkpoint_hash, "routed checkpoint changed during recovery")
    require(verify_original(original) == verified, "original receipt changed during recovery")
    summary = timing_summary(reports/(TOP+"_timing_summary_routed.rpt"))
    meta = {
        "schema":"m08-m085-original-v2-native-report-recovery-v1",
        "status":"ORIGINAL_ROUTED_PROJECT_REPORTS_RECOVERED_NOT_PHYSICAL_SIGNOFF",
        "source_revision":ORIGINAL_REV, "original_archive_sha256":ORIGINAL_ARCHIVE,
        "original_ledger_sha256":ORIGINAL_LEDGER, "original_files_verified":len(verified),
        "original_vivado_exit_status":1, "original_router_completed":True,
        "original_timing_warning":True, "native_reports_newly_observed_not_in_original_ledger":True,
        "checkpoint_sha256":checkpoint_hash, "checkpoint_bytes":checkpoint.stat().st_size,
        "checkpoint_included":False, "native_summary":summary,
        "native_vivado_replayed":False, "physical_programming_authorized":False,
        "physical_dma_allowed":False
    }
    (output/"recovery.json").write_text(json.dumps(meta, indent=2, sort_keys=True)+"\n")
    (output/"99_recovery_sha256.txt").write_text("".join(
        f"{digest(p)}  {p.relative_to(output).as_posix()}\n" for p in sorted(output.rglob("*")) if p.is_file()))
    return meta

def main():
    base = Path.home()/"Thesis_Evidence/M08"
    require(base.is_dir() and not base.is_symlink(), "missing evidence parent")
    parent = Path(tempfile.mkdtemp(prefix="m08_m085_integrated_v2_recovered_", dir=base))
    print("M085_ORIGINAL_V2_RECOVERY_DIR="+str(parent), flush=True)
    evidence = parent/"receipt"
    meta = recover(base/ORIGINAL_NAME, evidence)
    archive = parent/"original_v2_recovered_native_reports.tar.gz"
    with tarfile.open(archive, "x:gz") as tar:
        tar.add(evidence, arcname=".")
    print(json.dumps(meta, indent=2, sort_keys=True))
    print("M085_ORIGINAL_V2_RECOVERY_ARCHIVE="+str(archive))
    print("archive_sha256="+digest(archive))
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError) as exc:
        print("ORIGINAL_V2_RECOVERY_REJECTED: "+str(exc), file=sys.stderr)
        sys.exit(2)
