#!/usr/bin/env python3
"""Restart only v6 routing, from the surviving physical-optimization DCP.
Never update the original interrupted project or invent its missing ledger.
"""
import argparse
import json
import math
from pathlib import Path
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
import xml.etree.ElementTree as ET
from m08_m085_retained_native_review import digest, regular_under, require, kv
from m08_m085_staged_admission_integrated_v6_review import ROOT, SOURCE_MAP, retention

ORIGINAL_NAME="m08_m085_staged_admission_integrated_v6_20261130T035629Z_z0EuKuit"
ORIGINAL_REV="00011a06a118e637debe417498d4f1a163a02422"
ORIGINAL_ARCHIVE="e8867d913513a9d72b73c6e9d66259bc6cfddd19a867bd39a592658809270343"
INTERNAL_ARCHIVE="ec28976ad0b5c0b157e7418b324b3e71cf8545a21b253670e66935668a348c08"
TOP="m08_m085_staged_admission_integrated_v6_bd_wrapper"
IMPL="project/m08_m085_staged_admission_integrated_v6_bd.runs/impl_1/"
CHECKPOINT=IMPL+TOP+"_physopt.dcp"
INPUT_SIZE=8405066
INPUT_SHA="a126379f6ddc1505329d835fd58b200fd3dd6f0b01f4319504f3691703a7abf8"
FAILED_RECOVERY_ARCHIVE="f81219132be22cd547da6074c1a2a268db3c206cfc41fc6d43ff3161a372a7bc"
FAILED_RECOVERY_LEDGER="1bda3c6f5ed102d3efe3bbe6e694da7d1d9bb81dd24f0b7d194b7934b7c1d019"
PINS=dict((name,sha) for sha,name in (line.split("  ",1) for line in """1d0c65413c0be53ae879ce957c167a43cfd1c0c342c13ecd9be67c974db8597b  01_vivado.jou
6df79e608864f92ce428ead2a41545f2f00136fc4d0ad3da5043c2ba2b85e706  04_stdout.txt
a33cc83bcce252eba799490f0d7f43f3dab09ea9df00577d4c808c3cf6cedfb7  source_snapshot/m08_m085_axi128_local_capture_engine.v
95442732fe843944148290dcabcac48d4388c49da44b5cf90240c620a5ae27b2  source_snapshot/m08_m085_staged_admission_pspl_route_top.v
14ae555988e71033194a1c77ea2756fc6ed99e57acc28e44480a88f632962916  source_snapshot/m08_m085_trusted_control_abi.v
7e634eb25a13f478d8f3247e8a986aca180a4203bab86700d776333ade0844df  source_snapshot/m08_m085_work_command_sequencer.v
d6984d9f4536d98688ce66ffd72349ddfe920c2230a1fcf499391edc5aa1591b  source_snapshot/m08_host_staged_page_bank.sv
d44cdc15a99474b61b0b3d7e6ec08c1ba6443025d7de411d51197ca58ea92ab6  source_snapshot/m08_m085_staged_admission_neural_shell.v
3ce0fdfe548dd9799c49fa89517676046bff10e8933fc1153276811a11cab09f  source_snapshot/m08_m085_staged_page_admission.v
59939eaf7db35fdaadaad890a655fc42cbdbc3c23f8433aedb7587a647d12912  source_snapshot/m08_m085_retained_axil_control.v
c7790108c547eda3e7d3e376b58a54c34d6c2c5e9d24b25f1f99380d28fb3a29  source_snapshot/m08_paged_m06_lif_engine.v
56dffdb178772296c7d751d75654aff8be44885939f752a9200ad1f961373fb2  source_snapshot/m08_d3c_fabric_por.v
b83bfaca864c4891cc02f77c2cfaaaa309adac07d1c6d9f36b328dc812cd12b4  source_snapshot/m08_m085_kernel_dma_lease_fence.v
2790f0b729641561b6edcbeeccbccc835a3ddbc7c0dd5a37a899b3ea18948434  source_snapshot/m08_m085_axi_retained_observer.v
c73c2d3a512d0d92c652ba2f3b81869d5fb17245bb3c972b9b3887a4d0ac5916  source_snapshot/m08_m085_staged_admission_bank_bridge.v
c831339f03430bf0783f0cd682ccd91faf2964bae5c18980dd728451cec246ee  source_snapshot/m08_m085_staged_admission_managed_candidate.v
f7d3390eca18218ec18dedb9e6512ed8ed43b86731e91c78c5a32c2ddbdd0f6f  source_snapshot/m08_m085_staged_admission_page_candidate.v
fd2084908e114ef0daf2c1f3553700791926fd94c2a315e09840f54e8eaf1c89  00_vivado.log
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  05_stderr.txt
195727971a73bab9e65e41c15e710da7f0c1f9e615f2586b6002b3bf084d7d15  reports/11_realized_bd.tcl
57758ddd0ca670de4bdf0ba0ee39f4d208916c2070991c58c0cffc10aff3b45c  reports/12_generated_wrapper.v
9913fa672ec884fb98ff63242e4fb9a01389a3ff75d3ebc428ed45bf082c1977  reports/20_fixed_integrated_bd_observation.txt
fc3647bafec0283a3ac54ac87157d2ce301b4019ca58c7143f8af63cf63b107d  reports/25_synth_retention.txt
28183367ff25171af88875a384862ae4af1446b30cd697e426471814e0391c9c  reports/26_synth_utilization.rpt
9e8835f1896140830abc97aa46baec6df0b233a86b8d5d5669596a38fd8d7139  reports/10_fan_a12.xdc
55eec4d8cd0587134c301a28417a9738a7b5f9d9cd1749206fe7edc5353c024f  project/m08_m085_staged_admission_integrated_v6_bd.runs/impl_1/runme.log""".splitlines()))
TCL=ROOT/"scripts/m08_m085_v6_lowmem_resume_v2.tcl"
MARKER="M085_V6_LOWMEM_V2_ROUTE_REPORTS_COMPLETE_NO_BITSTREAM_NO_BOARD"
REPORTS={"24_checkpoint_identity.txt","25_input_physopt_retention.txt","29_route_retention.txt","30_route_drc.rpt",
         "31_route_timing.rpt","32_route_utilization.rpt","33_route_clocks.rpt",
         "34_route_status.rpt","35_route_methodology.rpt","36_fixed_integrated_ROUTE_ONLY.dcp",
         "37_clock_interaction.rpt","38_cdc.rpt","39_register_max.rpt","39_register_min.rpt",
         "39_global_max.rpt","39_global_min.rpt","40_native_result.txt"}

