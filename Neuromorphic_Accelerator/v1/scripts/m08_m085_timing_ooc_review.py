#!/usr/bin/env python3
"""Read-only review of timing candidate evidence, never physical release."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
import m08_m085_retained_native_review as native

ROOT=Path(__file__).resolve().parents[1]
SOURCES=tuple(s.replace("m08_m085_retained_managed_neural_candidate","m08_m085_timing_managed_neural_candidate")
    .replace("m08_m085_retained_axi_neural_shell","m08_m085_timing_axi_neural_shell")
    .replace("m08_m085_retained_axi_bank_bridge","m08_m085_timing_axi_bank_bridge")
    .replace("m08_m085_retained_axi_page_candidate","m08_m085_timing_axi_page_candidate")
    for s in native.SOURCES)
REPORTS=("10_ooc_clock.xdc","05_synth_utilization.rpt","06_synth_timing.rpt",
         "07_synth_clocks.rpt","08_enabled_ooc_synth.dcp","09_synth_hierarchy.txt",
         "10_linked_hierarchy.txt","11_enabled_ooc_placed.dcp",
         "20_ooc_route_utilization.rpt","21_ooc_route_timing.rpt",
         "22_ooc_route_clocks.rpt","23_ooc_route_status.rpt","24_ooc_route_drc.rpt",
         "25_ooc_route_methodology.rpt","26_routed_hierarchy.txt","27_enabled_ooc_routed.dcp",
         "28_internal_max_paths.rpt","28_internal_min_paths.rpt","30_native_result.txt")
require=native.require

def inspect(run):
    run=run.absolute()
    require(run.parent==Path.home()/"Thesis_Evidence/M08" and run.is_dir()
            and not run.is_symlink() and re.fullmatch(r"m08_m085_timing_ooc_[A-Za-z0-9_]+",run.name),
            "not a named original timing run")
    source_map={"source_snapshot/"+s:"rtl/m08/"+s for s in SOURCES}
    source_map.update({"03_builder_source.tcl":"scripts/m08_m085_timing_ooc_build.tcl",
                       "07_runner_source.sh":"scripts/run_m08_m085_timing_ooc_pc.sh",
                       "08_reviewer_source.py":"scripts/m08_m085_timing_ooc_review.py"})
    required=set(native.COMMON)|set(source_map)|{"reports/"+s for s in REPORTS}
    checked={}
    for row in native.regular_under(run,"99_evidence_sha256.txt").read_text().splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  (?:\./)?([A-Za-z0-9_./-]+)",row)
        require(m is not None,"malformed ledger")
        sha,rel=m.groups()
        require(rel in required and rel not in checked,"foreign/duplicate entry: "+rel)
        p=native.regular_under(run,rel)
        require(native.digest(p)==sha,"SHA mismatch: "+rel)
        require(p.stat().st_size>0 or rel=="05_stderr.txt","empty file: "+rel)
        checked[rel]=sha
    require(set(checked)==required,"missing evidence")
    require({str(p.relative_to(run)) for p in run.rglob("*") if p.is_file()}==
            required|{"99_evidence_sha256.txt"},"unledgered output")
    for dest,src in source_map.items():
        require(checked[dest]==native.digest(ROOT/src),"source drift: "+src)
    require(native.kv(run/"02_vivado_exit_status.txt").get("vivado_exit_status")=="0","native failed")
    ctx=native.kv(run/"06_context.txt")
    require(ctx.get("physical_programming_authorized")=="NO" and
            re.fullmatch(r"[0-9a-f]{40}",ctx.get("source_revision","")),"bad context")
    meta=native.kv(run/"reports/30_native_result.txt")
    require(meta.get("status")=="TIMING_CANDIDATE_OOC_ROUTE_REPORTED_NOT_SYSTEM_TIMING"
            and meta.get("candidate")=="TIMING_REFINED_V1_2"
            and meta.get("target_part")=="xck26-sfvc784-2LV-c"
            and meta.get("vivado_version","").startswith("2025.2")
            and meta.get("nominal_clock_period_ns")=="10.000"
            and meta.get("physical_programming_authorized")==meta.get("physical_ddr_authorized")=="NO"
            and meta.get("boundary_timing")=="UNCONSTRAINED_NOT_PS_SYSTEM"
            and "M085_TIMING_OOC_ROUTE_REPORTS_COMPLETE_NO_BITSTREAM_NO_BOARD" in
            (run/"04_stdout.txt").read_text().splitlines(),"bad native result")
    setup,hold=float(meta["internal_setup_slack_ns"]),float(meta["internal_hold_slack_ns"])
    require(math.isfinite(setup) and math.isfinite(hold) and int(meta["internal_register_count"])>0,
            "invalid timing")
    drc=(run/"reports/24_ooc_route_drc.rpt").read_text()
    method=(run/"reports/25_ooc_route_methodology.rpt").read_text()
    loop_drc="LUTLP-1" in drc
    loop_method="TIMING-23" in method
    require(meta.get("combinational_loop_drc")==str(int(loop_drc)) and
            meta.get("combinational_loop_methodology")==str(int(loop_method)),"loop metadata mismatch")
    for name in ("10_linked_hierarchy.txt","26_routed_hierarchy.txt"):
        refs=(run/"reports"/name).read_text()
        for mod in ("m08_paged_m06_lif_engine","m08_host_staged_page_bank",
                    "m08_m085_axi128_retained_page_engine","m08_m085_axi_retained_observer"):
            require(mod in refs,"missing enabled hierarchy: "+mod)
    return {"status":"OWNER_RECEIPT_CONSISTENT_TIMING_OOC_NOT_SYSTEM_RELEASE",
            "source_revision":ctx["source_revision"],"files_sha256_verified":len(checked),
            "internal_setup_slack_ns":setup,"internal_hold_slack_ns":hold,
            "combinational_loop_drc":loop_drc,"combinational_loop_methodology":loop_method,
            "internal_timing_candidate_nonnegative_no_loop":setup>=0 and hold>=0 and not loop_drc and not loop_method,
            "full_report_review_required":True,"physical_programming_authorized":False,
            "physical_dma_allowed":False}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir",type=Path,required=True)
    try:
        print(json.dumps(inspect(ap.parse_args().run_dir),indent=2,sort_keys=True))
    except (ValueError,KeyError,OSError,UnicodeError) as exc:
        print("TIMING_RECEIPT_REJECTED: "+str(exc),file=sys.stderr)
        return 2
    return 0

if __name__=="__main__":
    sys.exit(main())
