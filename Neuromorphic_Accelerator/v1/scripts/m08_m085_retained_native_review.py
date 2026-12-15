#!/usr/bin/env python3
"""Read-only native receipt consistency reviewer. Never authorizes programming."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import math
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
SOURCES=(
    "m08_host_staged_page_bank.sv",
    "m08_paged_m06_lif_engine.v",
    "m08_m085_ddr_page_admission.v",
    "m08_m085_axi128_retained_page_engine.v",
    "m08_m085_axi_retained_observer.v",
    "m08_m085_retained_axi_page_candidate.v",
    "m08_m085_retained_axi_bank_bridge.v",
    "m08_m085_retained_axi_neural_shell.v",
    "m08_m085_kernel_dma_lease_fence.v",
    "m08_m085_trusted_control_abi.v",
    "m08_m085_work_command_sequencer.v",
    "m08_m085_retained_axil_control.v",
    "m08_m085_retained_managed_neural_candidate.v",
)
COMMON=("00_vivado.log","01_vivado.jou","02_vivado_exit_status.txt",
        "03_builder_source.tcl","04_stdout.txt","05_stderr.txt",
        "06_context.txt","07_runner_source.sh")
OOC_REPORTS=("10_ooc_clock.xdc","20_ooc_utilization.rpt","21_ooc_timing.rpt",
             "22_ooc_clocks.rpt","23_enabled_ooc_synth.dcp",
             "24_ooc_hierarchy.txt","30_native_result.txt")
IMAGE_REPORTS=("10_fan_a12.xdc","11_realized_bd.tcl","12_generated_wrapper.v",
               "20_quarantined_bd_observation.txt","30_route_drc.rpt",
               "31_route_timing.rpt","32_route_utilization.rpt",
               "33_route_clocks.rpt","34_route_status.rpt",
               "35_route_methodology.rpt","36_quarantine_routed.dcp",
               "40_native_result.txt")
BIT="bitstream_candidate/m08_m085_retained_quarantine_UNRELEASED.bit"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    h=sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def regular_under(run, rel):
    p=run
    for part in Path(rel).parts:
        p=p/part
        require(not p.is_symlink(), "symlink in evidence: "+rel)
    require(p.is_file(), "missing evidence: "+rel)
    return p


def kv(path):
    lines=path.read_text().splitlines()
    pairs=[line.split("=",1) for line in lines if "=" in line]
    result=dict(pairs)
    require(len(result)==len(pairs),"duplicate metadata key")
    return result


def inspect(run):
    run=run.absolute()
    match=re.fullmatch(r"m08_m085_retained_(ooc|image)_[A-Za-z0-9_]+",run.name)
    require(match and run.parent==Path.home()/"Thesis_Evidence/M08"
            and run.is_dir() and not run.is_symlink(),
            "must use original named M08 native directory")
    stage=match.group(1)
    ledger=regular_under(run,"99_evidence_sha256.txt")
    source_map={"source_snapshot/"+s:"rtl/m08/"+s for s in SOURCES}
    if stage=="image":
        source_map["source_snapshot/m08_m085_retained_quarantine_top.v"]="rtl/m08/m08_m085_retained_quarantine_top.v"
        source_map["source_snapshot/m08_d3c_fabric_por.v"]="rtl/m08_d3c_fabric_por.v"
    source_map["03_builder_source.tcl"]="scripts/m08_m085_retained_"+(
        "ooc_synth.tcl" if stage=="ooc" else "quarantine_bd.tcl")
    source_map["07_runner_source.sh"]="scripts/run_m08_m085_retained_native_pc.sh"
    required=set(COMMON)|set(source_map)|{
        "reports/"+s for s in (OOC_REPORTS if stage=="ooc" else IMAGE_REPORTS)}
    if stage=="image":
        required.add(BIT)
    verified={}
    for row in ledger.read_text(encoding="ascii").splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  (?:\./)?([A-Za-z0-9_./-]+)",row)
        require(m is not None,"invalid SHA ledger row")
        sha,rel=m.groups()
        require(rel in required and rel not in verified,"foreign/duplicate ledger entry: "+rel)
        p=regular_under(run,rel)
        require(digest(p)==sha,"SHA mismatch: "+rel)
        if rel not in ("05_stderr.txt",):
            require(p.stat().st_size>0,"empty required evidence: "+rel)
        verified[rel]=sha
    require(set(verified)==required,"incomplete evidence ledger")
    actual={str(p.relative_to(run)) for p in run.rglob("*")
            if p.is_file() and p.relative_to(run).parts[0]!="project"}
    require(actual==required|{"99_evidence_sha256.txt"},"unledgered file outside project")
    for dst,src in source_map.items():
        require(verified[dst]==digest(ROOT/src),"source drift: "+src)
    require(kv(run/"02_vivado_exit_status.txt").get("vivado_exit_status")=="0",
            "native Vivado did not exit successfully")
    context=kv(run/"06_context.txt")
    require(context.get("scope")==stage and
            context.get("physical_programming_authorized")=="NO" and
            re.fullmatch(r"[0-9a-f]{40}",context.get("source_revision","")),
            "bad source context")
    meta=kv(run/"reports"/("30_native_result.txt" if stage=="ooc" else "40_native_result.txt"))
    require(meta.get("target_part")=="xck26-sfvc784-2LV-c" and
            meta.get("vivado_version","").startswith("2025.2") and
            meta.get("physical_programming_authorized")=="NO" and
            meta.get("physical_ddr_authorized")=="NO","invalid native metadata")
    result={"stage":stage,"files_sha256_verified":len(verified),
            "source_revision":context["source_revision"],
            "source_snapshot_matches_current":True,
            "physical_programming_authorized":False,"physical_dma_allowed":False,
            "native_replay_performed_by_reviewer":False}
    stdout=(run/"04_stdout.txt").read_text()
    if stage=="ooc":
        require(meta.get("status")=="ENABLED_OOC_SYNTH_ONLY_NOT_IMPLEMENTED" and
                meta.get("enable_retained_source")=="1_OOC_ONLY" and
                "M085_RETAINED_ENABLED_OOC_SYNTH_COMPLETE_NO_BITSTREAM" in stdout.splitlines(),
                "invalid OOC result")
        require(not any(p.suffix.lower() in (".bit",".bin",".xsa") for p in run.rglob("*")),
                "OOC must never contain bit/bin/xsa")
        result.update(status="OWNER_RECEIPT_CONSISTENT_ENABLED_OOC_NOT_ROUTED",
                      resource_scope="enabled_synthesis_only")
    else:
        require(meta.get("status")=="OFFLINE_BITSTREAM_CREATED_NEVER_DMA_READY" and
                meta.get("enable_retained_source")=="FIXED_ZERO" and
                meta.get("four_trust_and_drain_inputs")=="HARDWIRED_ZERO" and
                meta.get("drc_errors")=="0" and
                "M085_RETAINED_QUARANTINE_NATIVE_BITSTREAM_UNRELEASED_NO_BOARD" in stdout.splitlines(),
                "invalid image result")
        bd=kv(run/"reports/20_quarantined_bd_observation.txt")
        require(all(bd.get(p)=="HARDWIRED_ZERO" for p in (
            "csr_trusted","driver_bound_verified","control_route_verified","interconnect_drain_ack")),
            "trust/drain quarantine missing")
        for key in ("worst_setup_slack_ns","worst_hold_slack_ns"):
            val=float(meta[key])
            require(math.isfinite(val) and val>=0,"invalid "+key)
            result[key]=val
        size=(run/BIT).stat().st_size
        require(size>=100000 and str(size)==meta.get("bitstream_size_bytes"),"bit size mismatch")
        result.update(status="OWNER_RECEIPT_CONSISTENT_QUARANTINE_BIT_NOT_RELEASED",
                      bitstream_sha256=verified[BIT],bitstream_size_bytes=size,
                      resource_scope="grant_disabled_may_be_pruned",
                      image_specific_drc_timing_review="REQUIRED")
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir",type=Path,required=True)
    args=ap.parse_args()
    try:
        print(json.dumps(inspect(args.run_dir),indent=2,sort_keys=True))
    except (ValueError,OSError,KeyError,UnicodeError) as exc:
        print("NATIVE_RECEIPT_REJECTED: "+str(exc),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