def verify_checkpoint(path):
    require(path.stat().st_size==INPUT_SIZE,"checkpoint size changed")
    require(digest(path)==INPUT_SHA,"checkpoint SHA differs from uploaded recovery DCP")
    # Do not extract arbitrary archive paths. Read only pinned DCP metadata.
    with zipfile.ZipFile(path) as archive:
        require(archive.namelist().count("dcp.xml")==1,"invalid checkpoint manifest")
        manifest=ET.fromstring(archive.read("dcp.xml"))
    require(manifest.tag=="Checkpoint","invalid checkpoint root")
    expected={"Top":TOP,"Part":"xck26-sfvc784-2LV-c","PRODUCT":"Vivado v2025.2 (64-bit)",
              "BUILD_NUMBER":"6299465"}
    for key,value in expected.items():
        require(manifest.find(key) is not None and manifest.find(key).get("Name")==value,
                "checkpoint manifest mismatch: "+key)
    return expected

def verify_original(original):
    require(original.name==ORIGINAL_NAME and original.is_dir() and not original.is_symlink(),
            "wrong original owner run")
    for name,sha in PINS.items():
        require(digest(regular_under(original,name))==sha,"original receipt changed: "+name)
        if name in SOURCE_MAP:
            require(digest(ROOT/SOURCE_MAP[name])==sha,"current RTL differs: "+name)
    log=(original/"04_stdout.txt").read_text()
    require("phys_opt_design completed successfully" in log and
            TOP+"_physopt.dcp' has been generated." in log and
            "Phase 5 Rip-up And Reroute" in log and
            "route_design completed successfully" not in log,"wrong original routing history")
    checkpoint=regular_under(original,CHECKPOINT)
    verify_checkpoint(checkpoint)
    return checkpoint

def copy_verified(src,dest,sha):
    dest.parent.mkdir(parents=True,exist_ok=True)
    with src.open("rb") as inp,dest.open("xb") as out:
        shutil.copyfileobj(inp,out)
    require(digest(dest)==sha==digest(src),"copy or source changed: "+src.name)

def receipt_files(run):
    for path in sorted(run.rglob("*")):
        relative=path.relative_to(run)
        if relative.parts[0]=="work":
            continue
        require(not path.is_symlink(),"symlink in receipt")
        require(path.suffix.lower() not in (".bit",".xsa",".bin"),"unexpected deployable file")
        if path.is_file() and relative.as_posix()!="99_evidence_sha256.txt":
            yield path

def write_ledger(run):
    with (run/"99_evidence_sha256.txt").open("x") as out:
        for path in receipt_files(run):
            out.write(f"{digest(path)}  {path.relative_to(run).as_posix()}\n")

