#!/usr/bin/env python3
"""Owner-receipt-bound OOC route preparation/review; no writes to originals."""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import sys

import m08_m085_retained_native_review as native

REV="d0dee8923f8857c949ec668627da7e96e45e0042"
OOC="m08_m085_retained_ooc_20261129T195844Z_tp0njv2T"
IMG="m08_m085_retained_image_20261129T200513Z_1TXtW5RC"
BIT_SHA="40aec40ff257ecd65457e1dee926a307366256c0494f347532f515a406fbdc43"
INPUT="input/enabled_ooc_synth.dcp"
ORIGINAL="reports/23_enabled_ooc_synth.dcp"
COPY_REPORTS={
    "ooc":("20_ooc_utilization.rpt","21_ooc_timing.rpt","24_ooc_hierarchy.txt"),
    "image":("30_route_drc.rpt","31_route_timing.rpt","32_route_utilization.rpt",
             "33_route_clocks.rpt","34_route_status.rpt","35_route_methodology.rpt",
             "11_realized_bd.tcl"),
}
ROUTE_REPORTS=("10_linked_hierarchy.txt","11_enabled_ooc_placed.dcp",
               "20_ooc_route_utilization.rpt","21_ooc_route_timing.rpt",
               "22_ooc_route_clocks.rpt","23_ooc_route_status.rpt","24_ooc_route_drc.rpt",
               "25_ooc_route_methodology.rpt","26_routed_hierarchy.txt","27_enabled_ooc_routed.dcp",
               "28_internal_max_paths.rpt","28_internal_min_paths.rpt","30_native_result.txt")
COMMON=("00_vivado.log","01_vivado.jou","02_vivado_exit_status.txt","03_builder_source.tcl",
        "04_stdout.txt","05_stderr.txt","06_context.json","07_runner_source.sh",
        "08_reviewer_source.py")
ROOT=Path(__file__).resolve().parents[1]
require=native.require


def parent():
    return Path.home()/"Thesis_Evidence/M08"


def validate_dir(run):
    require(run.parent==parent() and re.fullmatch(r"m08_m085_retained_route_[A-Za-z0-9_]+",run.name)
            and run.is_dir() and not run.is_symlink(),"new named route evidence directory required")


def originals():
    a,b=parent()/OOC,parent()/IMG
    oa,ib=native.inspect(a),native.inspect(b)
    require(oa["source_revision"]==ib["source_revision"]==REV and
            oa["files_sha256_verified"]==28 and ib["files_sha256_verified"]==36 and
            ib["bitstream_sha256"]==BIT_SHA and ib["bitstream_size_bytes"]==7797851 and
            ib["worst_setup_slack_ns"]==1.261 and ib["worst_hold_slack_ns"]==0.018,
            "owner-reported original receipt identity mismatch")
    return a,b,oa,ib


def prepare(run):
    validate_dir(run)
    require(not any(run.iterdir()),"route evidence directory must start empty")
    a,b,oa,ib=originals()
    digest=native.digest(a/ORIGINAL)
    (run/"input").mkdir()
    shutil.copyfile(a/ORIGINAL,run/INPUT)
    require(native.digest(run/INPUT)==digest,"copied DCP hash mismatch")
    for stage,src in (("ooc",a),("image",b)):
        dst=run/"prior_reports"/stage
        dst.mkdir(parents=True)
        for name in COPY_REPORTS[stage]:
            shutil.copyfile(src/"reports"/name,dst/name)
        shutil.copyfile(src/"99_evidence_sha256.txt",dst/"original_ledger.txt")
    context={"input_revision":REV,"input_dcp_sha256":digest,
             "original_ooc":str(a),"original_image":str(b),
             "original_ooc_receipt":oa,"original_image_receipt":ib,
             "physical_programming_authorized":False}
    (run/"06_context.json").write_text(json.dumps(context,indent=2,sort_keys=True)+"\n")
    # Tcl startup only permits input, and logs/stdout/stderr; move the other
    # evidence into input so Vivado cannot mistake a previous project for fresh.
    (run/"prior_reports").rename(run/"input/prior_reports")
    (run/"06_context.json").rename(run/"input/context.json")
    return digest


