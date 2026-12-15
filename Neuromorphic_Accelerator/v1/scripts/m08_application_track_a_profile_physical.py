#!/usr/bin/env python3
"""Exact reviewed Track A full1024 component-profile cold physical experiment."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import statistics

import m08_application_track_a_profile_pack as candidate
import m08_application_track_a_profile_native as pn
import m08_application_track_a_trace_off_physical as live
import m08_application_track_a_population_recovery_physical as baseline_physical
from m08_m085_boot_integration_review import find_archive

native=candidate.old
recovery=native.recovery
pop=native.pop
physical=native.physical
q=candidate.q
host=baseline_physical.host
capture=pn.capture
clock_evidence=baseline_physical.clock_evidence
check_staged=baseline_physical.check_staged
scheduling_evidence=baseline_physical.scheduling_evidence
recovery_quiet_preflight=baseline_physical.recovery_quiet_preflight
PACK_SHA="c8f097e552e6fed499eff1f2af13ed514d423b1c24203af60e85139358729ba2"
PACK_BYTES=11580921
OWNER="0b7f91eb0f855e5b86f0bcd10e75cc8ccb55db1c"
MANIFEST_SHA="1ed0dc7ed20fad10149a0e27b07c9d64bacf7fd6d4d516c462b0da9ed1858ae7"
RUNNER_SHA="75b3df56b99bafd371a9014832791b49c78f0dcb8f08be1660acf3e27debfe23"
ELF_SHA="29c454c4546c249937c40286b9a1cdafd76422cb19ca9d1028b0d21ad45dbb31"
INVENTORY_SHA="3f4882e9c969b4796373318ad1e9eb6891d26f5f0f9292e658d64276165a53db"
DELTA_SHA="98fab2af512791d9b08628ea5ed401cb0647ee08b80e36b5bebb2d209a79ca38"
RX_SHA="54cbe8fd5bdb5b60960ae1bc2638e309547a6498635f933c48f4743d9b08a1be"
DDR_BYTES=candidate.DDR_BYTES
ATTEMPT="m08_application_track_a_full1024_profile_attempt_"+PACK_SHA+".json"
ARCHIVE="original_track_a_profile_physical.tar.gz"
PREFIX="m08_application_track_a_profile_physical_"
SELF="scripts/m08_application_track_a_profile_physical.py"
TEST="tests/test_m08_application_track_a_profile_physical.py"
SUCCESS="NPS1_TRACK_A_FULL1024_PROFILE_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"


def baseline_bytes(base):
    trace_on=live.baseline_bytes(base)
    raw=find_archive(base,live.ARCHIVE,pn.control.opt.BASELINE_PHYSICAL_SHA).read_bytes()
    return trace_on,raw


def prior_guard(base,baseline):
    trace_on,raw=baseline
    actual=pn.control.physical_control(raw)
    trace_guard=live.prior_guard(base,trace_on)
    if trace_guard!=actual["original_consumed_attempt.json"]:
        raise ValueError("trace-on guard drift")
    live_guard=q.exact((base/live.ATTEMPT).read_bytes(),pn.control.GUARD_SHA,"consumed trace-off guard")
    if live_guard!=actual["attempt.json"]:
        raise ValueError("trace-off guard drift")
    packed_guard=q.exact((base/pn.packed.ATTEMPT).read_bytes(),pn.PACKED_GUARD_SHA,"consumed packed guard")
    return {"original_consumed_attempt.json":trace_guard,"consumed_trace_off_attempt.json":live_guard,
            "consumed_packed_attempt.json":packed_guard}


def validate(raw,rev,baseline):
    d=q.records(q.exact(raw,PACK_SHA,"accepted profile native package",PACK_BYTES))
    if len(d)!=211 or d["owner_revision.txt"].decode().strip()!=OWNER:
        raise ValueError("profile receipt identity")
    sources={n[7:]:v for n,v in d.items() if n.startswith("inputs/")}
    if len(sources)!=128:
        raise ValueError("profile package source set")
    for n,v in sources.items():
        if v!=q.git_bytes(OWNER,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("package source drift "+n)
    for n in (SELF,TEST):
        if (q.ROOT/n).read_bytes()!=q.git_bytes(rev,n):
            raise ValueError("uncommitted launcher "+n)
    trace_on,raw_control=baseline
    actual=pn.control.physical_control(raw_control)
    old,old_m,old_values,reference=live.validate(actual["accepted_original_track_a_trace_off_pack.tar.gz"],rev,trace_on)
    with tempfile.TemporaryDirectory() as tmp:
        # Re-run native admission, not a native build. No target access.
        nd,binding=candidate.verify_native(d["accepted_"+pn.ARCHIVE],old,old_values,rev,Path(tmp))
        verified={p.relative_to(tmp).as_posix()[7:]:p.read_bytes()
                  for p in (Path(tmp)/"inputs").rglob("*") if p.is_file()}
        if verified!=sources:
            raise ValueError("nested/native package source set")
    for n in ("binding/binding.json","binding/m08_application_package.h","uart_envelope.json","future_uart_gate.tcl"):
        if d[n]!=nd[n]:raise ValueError("profile native/package drift "+n)
    for n in ("m08_application_workload.h","workload.json"):
        if d[n]!=nd["candidate/"+n]:raise ValueError("profile workload drift "+n)
    r=json.loads(d["result.json"])
    if (r["status"]!=candidate.PASS or r["manifest_sha256"]!=MANIFEST_SHA or
        r["runner_sha256"]!=RUNNER_SHA or r["bl31_sha256"]!=ELF_SHA or
        r["binding_sha256"]!=candidate.BINDING_SHA or
        (r["linked_instruction_words"],r["changed_instruction_words"])!=(10583,0) or
        any(r.get(k) is not True for k in ("bl31_built","loader_created","xsdb_smoke_pass")) or
        any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized",
            "fsbl_rebuilt","pmu_rebuilt","bitstream_created","linux_rebuilt"))):
        raise ValueError("package result")
    m=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"accepted profile manifest"))
    q.exact(d["payload_inventory.json"],INVENTORY_SHA,"accepted inventory")
    q.exact(d["xsdb_smoke.log"],physical.SMOKE_SHA,"offline smoke")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"accepted profile BL31",655208)
    segs=candidate.linked(elf,binding)
    delta=json.loads(q.exact(d["instruction_delta.json"],DELTA_SHA,"reviewed instruction delta"))
    if candidate.machine_delta(elf,d["bl31_disassembly.txt"],old)!=delta:
        raise ValueError("instruction delta replay")
    rx=json.loads(q.exact(d["rx_delta.json"],RX_SHA,"reviewed RX delta"))
    if candidate.rx_review(old_values["bl31_load0.bin"],segs[0][1],binding)!=rx or rx["unexpected_bytes"]:
        raise ValueError("RX delta replay")
    if {n:v for n,v in d.items() if n.startswith("upstream/")}!={n:v for n,v in old.items() if n.startswith("upstream/")}:
        raise ValueError("vendor source drift")
    effective={n:v for n,v in old.items() if n.startswith("effective/")}
    effective["effective/"+candidate.native.PKG+"/m08_application_package.h"]=d["binding/m08_application_package.h"]
    if effective!={n:v for n,v in d.items() if n.startswith("effective/")}:
        raise ValueError("firmware overlay delta")
    if (m["owner_revision"]!=OWNER or m["frames"]!=1024 or m["commands"]!=27648 or
        m["capture_bytes"]!=pn.CAPTURE_BYTES or m["frame_bytes"]!=pn.profile.FRAME_BYTES or
        m["debugger_staging_bytes"]!=DDR_BYTES or m["runner_sha256"]!=RUNNER_SHA or
        m["binding_sha256"]!=candidate.BINDING_SHA or m["bitstream_sha256"]!=candidate.BIT_SHA or
        m["buckets"]!=list(pn.profile.BUCKETS) or m["profile_calibration_pairs"]!=pn.profile.CAL_PAIRS or
        m["hardware_trace"] is not False or m["capture_trace"] is not False or m["clock"]!=pop.CLOCK or
        m["uart_observation_ms"]!=pn.OBSERVATION_MS or m["uart_limit"]!=pn.UART_LIMIT or
        m["host_backstop_seconds"]!=pn.HOST_BACKSTOP_SECONDS or m["inter_frame_cond_resched"] is not True or
        any(m.get(k) is not False for k in ("physical_release","boot_authorized","arm_authorized"))):
        raise ValueError("manifest scope")
    rows=m["payloads"]
    if len(rows)!=8 or {r["name"] for r in rows}!=set(candidate.pack.NAMES):
        raise ValueError("payload set")
    values={r["name"]:q.exact(d["payloads/"+r["name"]],r["sha256"],r["name"],r["bytes"]) for r in rows}
    if any(values[n]!=old_values[n] for n in values if n not in ("bl31_load0.bin","linux_Image.bin","initramfs.cpio")):
        raise ValueError("retained payload change")
    if any(values["bl31_load%d.bin"%i]!=v for i,(_,v,_) in enumerate(segs)):
        raise ValueError("linked transport")
    dt=q.exact(d["bound_linux.dtb"],native.DT_SHA,"bound DT",46310)
    if values["linux.dtb"]!=dt+b"\0\0" or dt!=nd["bound_linux.dtb"]:
        raise ValueError("DT transport")
    for row in binding["boot"]:
        v={"image":values["linux_Image.bin"],"dtb":dt,"initrd":values["initramfs.cpio"],"bl33":values["bl33_load0.bin"]}[row["name"]]
        q.exact(v,row["sha256"],"bound "+row["name"],row["bytes"])
    if values["linux_Image.bin"]!=nd["linux_Image_padded.bin"] or values["initramfs.cpio"]!=nd["initramfs.cpio"]:
        raise ValueError("accepted profile executable mismatch")
    bit=q.exact(d[q.BIT],candidate.BIT_SHA,"accepted trace-off bit",7797842)
    for name,key in (("pmufw.elf","pmu"),("fsbl.elf","fsbl")):
        q.exact(values[name],binding["outer_sha256"][key],name)
    if q.sha(bit)!=binding["outer_sha256"]["bitstream"] or q.sha(d["m08_application_workload.h"])!=binding["workload_header_sha256"]:
        raise ValueError("outer binding")
    if q.exact(d["original_"+q.RUNNER],live.RUNNER_SHA,"original loader")!=old[q.RUNNER]:
        raise ValueError("original loader drift")
    runner,derived=candidate.derive(old,values,bit,d["future_uart_gate.tcl"])
    if runner!=q.exact(d[q.RUNNER],RUNNER_SHA,"profile loader") or derived!=rows:
        raise ValueError("loader replay")
    return d,m,values,reference


def component_summary(checked):
    """Summarize only a reviewed, exact capture; never subtract calibration."""
    rows=checked["component_rows"]
    service=checked["per_frame"]
    if len(rows)!=1024 or len(service)!=1024:
        raise ValueError("profile summary population")
    buckets=pn.profile.BUCKETS
    totals={k:[] for k in buckets}
    for i,(r,s) in enumerate(zip(rows,service),1):
        ns=r["duration_ns"]
        if r["frame"]!=i or s["frame"]!=i or set(ns)!=set(buckets) or sum(ns.values())!=s["service_ns"]:
            raise ValueError("profile summary coverage")
        for k in buckets:totals[k].append(ns[k])
    total=checked["sum_service_ns"]
    if total<=0 or sum(map(sum,totals.values()))!=total:
        raise ValueError("profile total coverage")
    metrics={}
    for k,vals in totals.items():
        ordered=sorted(vals)
        metrics[k]=dict(sum_ns=sum(vals),median_ns=statistics.median(vals),
                        p95_ns=ordered[(95*len(vals)+99)//100-1],
                        service_fraction=sum(vals)/total)
    return dict(frames=1024,sum_service_ns=total,components=metrics,
        calibration=checked["calibration"],instrumented_median_ns=checked["median_service_ns"],
        accepted_trace_off_median_ns=284483990,
        median_difference_fraction=checked["median_service_ns"]/284483990-1,
        total_profiler_overhead_measured=False,host_wait_is_pl_cycles=False,
        physical_acceptance=False)


def reserve(base,out,rev):
    record={"pack_sha256":PACK_SHA,"runner_sha256":RUNNER_SHA,"manifest_sha256":MANIFEST_SHA,
            "owner_revision":rev,"session":str(out),"operator_approved_cold_nps1":True,
            "frames":1024,"hardware_trace":False,"component_profile":True}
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
        summary=component_summary(checked)
        q.put_json(session,"component_timing_summary.json",summary)
        q.put_json(session,"uart_numeric_review.json",checked)
        clock=clock_evidence(uart_data)
        q.put_json(session,"clock_evidence.json",clock)
        scheduling=scheduling_evidence(uart_data)
        q.put_json(session,"scheduling_evidence.json",scheduling)
        result.update(arm_observed=True,frames=checked["frames"],
            capture_bytes=len(captured),commands=checked["commands"],
            verified_output_counts=checked["frames"]*10,clocksource=clock["clocksource"],
            median_service_ns=checked["median_service_ns"],p95_service_ns=checked["p95_service_ns"],
            sum_service_ns=checked["sum_service_ns"],population_span_ns=checked["population_span_ns"],
            component_summary_sha256=q.sha((session/"component_timing_summary.json").read_bytes()),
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
    mode.add_argument("--run-profile-full1024",action="store_true")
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
            print("NPS1_TRACK_A_FULL1024_PROFILE_EXACT_PACKAGE_OFFLINE_PASS")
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
