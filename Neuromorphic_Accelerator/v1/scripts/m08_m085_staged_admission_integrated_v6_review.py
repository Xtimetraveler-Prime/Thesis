#!/usr/bin/env python3
"""Independent receipt integrity/retention review. Never a physical release."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
from m08_m085_retained_native_review import digest, regular_under, require, kv, COMMON

ROOT=Path(__file__).resolve().parents[1]
SOURCE_NAMES=(
    "m08_host_staged_page_bank.sv","m08_paged_m06_lif_engine.v",
    "m08_m085_staged_page_admission.v","m08_m085_axi128_local_capture_engine.v",
    "m08_m085_axi_retained_observer.v","m08_m085_staged_admission_page_candidate.v",
    "m08_m085_staged_admission_bank_bridge.v","m08_m085_staged_admission_neural_shell.v",
    "m08_m085_kernel_dma_lease_fence.v","m08_m085_trusted_control_abi.v",
    "m08_m085_work_command_sequencer.v","m08_m085_retained_axil_control.v",
    "m08_m085_staged_admission_managed_candidate.v","m08_m085_staged_admission_pspl_route_top.v",
)
SOURCE_MAP={"source_snapshot/"+n:"rtl/m08/"+n for n in SOURCE_NAMES}
SOURCE_MAP.update({"source_snapshot/m08_d3c_fabric_por.v":"rtl/m08_d3c_fabric_por.v",
                   "03_builder_source.tcl":"scripts/m08_m085_staged_admission_integrated_v6_bd.tcl",
                   "07_runner_source.sh":"scripts/run_m08_m085_staged_admission_integrated_v6_pc.sh"})
REPORTS=("10_fan_a12.xdc","11_realized_bd.tcl","12_generated_wrapper.v",
         "20_fixed_integrated_bd_observation.txt","25_synth_retention.txt",
         "26_synth_utilization.rpt","27_impl_status.txt","28_impl_runme.log","29_route_retention.txt","30_route_drc.rpt",
         "31_route_timing.rpt","32_route_utilization.rpt","33_route_clocks.rpt",
         "34_route_status.rpt","35_route_methodology.rpt",
         "36_fixed_integrated_ROUTE_ONLY.dcp","37_clock_interaction.rpt","38_cdc.rpt",
         "39_register_max.rpt","39_register_min.rpt","39_global_max.rpt","39_global_min.rpt","40_native_result.txt")
EXPECTED=set(COMMON)|set(SOURCE_MAP)|{"reports/"+n for n in REPORTS}
HIER={"m08_paged_m06_lif_engine","m08_host_staged_page_bank",
      "m08_m085_axi128_local_capture_engine","m08_m085_axi_retained_observer",
      "m08_m085_staged_admission_bank_bridge","m08_m085_staged_page_admission"}

def retention(text):
    counts={}
    for line in text.splitlines():
        m=re.fullmatch(r"([a-zA-Z0-9_]+) registers=(\d+)",line)
        require(m is not None,"invalid hierarchy record")
        name,count=m.groups()
        require(name in HIER and name not in counts and int(count)>0,
                "missing/pruned/duplicate hierarchy")
        counts[name]=int(count)
    require(set(counts)==HIER,"incomplete hierarchy retention")
    return counts

def inspect(run):
    require(run.is_dir() and not run.is_symlink(),"invalid receipt directory")
    ledger=regular_under(run,"99_evidence_sha256.txt")
    records={}
    for line in ledger.read_text().splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  (?:\./)?([A-Za-z0-9_./-]+)",line)
        require(m is not None,"malformed ledger row")
        h,n=m.groups()
        require(n in EXPECTED and n not in records,"foreign/duplicate ledger file: "+n)
        require(digest(regular_under(run,n))==h,"SHA mismatch: "+n)
        records[n]=h
    actual=set()
    for path in run.rglob("*"):
        rel=path.relative_to(run)
        require(path.suffix.lower() not in (".bit",".bin",".xsa") or rel.parts[0]=="project",
                "deployable artifact in route-only receipt")
        # Native vendor project intermediates are intentionally not ledgered.
        if rel.parts[0]=="project":
            require(path.suffix.lower() not in (".bit",".xsa"),"unexpected programming artifact")
            continue
        require(not path.is_symlink(),"symlink in receipt")
        if path.is_file(): actual.add(str(rel))
    require(actual==set(records)|{"99_evidence_sha256.txt"},"unledgered/missing file")
    require(set(COMMON)<=set(records),"missing native context")
    for n,source in SOURCE_MAP.items():
        if n in records:
            require(records[n]==digest(ROOT/source),"source snapshot drift: "+n)
    ctx=kv(run/"06_context.txt")
    require(ctx.get("scope")=="ENABLED_STAGED_ADMISSION_INTEGRATED_V6_ROUTE_ONLY_SYMBOLIC_AUTHORITY" and
            ctx.get("physical_programming_authorized")=="NO" and
            re.fullmatch(r"[0-9a-f]{40}",ctx.get("source_revision","")),"invalid native context")
    code=int(kv(run/"02_vivado_exit_status.txt")["vivado_exit_status"])
    result={"source_revision":ctx["source_revision"],"files_sha256_verified":len(records),
            "vivado_exit_status":code,"physical_programming_authorized":False,
            "physical_dma_allowed":False,"native_replay_performed_by_reviewer":False}
    if code!=0:
        return dict(result,status="NATIVE_ROUTE_DIAGNOSTIC_FAILED_PRESERVED")
    require(set(records)==EXPECTED,"incomplete successful route evidence")
    require("M085_STAGED_ADMISSION_INTEGRATED_V6_ROUTE_DIAGNOSTIC_NO_BITSTREAM_NO_BOARD" in
            (run/"04_stdout.txt").read_text().splitlines(),"missing completion marker")
    bd=kv(run/"reports/20_fixed_integrated_bd_observation.txt")
    require(bd.get("schema")=="m08-m085-staged-admission-integrated-bd-v6" and
            bd.get("configuration_source")=="FIXED_VERILOG_CHILD_LITERAL_NOT_BD_GENERIC" and
            bd.get("configured_pool_bus_base")=="0x7fef0000" and
            bd.get("status")=="OFFLINE_ENABLED_SYMBOLIC_BD_NOT_DEPLOYABLE" and
            bd.get("ps_master")=="ps/M_AXI_HPM0_FPD" and bd.get("ps_slave")=="ps/S_AXI_HP0_FPD" and
            bd.get("ps_hpm0_width")==bd.get("ps_hp0_width")=="128" and
            bd.get("pl_control_width")=="32" and bd.get("pl_data_width")=="128" and
            bd.get("mmio_map")=="0xA4000000/0x1000_SOURCE_ONLY" and
            bd.get("hp0_route_map")=="0x00000000/0x80000000_NOT_DMA_OWNERSHIP" and
            bd.get("pl0_nominal_hz")=="100000000","unexpected integrated BD")
    require(all(bd.get(n)=="SYMBOLIC_EXTERNAL_NOT_AUTHORITY" for n in
                ("csr_trusted","driver_bound_verified","control_route_verified","interconnect_drain_ack")),
            "symbolic authority missing")
    require(bd.get("operational_reset")=="SYMBOLIC_EXTERNAL" and
            bd.get("retention_reset")=="POR_NOT_PHYSICAL_DRAIN_PROOF","reset scope changed")
    meta=kv(run/"reports/40_native_result.txt")
    require(meta.get("schema")=="m08-m085-staged-admission-integrated-route-only-v6" and
            meta.get("status")=="OFFLINE_ENABLED_ROUTE_DIAGNOSTIC_NOT_PHYSICAL_SIGNOFF" and
            meta.get("target_part")=="xck26-sfvc784-2LV-c" and
            meta.get("vivado_version","").startswith("2025.2") and
            meta.get("enable_retained_source")=="1" and
            meta.get("snapshot_architecture")=="REGISTERED_WORD_WRITE_PIPELINE" and
            meta.get("transport_payload_architecture")=="LOCAL_IDLE_WRITE_CAPTURE_SINGLE_QUALIFIED_READ_BUFFER" and
            meta.get("admission_architecture")=="LOCAL_METADATA_CAPTURE_STATIC_VALIDATE_LIVE_LAUNCH" and
            meta.get("pool_bus_base")=="0x7fef0000_CPU_ONLY_OBSERVED" and
            meta.get("authority")=="SYMBOLIC_EXTERNAL_NOT_AUTHORITY" and
            meta.get("physical_programming_authorized")==meta.get("physical_ddr_authorized")=="NO" and
            meta.get("bitstream")=="NOT_CREATED","invalid route-only metadata")
    synth=retention((run/"reports/25_synth_retention.txt").read_text())
    route=retention((run/"reports/29_route_retention.txt").read_text())
    impl=kv(run/"reports/27_impl_status.txt")
    require(impl.get("routed_checkpoint_exists")=="1" and "run_status" in impl and
            "run_progress" in impl and "wait_return_code" in impl and
            "route_design completed successfully" in (run/"reports/28_impl_runme.log").read_text(),
            "missing fresh route completion evidence")
    require((run/"reports/36_fixed_integrated_ROUTE_ONLY.dcp").stat().st_size>0,"empty checkpoint")
    for k in ("register_setup_slack_ns","register_hold_slack_ns","global_setup_slack_ns","global_hold_slack_ns"):
        val=float(meta[k])
        require(math.isfinite(val),"invalid register slack")
        result[k]=val
    reg_ok=all(result[k]>=0 for k in ("register_setup_slack_ns","register_hold_slack_ns"))
    global_ok=all(result[k]>=0 for k in ("global_setup_slack_ns","global_hold_slack_ns"))
    require(meta.get("register_timing_nonnegative")==str(int(reg_ok)) and
            meta.get("global_timing_nonnegative")==str(int(global_ok)),"slack summary mismatch")
    return dict(result,status="ROUTE_DIAGNOSTIC_RECEIPT_CONSISTENT_NOT_PHYSICAL_SIGNOFF",
                implementation_run_status=impl["run_status"],global_slacks_nonnegative=global_ok,
                synth_hierarchy_registers=synth,route_hierarchy_registers=route,
                register_slacks_nonnegative=all(result[k]>=0 for k in
                    ("register_setup_slack_ns","register_hold_slack_ns")),
                drc_methodology_cdc_and_full_timing_review_required=True,
                ps_live_route_verified=False,bitstream_created=False)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("run_dir",type=Path)
    p=a.parse_args()
    try:
        result=inspect(p.run_dir)
        print(json.dumps(result,indent=2,sort_keys=True))
        sys.exit(0 if result["vivado_exit_status"]==0 else 3)
    except (ValueError,OSError,KeyError) as e:
        print("FIXED_INTEGRATED_RECEIPT_REJECTED: "+str(e),file=sys.stderr)
        sys.exit(2)
