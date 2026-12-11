#!/usr/bin/env python3
"""Exact-read PMU matched experiment. Distinct cold one-shot guard.
No prior trial rerun, no coalescing, no new build, unchanged shared host flow.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

import m08_application_control_phase2_pmu_pack as candidate
import m08_application_control_snapshot_physical as snapshot
from m08_m085_boot_integration_review import find_archive

q=snapshot.q
pn=snapshot.pn
physical=snapshot.physical
host=snapshot.host
capture=snapshot.capture
clock_evidence=snapshot.clock_evidence
check_staged=snapshot.check_staged
scheduling_evidence=snapshot.scheduling_evidence
recovery_quiet_preflight=snapshot.recovery_quiet_preflight
prior=snapshot.prior
snap=snapshot.snap
PACK_SHA="146b6ca14dbbccc8a259fcbdcdf114f7338772f99b86cdeecd3e405dd5d07348"
PACK_BYTES=43923063
OWNER="857fb45baa113b84a784d1afc27a562e85f6b5e1"
ELF_SHA="2b68c1958fc2519e5f96878f7edf89fee8f36deb3595e3b988048a64a2a9eb84"
RX_SHA="7c5bac6a51045d800b402363e4bb7c396def6716bf5683b9e1cdf198b05fc873"
RUNNER_SHA="896cce86cb5c5ff95468eaa1f612a50d4c4394440ae54275564def4578fd8f40"
MANIFEST_SHA="08932fc6df11cc41103c725f963137592072c97e0924557c7a9562ddcfa6350b"
DDR_BYTES=snapshot.DDR_BYTES
ATTEMPT="m08_application_track_a_full1024_phase2_pmu_attempt_"+PACK_SHA+".json"
ARCHIVE="original_control_phase2_pmu_physical.tar.gz"
PREFIX="m08_control_phase2_pmu_physical_"
SELF="scripts/m08_application_control_phase2_pmu_physical.py"
TEST="tests/test_m08_application_control_phase2_pmu_physical.py"
SUCCESS="NPS1_TRACK_A_FULL1024_PHASE2_PMU_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"

def baseline_bytes(base):
    old=snapshot.baseline_bytes(base)
    raw=find_archive(base,snapshot.ARCHIVE,candidate.pmu.phase2.PHYSICAL_SHA).read_bytes()
    phys=q.records(q.exact(raw,candidate.pmu.phase2.PHYSICAL_SHA,"accepted snapshot physical",18054267))
    if (len(phys)!=186 or phys["owner_revision.txt"].decode().strip()!=candidate.PHYSICAL_OWNER or
        json.loads(phys["application_session_result.json"])["status"]!=snapshot.SUCCESS):
        raise ValueError("accepted snapshot physical receipt")
    path=find_archive(base,snapshot.candidate.ARCHIVE,snapshot.PACK_SHA)
    if path.read_bytes()!=phys["accepted_"+snapshot.candidate.ARCHIVE]:
        raise ValueError("snapshot original drift")
    return old,phys,path

def prior_guard(base,baseline):
    old,phys,_=baseline
    guards=snapshot.prior_guard(base,old)
    if any(phys[n]!=v for n,v in guards.items()):
        raise ValueError("prior consumed guard drift")
    g=q.exact((base/snapshot.ATTEMPT).read_bytes(),candidate.GUARD_SHA,"consumed snapshot guard")
    if g!=phys["attempt.json"]:raise ValueError("snapshot guard drift")
    return dict(guards,**{"consumed_snapshot_attempt.json":g})

def validate(raw,rev,baseline):
    d=q.records(q.exact(raw,PACK_SHA,"accepted exact-read PMU bound package",PACK_BYTES))
    if len(d)!=240 or d["owner_revision.txt"].decode().strip()!=OWNER:
        raise ValueError("package identity")
    old_baseline,phys,path=baseline
    opt,pmu_elf=candidate.pmu_original(d["accepted_"+candidate.pmu.ARCHIVE])
    old_raw=path.read_bytes()
    if d["accepted_"+snapshot.candidate.ARCHIVE]!=old_raw or old_raw!=phys["accepted_"+snapshot.candidate.ARCHIVE]:
        raise ValueError("nested snapshot package")
    old,m,values,reference=snapshot.validate(old_raw,rev,old_baseline)
    if m!=json.loads(phys["manifest.json"]) or values["pmufw.elf"]!=opt["accepted_test3_pmufw.elf"]:
        raise ValueError("matched PMU baseline")
    sources={n[7:]:v for n,v in d.items() if n.startswith("inputs/")}
    want={n[7:]:v for n,v in phys.items() if n.startswith("inputs/")}
    if len(want)!=142:raise ValueError("baseline input count")
    for n,v in opt.items():
        if not n.startswith("inputs/"):continue
        key=n[7:]
        if key in want and want[key]!=v:raise ValueError("native input drift "+key)
        want[key]=v
    for key in (candidate.SELF,candidate.TEST):want[key]=q.git_bytes(OWNER,key)
    if len(sources)!=156 or sources!=want:raise ValueError("package input extent")
    for n,v in sources.items():
        if v!=q.git_bytes(OWNER,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("package source drift "+n)
    for n in (SELF,TEST):
        if (q.ROOT/n).read_bytes()!=q.git_bytes(rev,n):raise ValueError("uncommitted launcher "+n)
    for n in ("original_consumed_attempt.json","consumed_trace_off_attempt.json","consumed_packed_attempt.json","consumed_profile_attempt.json"):
        if d[n]!=phys[n]:raise ValueError("archived prior guard "+n)
    if d["consumed_snapshot_attempt.json"]!=phys["attempt.json"]:raise ValueError("archived snapshot guard")
    r=json.loads(d["result.json"])
    if (r["status"]!=candidate.PASS or r["bl31_built"] is not True or r["loader_created"] is not True or
        r["bl31_sha256"]!=ELF_SHA or r["bl31_bytes"]!=666112 or r["binding_sha256"]!=candidate.BINDING_SHA or
        r["linked_instruction_words"]!=10915 or r["changed_instruction_words"]!=0 or r["pmu_sha256"]!=candidate.PMU_SHA or
        r["runner_sha256"]!=RUNNER_SHA or r["manifest_sha256"]!=MANIFEST_SHA or
        any(r.get(k) is not False for k in ("physical_release","boot_authorized","arm_authorized","board_access",
             "pmu_rebuilt","fsbl_rebuilt","linux_rebuilt","bitstream_created","coalescing_used"))):
        raise ValueError("native package terminal")
    rec=json.loads(old["binding/binding.json"])
    binding,header=candidate.rebind(rec,old[candidate.HEADER])
    if (json.loads(d["binding/binding.json"])!=binding or d[candidate.HEADER]!=header or
        d["boot_layout.json"]!=old["boot_layout.json"] or d["bound_linux.dtb"]!=old["bound_linux.dtb"]):
        raise ValueError("binding or layout replay")
    if {n:v for n,v in d.items() if n.startswith("upstream/")}!={n:v for n,v in old.items() if n.startswith("upstream/")}:
        raise ValueError("vendor drift")
    effective={n:v for n,v in old.items() if n.startswith("effective/")}
    effective["effective/"+candidate.EFFECTIVE_HEADER]=header
    if effective!={n:v for n,v in d.items() if n.startswith("effective/")}:
        raise ValueError("effective source replay")
    if not candidate.native.build_log_ok(d["build.txt"].decode()):raise ValueError("native build log")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"reviewed BL31",666112)
    segs=candidate.native.load_segments(elf,0x1000,0,0x200000)
    if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,61440,5),(0x10000,126976,6)] or segs[1][1]!=values["bl31_load1.bin"]:
        raise ValueError("BL31 geometry or RW delta")
    q.exact(segs[0][1],RX_SHA,"reviewed RX",61440)
    delta=candidate.pack.machine_delta(elf,d["bl31_disassembly.txt"],old)
    if delta!=json.loads(d["instruction_delta.json"]) or delta["old_words"]!=10915 or delta["new_words"]!=10915 or delta["changed_words"]:
        raise ValueError("BL31 instruction delta")
    review=candidate.rx_review(values["bl31_load0.bin"],segs[0][1],rec["binding"],binding["binding"])
    if review!=json.loads(d["rx_delta.json"]) or review["changed_bytes"]!=38:
        raise ValueError("RX byte delta")
    values["bl31_load0.bin"]=segs[0][1]
    values["pmufw.elf"]=pmu_elf
    runner,manifest=candidate.derive(old[q.RUNNER],m,values,ELF_SHA,OWNER)
    q.exact(runner,RUNNER_SHA,"reviewed runner")
    q.exact(d["manifest.json"],MANIFEST_SHA,"reviewed manifest")
    if (runner!=d[q.RUNNER] or d["original_"+q.RUNNER]!=old[q.RUNNER] or
        manifest!=json.loads(d["manifest.json"]) or d[q.BIT]!=old[q.BIT] or
        d["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or d["tcl_syntax_stderr.txt"]):
        raise ValueError("package loader/manifest/bit replay")
    for n,v in values.items():
        if v!=d["payloads/"+n]:raise ValueError("exact payload "+n)
    return d,manifest,values,reference


def reserve(base,out,rev):
    record={"pack_sha256":PACK_SHA,"runner_sha256":RUNNER_SHA,"manifest_sha256":MANIFEST_SHA,
            "owner_revision":rev,"session":str(out),"operator_approved_cold_nps1":True,
            "frames":1024,"hardware_trace":False,"component_profile":True,"control_snapshot":True,"optimized_pmu":True}
    with (base/ATTEMPT).open("x") as f:
        json.dump(record,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    return (base/ATTEMPT).read_bytes()


def run_host(session,uart,before_launch):
    """Application-only host; use unchanged shared UART and PTY primitives."""
    result={"status":"INCOMPLETE_OR_FAILED","xsdb_started":False,
        "xsdb_exit_code":None,"arm_enabled":False,"physical_release":False,
        "pack_sha256":PACK_SHA,"runner_sha256":RUNNER_SHA,
        "manifest_sha256":MANIFEST_SHA,"debugger_staging_bytes":DDR_BYTES,
        "cold_nps1_operator_approved":True,"allocation_release_authorized":False}
    proc=None;master=None
    try:
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=physical.XSDB_PATH:
            raise ValueError("source exact reviewed Vivado 2025.2 XSDB")
        with host.exclusive_uart(uart) as fd, (session/"prelaunch_uart.bin").open("xb+") as pre, \
                (session/"uart.log").open("xb") as serial, (session/"xsdb.log").open("xb") as terminal:
            result.update(uart_device=str(uart.resolve()),capture_pid=os.getpid(),exclusive_uart=True)
            result["prelaunch_initial_nul_bytes"]=recovery_quiet_preflight(fd,pre)
            result["prelaunch_quiet_pass"]=True
            host.require_users(uart.resolve(),{os.getpid()})
            # Reserve after the quiet gate, before the first possible XSDB
            # invocation. Failure after reservation still consumes the guard.
            before_launch()
            env=dict(os.environ,BUNDLE=str(session/"verified_bundle"),SESSION=str(session))
            print("Launching XSDB once. Monitor xsdb.log and uart.log.",flush=True)
            proc,master=host.launch_terminal([xsdb,str(session/q.RUNNER)],env)
            result.update(xsdb_started=True,xsdb_terminal="dedicated_controlling_pty")
            terminal_open=True
            deadline=time.monotonic()+pn.HOST_BACKSTOP_SECONDS
            while proc.poll() is None:
                if time.monotonic()>=deadline:raise RuntimeError("host session deadline; power off")
                host.capture(fd,serial,.05)
                if serial.tell()>pn.UART_LIMIT:raise RuntimeError("UART extent exceeded; power off")
                if terminal_open:terminal_open=host.drain_terminal(master,terminal,0)
            result["xsdb_exit_code"]=proc.returncode
            host.finish_terminal(master,terminal)
            deadline=time.monotonic()+.3
            while time.monotonic()<deadline:
                host.capture(fd,serial,max(0,min(.1,deadline-time.monotonic())))
            if proc.returncode!=0:raise RuntimeError("XSDB failed; see original log; power off")
            if serial.tell()>pn.UART_LIMIT:raise RuntimeError("UART extent exceeded; power off")
            result["status"]="HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED"
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        host.stop_child(proc)
        if master is not None:os.close(master)
        if proc is not None:
            result["xsdb_exit_code"]=proc.returncode
            q.write(session,"xsdb_exit_code.txt",(str(proc.returncode)+"\n").encode())
        for name,key in (("uart.log","uart_bytes"),("prelaunch_uart.bin","prelaunch_bytes")):
            if (session/name).is_file():result[key]=(session/name).stat().st_size
        q.put_json(session,"host_session_result.json",result)
        print(json.dumps(result,indent=2),flush=True)
        print("Power off the KV260. Preserve this session; no automatic retry.",flush=True)
    return 0 if result["status"]=="HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED" else 1


def execute(base,out,archive,uart):
    rev=q.current_revision();raw=archive.read_bytes()
    baseline=baseline_bytes(base)
    d,m,values,reference=validate(raw,rev,baseline)
    guards=prior_guard(base,baseline)
    uart=physical.uart_preflight(uart)
    session=out/"receipt";session.mkdir()
    result={"status":"INCOMPLETE_OR_FAILED","host_complete":False,"physical_ddr_verified":False,
        "arm_observed":None,"attempt_reserved":False,"physical_acceptance":False,
        "allocation_release_authorized":False}
    try:
        for n,v in d.items():
            if n.startswith("inputs/"):q.write(session,n,v)
        for n in (SELF,TEST):q.write(session,"inputs/"+n,(q.ROOT/n).read_bytes())
        q.write(session,"owner_revision.txt",(rev+"\n").encode())
        q.write(session,"accepted_"+candidate.ARCHIVE,raw)
        for n,v in guards.items():q.write(session,n,v)
        for n in ("manifest.json","binding/binding.json","bound_linux.dtb",q.RUNNER):
            q.write(session,n,d[n])
        q.syntax_check(d[q.RUNNER],session)
        q.write(session,"verified_bundle/"+q.BIT,d[q.BIT])
        for n,v in values.items():q.write(session,"verified_bundle/payloads/"+n,v)
        def before_launch():
            attempt=reserve(base,out,rev)
            result["attempt_reserved"]=True
            q.write(session,"attempt.json",attempt)
        rc=run_host(session,uart,before_launch)
        if (session/"uart.log").is_file():
            uart_data=(session/"uart.log").read_bytes()
            if b"NPS1 op=3 rc=0 state=3 " in uart_data:result["arm_observed"]=True
        if rc:raise ValueError("host incomplete or failed; preserve original evidence")
        result["host_complete"]=True
        if not check_staged(session,values,m):raise ValueError("physical staging")
        result["physical_ddr_verified"]=True
        captured=capture(uart_data)
        q.write(session,"inference_capture.bin",captured)
        # Board may be powered off now; no target access during CPU review.
        print("Capture complete. Power off now; reviewing retained bytes offline.",flush=True)
        checked=pn.profile.review_capture(captured,reference)
        summary=prior.component_summary(checked)
        q.put_json(session,"component_timing_summary.json",summary)
        q.put_json(session,"uart_numeric_review.json",checked)
        clock=clock_evidence(uart_data)
        q.put_json(session,"clock_evidence.json",clock)
        internal=snap.review_uart(uart_data,summary["components"]["smc"]["sum_ns"])
        q.put_json(session,"control_snapshot_review.json",internal)
        scheduling=scheduling_evidence(uart_data)
        q.put_json(session,"scheduling_evidence.json",scheduling)
        result.update(arm_observed=True,frames=checked["frames"],
            capture_bytes=len(captured),commands=checked["commands"],
            verified_output_counts=checked["frames"]*10,clocksource=clock["clocksource"],
            median_service_ns=checked["median_service_ns"],p95_service_ns=checked["p95_service_ns"],
            sum_service_ns=checked["sum_service_ns"],population_span_ns=checked["population_span_ns"],
            component_summary_sha256=q.sha((session/"component_timing_summary.json").read_bytes()),
            control_snapshot_sha256=q.sha((session/"control_snapshot_review.json").read_bytes()),
            total_profiler_overhead_measured=False,
            rcu_or_lockup_warnings=scheduling["warning_count"])
        if scheduling["warning_count"]:raise ValueError("RCU or lockup warnings; timing acceptance refused; numeric evidence retained")
        result["status"]=SUCCESS
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"application_session_result.json",result)
        q.seal(out,ARCHIVE)
        print(json.dumps(result,indent=2));print(out/ARCHIVE,flush=True)
        print("Power off the KV260; do not retry.",flush=True)
    return 0 if result["status"]==SUCCESS else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run-phase2-pmu-full1024",action="store_true")
    mode.add_argument("--verify-only",action="store_true")
    p.add_argument("--approve-cold-nps1",action="store_true")
    p.add_argument("--out",type=Path)
    p.add_argument("--uart",type=Path,default=physical.UART_DEVICE)
    a=p.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,candidate.ARCHIVE,PACK_SHA)
        if a.verify_only:
            if a.approve_cold_nps1 or a.out is not None:raise ValueError("offline verification only")
            baseline=baseline_bytes(base)
            d,m,values,reference=validate(archive.read_bytes(),q.current_revision(),baseline)
            prior_guard(base,baseline)
            if (base/ATTEMPT).exists():raise ValueError("profile attempt already consumed")
            with tempfile.TemporaryDirectory() as tmp:q.syntax_check(d[q.RUNNER],Path(tmp))
            print("NPS1_TRACK_A_FULL1024_PHASE2_PMU_EXACT_PACKAGE_OFFLINE_PASS")
            return 0
        if not a.approve_cold_nps1 or a.out is None:raise ValueError("explicit cold approval and output required")
        out=a.out.resolve(strict=True)
        if out.parent!=base or not out.name.startswith(PREFIX) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh full1024 physical output required")
        if (base/ATTEMPT).exists():raise ValueError("full1024 attempt already consumed")
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=physical.XSDB_PATH:
            raise ValueError("source exact reviewed Vivado 2025.2 XSDB")
        for tool in ("tclsh","sha256sum","cmp","fuser"):
            if not shutil.which(tool):raise ValueError("missing "+tool)
        return execute(base,out,archive,a.uart)
    except (Exception,KeyboardInterrupt) as exc:
        print("Full1024 gate refused:",exc,file=sys.stderr)
        print("Power off the KV260; do not retry automatically.",file=sys.stderr)
        return 1


if __name__=="__main__":raise SystemExit(main())