def inspect(run):
    validate_dir(run)
    required=set(COMMON)-{"06_context.json"}
    required|={INPUT,"input/context.json"}|{"reports/"+s for s in ROUTE_REPORTS}
    for stage,names in COPY_REPORTS.items():
        required|={"input/prior_reports/"+stage+"/"+s for s in (*names,"original_ledger.txt")}
    ledger=native.regular_under(run,"99_evidence_sha256.txt")
    checked={}
    for row in ledger.read_text().splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  (?:\./)?([A-Za-z0-9_./-]+)",row)
        require(m is not None,"malformed ledger")
        sha,rel=m.groups()
        require(rel in required and rel not in checked,"unexpected or duplicate file: "+rel)
        p=native.regular_under(run,rel)
        require(native.digest(p)==sha,"SHA mismatch: "+rel)
        require(p.stat().st_size>0 or rel=="05_stderr.txt","empty file: "+rel)
        checked[rel]=sha
    require(set(checked)==required,"incomplete ledger")
    require({str(p.relative_to(run)) for p in run.rglob("*") if p.is_file()}==
            required|{"99_evidence_sha256.txt"},"unledgered output")
    for rel,src in (("03_builder_source.tcl","m08_m085_retained_ooc_route.tcl"),
                    ("07_runner_source.sh","run_m08_m085_retained_ooc_route_pc.sh"),
                    ("08_reviewer_source.py","m08_m085_retained_ooc_route_review.py")):
        require(checked[rel]==native.digest(ROOT/"scripts"/src),"builder/reviewer drift")
    ctx=json.loads((run/"input/context.json").read_text())
    require(ctx["input_revision"]==REV and ctx["input_dcp_sha256"]==checked[INPUT] and
            ctx["physical_programming_authorized"] is False,"invalid input provenance")
    # Independently compare copied DCP/reports with the exact original ledgers.
    for stage,names in COPY_REPORTS.items():
        prefix="input/prior_reports/"+stage+"/"
        rows={}
        for row in (run/(prefix+"original_ledger.txt")).read_text().splitlines():
            m=re.fullmatch(r"([0-9a-f]{64})  (?:\./)?([A-Za-z0-9_./-]+)",row)
            require(m is not None,"bad original ledger")
            sha,rel=m.groups()
            require(rel not in rows,"duplicate original ledger entry")
            rows[rel]=sha
        for name in names:
            require(rows.get("reports/"+name)==checked[prefix+name],"copied prior report drift")
        if stage=="ooc":
            require(rows.get(ORIGINAL)==checked[INPUT],"original DCP mismatch")
        else:
            require(rows.get(native.BIT)==BIT_SHA,"original image mismatch")
    require(native.kv(run/"02_vivado_exit_status.txt").get("vivado_exit_status")=="0",
            "Vivado route failed")
    m=native.kv(run/"reports/30_native_result.txt")
    require(m.get("status")=="ENABLED_OOC_ROUTE_REPORTED_NOT_SYSTEM_TIMING" and
            m.get("target_part")=="xck26-sfvc784-2LV-c" and
            m.get("vivado_version","").startswith("2025.2") and
            m.get("input_dcp_sha256")==checked[INPUT] and
            m.get("nominal_clock_period_ns")=="10.000" and
            m.get("physical_programming_authorized")==m.get("physical_ddr_authorized")=="NO" and
            m.get("boundary_timing")=="UNCONSTRAINED_NOT_PS_SYSTEM" and
            "M085_ENABLED_OOC_ROUTE_REPORTS_COMPLETE_NO_BITSTREAM_NO_BOARD" in
            (run/"04_stdout.txt").read_text().splitlines(),"invalid route metadata")
    setup,hold=float(m["internal_setup_slack_ns"]),float(m["internal_hold_slack_ns"])
    require(math.isfinite(setup) and math.isfinite(hold) and int(m["internal_register_count"])>0,
            "invalid internal timing metrics")
    for name in ("10_linked_hierarchy.txt","26_routed_hierarchy.txt"):
        refs=(run/"reports"/name).read_text()
        for mod in ("m08_paged_m06_lif_engine","m08_host_staged_page_bank",
                    "m08_m085_axi128_retained_page_engine","m08_m085_axi_retained_observer"):
            require(mod in refs,"enabled hierarchy missing: "+mod)
    return {"status":"OWNER_RECEIPT_CONSISTENT_ENABLED_OOC_ROUTE_NOT_SYSTEM_RELEASE",
            "files_sha256_verified":len(checked),"input_dcp_sha256":checked[INPUT],
            "internal_setup_slack_ns":setup,"internal_hold_slack_ns":hold,
            "internal_timing_nonnegative":setup>=0 and hold>=0,
            "physical_programming_authorized":False,"physical_dma_allowed":False,
            "boundary_timing_proven":False,"route_drc_methodology_review":"REQUIRED"}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    group=ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--prepare",type=Path)
    group.add_argument("--review",type=Path)
    args=ap.parse_args()
    try:
        if args.prepare:
            print(prepare(args.prepare.absolute()))
        else:
            print(json.dumps(inspect(args.review.absolute()),indent=2,sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print("OOC_ROUTE_RECEIPT_REJECTED: "+str(exc),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