def prepare(original,run,threads):
    require(threads in (1,2),"thread cap must be 1 or 2")
    require(run.is_dir() and not run.is_symlink() and not any(run.iterdir()),"nonfresh recovery directory")
    ckpt=verify_original(original)
    sha=digest(ckpt)
    for name,h in PINS.items():
        copy_verified(original/name,run/"original"/name,h)
    copy_verified(ckpt,run/"input_physopt.dcp",sha)
    manifest=verify_checkpoint(run/"input_physopt.dcp")
    copy_verified(TCL,run/"resume_source.tcl",digest(TCL))
    copy_verified(Path(__file__).resolve(),run/"runner_source.py",digest(Path(__file__).resolve()))
    (run/"reports").mkdir()
    (run/"work").mkdir()
    ctx={"schema":"m08-m085-v6-lowmem-context-v2","original_source_revision":ORIGINAL_REV,
         "original_archive_sha256":ORIGINAL_ARCHIVE,"internal_archive_sha256":INTERNAL_ARCHIVE,
         "original_files_verified":len(PINS),"original_ledger_present":False,
         "input_checkpoint_sha256":sha,"input_checkpoint_bytes":INPUT_SIZE,
         "input_checkpoint_newly_observed":False,"input_checkpoint_manifest":manifest,
         "previous_recovery_archive_sha256":FAILED_RECOVERY_ARCHIVE,
         "previous_recovery_ledger_sha256":FAILED_RECOVERY_LEDGER,"max_threads":threads,
         "parallel_vivado_jobs":1,"mode":"SINGLE_PROCESS_FROM_OWNER_PHYSOPT_DCP",
         "physical_programming_authorized":False,"physical_dma_allowed":False,
         "runner_revision":subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()}
    (run/"context.json").write_text(json.dumps(ctx,indent=2,sort_keys=True)+"\n")
    (run/"memory_before.txt").write_text(Path("/proc/meminfo").read_text())
    return ctx

def inspect(run):
    rows={}
    for line in regular_under(run,"99_evidence_sha256.txt").read_text().splitlines():
        sha,name=line.split("  ",1)
        require(re.fullmatch("[0-9a-f]{64}",sha) is not None and name not in rows and
                re.fullmatch("[A-Za-z0-9_./-]+",name) is not None and
                not Path(name).is_absolute() and ".." not in Path(name).parts and
                Path(name).as_posix()==name,"bad ledger")
        require(digest(regular_under(run,name))==sha,"receipt hash mismatch: "+name)
        rows[name]=sha
    require(set(rows)=={p.relative_to(run).as_posix() for p in receipt_files(run)},"receipt file-set mismatch")
    for name,h in PINS.items():
        require(rows.get("original/"+name)==h,"original archive pin mismatch")
    ctx=json.loads((run/"context.json").read_text())
    require(ctx["original_source_revision"]==ORIGINAL_REV and ctx["original_archive_sha256"]==ORIGINAL_ARCHIVE and
            ctx["internal_archive_sha256"]==INTERNAL_ARCHIVE and ctx["max_threads"] in (1,2) and
            ctx["parallel_vivado_jobs"]==1 and ctx["original_files_verified"]==len(PINS) and
            ctx["original_ledger_present"] is False and
            ctx["physical_programming_authorized"] is False and ctx["physical_dma_allowed"] is False and
            ctx["input_checkpoint_newly_observed"] is False and
            ctx["previous_recovery_archive_sha256"]==FAILED_RECOVERY_ARCHIVE and
            ctx["previous_recovery_ledger_sha256"]==FAILED_RECOVERY_LEDGER,"invalid recovery context")
    require(rows.get("input_physopt.dcp")==ctx["input_checkpoint_sha256"]==INPUT_SHA and
            (run/"input_physopt.dcp").stat().st_size==INPUT_SIZE,"wrong input checkpoint")
    require(verify_checkpoint(run/"input_physopt.dcp")==ctx["input_checkpoint_manifest"],"manifest receipt mismatch")
    require(rows["resume_source.tcl"]==digest(TCL) and
            rows["runner_source.py"]==digest(Path(__file__).resolve()),"runner source mismatch")
    result=json.loads((run/"execution.json").read_text())
    rc=result["vivado_exit_status"]
    result.update(files_sha256_verified=len(rows),physical_programming_authorized=False,
                  physical_dma_allowed=False,native_replay_performed_by_reviewer=False)
    if rc!=0:
        return dict(result,status="LOWMEM_NATIVE_FAILURE_PRESERVED")
    require(all("reports/"+name in rows for name in REPORTS),"missing native reports")
    require(MARKER in (run/"04_stdout.txt").read_text().splitlines(),"missing completion marker")
    require(f"M085_V6_LOWMEM_THREADS={ctx['max_threads']}" in
            (run/"04_stdout.txt").read_text().splitlines(),"missing thread limit receipt")
    require((run/"reports/36_fixed_integrated_ROUTE_ONLY.dcp").stat().st_size>0,"empty routed DCP")
    retention((run/"reports/25_input_physopt_retention.txt").read_text())
    retention((run/"reports/29_route_retention.txt").read_text())
    meta=kv(run/"reports/40_native_result.txt")
    require(meta["schema"]=="m08-m085-staged-admission-v6-lowmem-resume-v2" and
            meta["checkpoint_identity"]=="PINNED_DCP_XML_AND_LIVE_HIERARCHY" and
            meta["implementation_mode"]==ctx["mode"] and meta["max_threads"]==str(ctx["max_threads"]) and
            meta["physical_programming_authorized"]==meta["physical_ddr_authorized"]=="NO" and
            meta["bitstream"]=="NOT_CREATED","invalid native metadata")
    identity=kv(run/"reports/24_checkpoint_identity.txt")
    require(identity.get("identity_basis")=="PINNED_DCP_XML_AND_LIVE_HIERARCHY" and
            identity.get("runtime_bd_ref")=="m08_m085_staged_admission_integrated_v6_bd" and
            identity.get("runtime_part","").lower() in ("","xck26-sfvc784-2lv-c") and
            "runtime_design_name" in identity,"invalid runtime identity")
    for key in ("register_setup_slack_ns","register_hold_slack_ns","global_setup_slack_ns","global_hold_slack_ns"):
        result[key]=float(meta[key])
        require(math.isfinite(result[key]),"nonfinite slack")
    return dict(result,status="LOWMEM_ROUTE_DIAGNOSTIC_COMPLETE_NOT_PHYSICAL_SIGNOFF",
                register_timing_nonnegative=all(result[k]>=0 for k in
                    ("register_setup_slack_ns","register_hold_slack_ns")),
                global_timing_nonnegative=all(result[k]>=0 for k in
                    ("global_setup_slack_ns","global_hold_slack_ns")))

