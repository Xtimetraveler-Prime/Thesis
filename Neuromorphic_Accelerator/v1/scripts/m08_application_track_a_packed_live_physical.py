#!/usr/bin/env python3
"""Exact reviewed packed-live Track A full1024 cold physical experiment."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

import m08_application_track_a_packed_live_pack as candidate
import m08_application_track_a_trace_off_physical as live
import m08_application_track_a_packed_live_native as packed
import m08_application_track_a_population_recovery_physical as baseline_physical
from m08_m085_boot_integration_review import find_archive

native=candidate.old
recovery=native.recovery
pop=native.pop
physical=native.physical
q=candidate.q
host=baseline_physical.host
capture=baseline_physical.capture
clock_evidence=baseline_physical.clock_evidence
check_staged=baseline_physical.check_staged
scheduling_evidence=baseline_physical.scheduling_evidence
recovery_quiet_preflight=baseline_physical.recovery_quiet_preflight
PACK_SHA="d0aee651512b6baa85a3598148e2a6ee5be85119e7a902431e3ac02b00bc7b72"
PACK_BYTES=6646322
OWNER="8cfbe81d98bc0cc8bc3d9f51e3caf2506bdd62bd"
MANIFEST_SHA="57d06b5ece4c96ca80137343c40c6c06bc5203faca9399ab9bff07e28ec3c8b3"
RUNNER_SHA="638534989e0939972a11d5d31628aaa9ec7e2cc242d7234ae7074d7d2742c8d8"
ELF_SHA="5142067e02285935f6cb0801cfd92fbd669c956c6d5be43666f8e0b546f90c0b"
INVENTORY_SHA="3a7c691c266c0875ae3fdca3eee0b41209a4382394eb04c14c7341e7742b16dd"
DELTA_SHA="98fab2af512791d9b08628ea5ed401cb0647ee08b80e36b5bebb2d209a79ca38"
RX_SHA="0eac387e2d26f58060943889d5b60ccb05135fba3ee1f332cbe6000d5dfaa1db"
BASELINE_GUARD_SHA=packed.GUARD_SHA
DDR_BYTES=native.DDR_BYTES
ATTEMPT="m08_application_track_a_full1024_packed_live_attempt_"+PACK_SHA+".json"
ARCHIVE="original_track_a_packed_live_physical.tar.gz"
PREFIX="m08_application_track_a_packed_live_physical_"
SELF="scripts/m08_application_track_a_packed_live_physical.py"
TEST="tests/test_m08_application_track_a_packed_live_physical.py"
SUCCESS="NPS1_TRACK_A_FULL1024_PACKED_LIVE_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"


def baseline_bytes(base):
    return find_archive(base,live.ARCHIVE,packed.opt.BASELINE_PHYSICAL_SHA).read_bytes()


def check_workload(d,old):
    for name in ("m08_application_workload.h","workload.json"):
        if d[name]!=old[name]:
            raise ValueError("frozen workload change "+name)
    q.exact(d["m08_application_workload.h"],candidate.ex.HEADER_SHA,"retained workload")


def validate(raw,rev,baseline_raw,trace_on_raw):
    d=q.records(q.exact(raw,PACK_SHA,"accepted packed-live native package",PACK_BYTES))
    if len(d)!=193 or d["owner_revision.txt"].decode().strip()!=OWNER:
        raise ValueError("packed-live receipt identity")
    if {n[7:] for n in d if n.startswith("inputs/")}!=set(candidate.INPUTS):
        raise ValueError("source set")
    for n in candidate.INPUTS:
        v=d["inputs/"+n]
        if v!=q.git_bytes(OWNER,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("package source drift "+n)
    for n in (SELF,TEST):
        if (q.ROOT/n).read_bytes()!=q.git_bytes(rev,n):
            raise ValueError("uncommitted launcher "+n)
    control=packed.physical_control(baseline_raw)
    old,old_m,old_values,reference=live.validate(
        control["accepted_original_track_a_trace_off_pack.tar.gz"],rev,trace_on_raw)
    check_workload(d,old)
    r=json.loads(d["result.json"])
    if (r["status"]!=candidate.PASS or r["manifest_sha256"]!=MANIFEST_SHA or
        r["runner_sha256"]!=RUNNER_SHA or r["bl31_sha256"]!=ELF_SHA or
        r["binding_sha256"]!=candidate.BINDING_SHA or
        (r["linked_instruction_words"],r["changed_instruction_words"])!=(10583,0) or
        any(r.get(k) is not True for k in ("bl31_built","loader_created","xsdb_smoke_pass")) or
        any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized",
            "fsbl_rebuilt","pmu_rebuilt","bitstream_created","linux_rebuilt"))):
        raise ValueError("package result")
    m=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"accepted live manifest"))
    q.exact(d["payload_inventory.json"],INVENTORY_SHA,"accepted inventory")
    q.exact(d["xsdb_smoke.log"],physical.SMOKE_SHA,"offline smoke")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"accepted live BL31",655208)
    binding=json.loads(d["binding/binding.json"])
    if binding["binding_sha256"]!=candidate.BINDING_SHA:
        raise ValueError("binding identity")
    segs=candidate.linked(elf,binding["binding"])
    delta=json.loads(q.exact(d["instruction_delta.json"],DELTA_SHA,"reviewed instruction delta"))
    if candidate.machine_delta(elf,d["bl31_disassembly.txt"],old)!=delta or delta["changed_words"]!=0:
        raise ValueError("instruction delta replay")
    rx=json.loads(q.exact(d["rx_delta.json"],RX_SHA,"accepted RX delta"))
    if rx!=candidate.rx_review(old_values["bl31_load0.bin"],segs[0][1],binding["binding"]) or rx["unexpected_bytes"]!=0:
        raise ValueError("RX delta replay")
    if {n:v for n,v in d.items() if n.startswith("upstream/")}!={n:v for n,v in old.items() if n.startswith("upstream/")}:
        raise ValueError("vendor source drift")
    effective={n:v for n,v in old.items() if n.startswith("effective/")}
    effective["effective/"+candidate.native.PKG+"/m08_application_package.h"]=d["binding/m08_application_package.h"]
    if effective!={n:v for n,v in d.items() if n.startswith("effective/")}:
        raise ValueError("firmware overlay delta")
    if (m["owner_revision"]!=OWNER or m["frames"]!=1024 or m["commands"]!=27648 or
        m["capture_bytes"]!=pop.CAPTURE_BYTES or m["debugger_staging_bytes"]!=DDR_BYTES or
        m["runner_sha256"]!=RUNNER_SHA or m["binding_sha256"]!=candidate.BINDING_SHA or
        m["bitstream_sha256"]!=candidate.BIT_SHA or m["hardware_trace"] is not False or
        m["capture_trace"] is not False or m["clock"]!=pop.CLOCK or
        m["normal_abi"]!=packed.opt.NORMAL_ABI or m["transport"]!="PACKED_LIVE" or
        (m["reads_per_frame"],m["writes_per_frame"],m["axi_bytes_per_frame"])!=(194,27,56576) or
        m["uart_observation_ms"]!=native.OBSERVATION_MS or
        m["host_backstop_seconds"]!=recovery.HOST_BACKSTOP_SECONDS or m["inter_frame_cond_resched"] is not True or
        any(m.get(k) is not False for k in ("physical_release","boot_authorized","arm_authorized"))):
        raise ValueError("manifest scope")
    rows=m["payloads"]
    if len(rows)!=8 or {r["name"] for r in rows}!=set(candidate.pack.NAMES):
        raise ValueError("payload set")
    values={r["name"]:q.exact(d["payloads/"+r["name"]],r["sha256"],r["name"],r["bytes"]) for r in rows}
    if any(values[n]!=old_values[n] for n in values if n not in ("bl31_load0.bin","linux_Image.bin")):
        raise ValueError("retained payload change")
    if any(values["bl31_load%d.bin"%i]!=v for i,(_,v,_) in enumerate(segs)):
        raise ValueError("linked transport")
    dt=q.exact(d["bound_linux.dtb"],native.DT_SHA,"bound DT",46310)
    if values["linux.dtb"]!=dt+b"\0\0":
        raise ValueError("DT transport")
    for row in binding["binding"]["boot"]:
        v={"image":values["linux_Image.bin"],"dtb":dt,"initrd":values["initramfs.cpio"],"bl33":values["bl33_load0.bin"]}[row["name"]]
        q.exact(v,row["sha256"],"bound "+row["name"],row["bytes"])
    bit=q.exact(d[q.BIT],candidate.BIT_SHA,"accepted live bit",7797842)
    q.exact(values["linux_Image.bin"],candidate.ex.IMAGE_SHA,"accepted live Image",6160384)
    q.exact(d["accepted_"+candidate.ex.ARCHIVE],candidate.EXPORT_SHA,"accepted export",candidate.EXPORT_BYTES)
    for name,key in (("pmufw.elf","pmu"),("fsbl.elf","fsbl")):
        q.exact(values[name],binding["binding"]["outer_sha256"][key],name)
    if q.sha(bit)!=binding["binding"]["outer_sha256"]["bitstream"] or q.sha(d["m08_application_workload.h"])!=binding["binding"]["workload_header_sha256"]:
        raise ValueError("outer binding")
    q.exact(d["original_"+q.RUNNER],live.RUNNER_SHA,"original loader")
    runner,derived=candidate.derive(old,values,bit)
    if runner!=q.exact(d[q.RUNNER],RUNNER_SHA,"live loader") or derived!=rows:
        raise ValueError("loader replay")
    return d,m,values,reference


def prior_guard(base,baseline_raw,trace_on_raw):
    # Replay both trace-on consumed guards; also pin the consumed trace-off run.
    control=packed.physical_control(baseline_raw)
    previous=live.prior_guard(base,trace_on_raw)
    if previous!=control["original_consumed_attempt.json"]:
        raise ValueError("trace-on guard drift")
    guard=q.exact((base/live.ATTEMPT).read_bytes(),BASELINE_GUARD_SHA,"consumed trace-off guard")
    if guard!=control["attempt.json"]:
        raise ValueError("trace-off guard drift")
    return guard


def reserve(base,out,rev):
    record={"pack_sha256":PACK_SHA,"runner_sha256":RUNNER_SHA,"manifest_sha256":MANIFEST_SHA,
            "owner_revision":rev,"session":str(out),"operator_approved_cold_nps1":True,
            "frames":1024,"hardware_trace":False,"transport":"PACKED_LIVE","normal_abi":packed.opt.NORMAL_ABI}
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
            deadline=time.monotonic()+recovery.HOST_BACKSTOP_SECONDS
            while proc.poll() is None:
                if time.monotonic()>=deadline:raise RuntimeError("host session deadline; power off")
                host.capture(fd,serial,.05)
                if serial.tell()>native.previous.UART_LIMIT:raise RuntimeError("UART extent exceeded; power off")
                if terminal_open:terminal_open=host.drain_terminal(master,terminal,0)
            result["xsdb_exit_code"]=proc.returncode
            host.finish_terminal(master,terminal)
            deadline=time.monotonic()+.3
            while time.monotonic()<deadline:
                host.capture(fd,serial,max(0,min(.1,deadline-time.monotonic())))
            if proc.returncode!=0:raise RuntimeError("XSDB failed; see original log; power off")
            if serial.tell()>native.previous.UART_LIMIT:raise RuntimeError("UART extent exceeded; power off")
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
    trace_on=live.baseline_bytes(base)
    d,m,values,reference=validate(raw,rev,baseline,trace_on)
    guard=prior_guard(base,baseline,trace_on)
    uart=physical.uart_preflight(uart)
    session=out/"receipt";session.mkdir()
    result={"status":"INCOMPLETE_OR_FAILED","host_complete":False,"physical_ddr_verified":False,
        "arm_observed":None,"attempt_reserved":False,"physical_acceptance":False,
        "allocation_release_authorized":False}
    try:
        for n in (*candidate.INPUTS,SELF,TEST):q.write(session,"inputs/"+n,(q.ROOT/n).read_bytes())
        q.write(session,"owner_revision.txt",(rev+"\n").encode())
        q.write(session,"accepted_original_track_a_packed_live_pack.tar.gz",raw)
        q.write(session,"original_consumed_attempt.json",guard)
        q.write(session,"original_consumed_trace_on_attempt.json",(base/baseline_physical.ATTEMPT).read_bytes())
        q.write(session,"original_consumed_timeout_attempt.json",(base/baseline_physical.prior.ATTEMPT).read_bytes())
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
        checked=packed.review_capture(captured,reference)
        q.put_json(session,"uart_numeric_review.json",checked)
        clock=clock_evidence(uart_data)
        q.put_json(session,"clock_evidence.json",clock)
        scheduling=scheduling_evidence(uart_data)
        q.put_json(session,"scheduling_evidence.json",scheduling)
        result.update(arm_observed=True,frames=checked["frames"],
            capture_bytes=len(captured),commands=checked["commands"],
            verified_output_counts=checked["frames"]*10,clocksource=clock["clocksource"],
            reported_read_bursts=checked["reported_read_bursts"],reported_write_bursts=checked["reported_write_bursts"],
            reported_axi_bytes=checked["reported_axi_bytes"],transport="PACKED_LIVE",
            median_service_ns=checked["median_service_ns"],p95_service_ns=checked["p95_service_ns"],
            sum_service_ns=checked["sum_service_ns"],population_span_ns=checked["population_span_ns"],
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
    mode.add_argument("--run-packed-live-full1024",action="store_true")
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
            trace_on=live.baseline_bytes(base)
            d,m,values,reference=validate(archive.read_bytes(),q.current_revision(),baseline,trace_on)
            prior_guard(base,baseline,trace_on)
            if (base/ATTEMPT).exists():raise ValueError("packed-live attempt already consumed")
            with tempfile.TemporaryDirectory() as tmp:q.syntax_check(d[q.RUNNER],Path(tmp))
            print("NPS1_TRACK_A_FULL1024_PACKED_LIVE_EXACT_PACKAGE_OFFLINE_PASS")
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