def run_native(threads):
    require(not subprocess.check_output(["git","-C",str(ROOT),"status","--porcelain","--untracked-files=no"],text=True).strip(),
            "tracked working tree dirty")
    require("2025.2" in subprocess.check_output(["vivado","-version"],text=True,stderr=subprocess.STDOUT),"wrong Vivado version")
    base=Path.home()/"Thesis_Evidence/M08"
    original=base/ORIGINAL_NAME
    verify_original(original)
    run=Path(tempfile.mkdtemp(prefix="m08_m085_v6_lowmem_v2_",dir=base))
    print("M085_V6_LOWMEM_EVIDENCE_DIR="+str(run),flush=True)
    ctx=prepare(original,run,threads)
    start=time.monotonic()
    with (run/"04_stdout.txt").open("xb") as out,(run/"05_stderr.txt").open("xb") as err:
        rc=subprocess.run(["vivado","-mode","batch","-source",str(run/"resume_source.tcl"),
            "-log",str(run/"00_vivado.log"),"-journal",str(run/"01_vivado.jou"),
            "-tclargs",str(run),str(threads)],cwd=run/"work",stdout=out,stderr=err).returncode
    (run/"memory_after.txt").write_text(Path("/proc/meminfo").read_text())
    result={"vivado_exit_status":rc,"elapsed_seconds":time.monotonic()-start,
            "children_maxrss_kib":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
            "maxrss_scope":"maximum child RSS, not total system or process-tree peak"}
    (run/"execution.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    require(digest(verify_original(original))==ctx["input_checkpoint_sha256"],"original changed during route")
    write_ledger(run)
    print(json.dumps(inspect(run),indent=2,sort_keys=True))
    return 0 if rc==0 else 3

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threads",type=int,choices=(1,2),default=2)
    parser.add_argument("--review",type=Path)
    args=parser.parse_args()
    if args.review:
        result=inspect(args.review)
        print(json.dumps(result,indent=2,sort_keys=True))
        return 0 if result["vivado_exit_status"]==0 else 3
    return run_native(args.threads)

if __name__=="__main__":
    try:
        sys.exit(main())
    except (ValueError,OSError,KeyError,zipfile.BadZipFile,ET.ParseError,subprocess.CalledProcessError) as exc:
        print("M085_V6_LOWMEM_REJECTED: "+str(exc),file=sys.stderr)
        sys.exit(2)
