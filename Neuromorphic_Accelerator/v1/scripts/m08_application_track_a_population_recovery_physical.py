#!/usr/bin/env python3
"""One cold scheduled recovery full1024 Track A physical attempt, exact accepted native pack only."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
import tempfile

import m08_application_track_a_population_recovery_native as native
import m08_application_track_a_population_physical as prior
import m08_application_track_a_population_recovery_linux as recovery
import m08_application_track_a_population as pop
import m08_application_physical as physical
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
from m08_m085_boot_integration_review import find_archive

PACK_SHA="11a540e784def3ee5b63a5b457a8d8109455bbf590aeab4bf4edb1b06140bf25"
PACK_BYTES=93027862
OWNER="349e9c1c8add0f03953946c136b802d0dc9923cc"
MANIFEST_SHA="712868f0e4e760e4436d816495720bb74829df2fd3c9b118aee6329014a82217"
RUNNER_SHA="8f353c7cadc4c09477f700c912ecfbec5995768a6df6f3691ef826d664258b4b"
ELF_SHA="c7a5047431f8f6c1da826471f4fa43069db4a18202ce8559e5fcef348a3a5756"
INVENTORY_SHA="355fb909d68a666a39cd6e4c48d1af79a4083233b86c75308fa9ad4e657a58b0"
DDR_BYTES=native.DDR_BYTES
ATTEMPT="m08_application_track_a_full1024_scheduled_recovery_attempt_"+PACK_SHA+".json"
ARCHIVE="original_application_track_a_population_recovery_physical.tar.gz"
PREFIX="m08_application_track_a_population_recovery_physical_"
SELF="scripts/m08_application_track_a_population_recovery_physical.py"
TEST="tests/test_m08_application_track_a_population_recovery_physical.py"
SUCCESS="NPS1_TRACK_A_FULL1024_RECOVERY_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"


model=prior.model


def validate(raw,rev):
    d=q.records(q.exact(raw,PACK_SHA,"accepted scheduled recovery native package",PACK_BYTES))
    if len(d)!=173 or d["owner_revision.txt"].decode().strip()!=OWNER:
        raise ValueError("native package receipt")
    if {n[7:] for n in d if n.startswith("inputs/")}!=set(native.INPUTS):
        raise ValueError("native package source set")
    for n in native.INPUTS:
        v=d["inputs/"+n]
        if v!=q.git_bytes(OWNER,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("native package source drift "+n)
    for n in (SELF,TEST):
        if (q.ROOT/n).read_bytes()!=q.git_bytes(rev,n):raise ValueError("uncommitted launcher "+n)
    r=json.loads(d["result.json"])
    if (r["status"]!=native.PASS or r["manifest_sha256"]!=MANIFEST_SHA or r["runner_sha256"]!=RUNNER_SHA or
        r["bl31_sha256"]!=ELF_SHA or r["binding_sha256"]!=native.BINDING_SHA or
        r["linked_instruction_words"]!=10584 or
        any(r.get(k) is not True for k in ("bl31_built","loader_created","xsdb_smoke_pass")) or
        any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized",
                                "fsbl_rebuilt","pmu_rebuilt","bitstream_created","linux_rebuilt"))):
        raise ValueError("native package outcome")
    m=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"accepted manifest"))
    q.exact(d["payload_inventory.json"],INVENTORY_SHA,"accepted inventory")
    q.exact(d[q.RUNNER],RUNNER_SHA,"accepted loader")
    q.exact(d["original_"+q.RUNNER],prior.RUNNER_SHA,"original physical loader")
    q.exact(d["xsdb_smoke.log"],physical.SMOKE_SHA,"native XSDB smoke")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"accepted BL31",655240)
    binding=json.loads(d["binding/binding.json"])
    if binding["binding_sha256"]!=native.BINDING_SHA or q.sha(json.dumps(binding["binding"],sort_keys=True,separators=(",",":")).encode())!=native.BINDING_SHA:
        raise ValueError("binding identity")
    segs=native.check_linked(elf,binding["binding"])
    if native.native.old.code_words(elf,d["bl31_disassembly.txt"])!=10584:raise ValueError("linked instruction words")
    if (m["owner_revision"]!=OWNER or m["frames"]!=1024 or m["commands"]!=27648 or
        m["capture_bytes"]!=pop.CAPTURE_BYTES or m["debugger_staging_bytes"]!=DDR_BYTES or
        m["runner_sha256"]!=RUNNER_SHA or m["binding_sha256"]!=native.BINDING_SHA or
        m["hardware_trace"] is not True or m["capture_trace"] is not False or m["clock"]!=pop.CLOCK or
        m["uart_observation_ms"]!=native.OBSERVATION_MS or
        m["host_backstop_seconds"]!=recovery.HOST_BACKSTOP_SECONDS or m["inter_frame_cond_resched"] is not True or
        m["failed_original_sha256"]!=recovery.FAILURE_SHA or m["failed_guard_sha256"]!=recovery.FAILURE_GUARD_SHA or
        any(m.get(k) is not False for k in ("physical_release","boot_authorized","arm_authorized"))):
        raise ValueError("manifest scope")
    rows=m["payloads"]
    if len(rows)!=8 or {r["name"] for r in rows}!=set(native.pack.NAMES):raise ValueError("payload set")
    values={}
    for row in rows:
        n=row["name"]
        if row.get("address")!=native.pack.ADDR[n]:raise ValueError("payload address")
        values[n]=q.exact(d["payloads/"+n],row["sha256"],n,row["bytes"])
        if "address" in row and (row["address"]%4 or row["bytes"]%4):raise ValueError("staging alignment")
    if any(values["bl31_load%d.bin"%i]!=v for i,(_,v,_) in enumerate(segs)):
        raise ValueError("BL31 transport")
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows if "address" in r)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("staging ranges")
    dt=q.exact(d["bound_linux.dtb"],native.DT_SHA,"updated bound DT",46310)
    if values["linux.dtb"]!=dt+b"\0\0":raise ValueError("DT transport")
    for row in binding["binding"]["boot"]:
        n={"image":"linux_Image.bin","dtb":"linux.dtb","initrd":"initramfs.cpio","bl33":"bl33_load0.bin"}[row["name"]]
        v=dt if n=="linux.dtb" else values[n]
        q.exact(v,row["sha256"],"bound "+n,row["bytes"])
    q.exact(d[q.BIT],m["bitstream_sha256"],"retained bit",7797842)
    for name,key in (("pmufw.elf","pmu"),("fsbl.elf","fsbl")):
        q.exact(values[name],binding["binding"]["outer_sha256"][key],name)
    if q.sha(d[q.BIT])!=binding["binding"]["outer_sha256"]["bitstream"]:raise ValueError("outer bit binding")
    if q.sha(d["m08_application_workload.h"])!=binding["binding"]["workload_header_sha256"]:
        raise ValueError("bound workload identity")
    old_raw=q.exact(d["accepted_original_application_track_a_population_native.tar.gz"],prior.PACK_SHA,"prior native",prior.PACK_BYTES)
    q.exact(d["accepted_original_population_timeout.tar.gz"],recovery.FAILURE_SHA,"prior timeout",recovery.FAILURE_BYTES)
    q.exact(d["accepted_original_application_track_a_population_recovery_linux.tar.gz"],native.LINUX_SHA,"recovery Linux",native.LINUX_BYTES)
    old=q.records(old_raw)
    if native.instruction_words(d["bl31_disassembly.txt"])!=native.instruction_words(old["bl31_disassembly.txt"]):
        raise ValueError("BL31 instruction change")
    if any(values[n]!=old["payloads/"+n] for n in values if n not in ("bl31_load0.bin","linux_Image.bin")) or d[q.BIT]!=old[q.BIT]:
        raise ValueError("retained payload change")
    runner,derived=native.derive(old,json.loads(old["manifest.json"]),values)
    if runner!=d[q.RUNNER] or derived!=rows:raise ValueError("recovery loader replay")
    return d,m,values,model(d["m08_application_workload.h"],d["workload.json"])


def reserve(base,out,rev):
    record={"pack_sha256":PACK_SHA,"runner_sha256":RUNNER_SHA,"manifest_sha256":MANIFEST_SHA,
            "owner_revision":rev,"session":str(out),"operator_approved_cold_nps1":True,"frames":1024}
    path=base/ATTEMPT
    with path.open("x") as f:
        json.dump(record,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    return path.read_bytes()


capture=prior.capture
clock_evidence=prior.clock_evidence
check_staged=prior.check_staged


def scheduling_evidence(raw):
    text=raw.decode("ascii").replace("\r","")
    warnings=[line for line in text.splitlines() if re.search(
        r"(?i)\brcu\b.*(?:stall|starved)|(?:soft|hard) lockup|watchdog:.*lockup|rcu_(?:sched|preempt).*stall",line)]
    return {"rcu_or_lockup_warnings":warnings,"warning_count":len(warnings),
            "inter_frame_cond_resched":True,"physical_acceptance":False}


def prior_guard(base,d):
    guard=q.exact((base/prior.ATTEMPT).read_bytes(),recovery.FAILURE_GUARD_SHA,"original consumed guard")
    failed=q.records(d["accepted_original_population_timeout.tar.gz"])
    if guard!=failed["attempt.json"]:raise ValueError("original consumed guard mismatch")
    return guard


def settling_window(fd,log,max_bytes,seconds=2):
    """Capture a bounded window without discarding any bytes."""
    deadline=time.monotonic()+seconds
    total=0
    while time.monotonic()<deadline:
        total+=host.capture(fd,log,max(0,min(.1,deadline-time.monotonic())))
        if total>max_bytes:break
    return total


def recovery_quiet_preflight(fd,log):
    # Actual previous refusal captured 00 00. Allow at most that observed
    # NUL-only extent in the first full window, then require full silence.
    # This is not proof of the electrical origin or JTAG boot mode.
    n=settling_window(fd,log,2)
    log.flush()
    log.seek(0)
    if n>2 or log.read()!=b"\0"*n:
        raise RuntimeError("Unexpected prelaunch UART data; no XSDB launch")
    log.seek(0,os.SEEK_END)
    if settling_window(fd,log,0):
        raise RuntimeError("UART not quiet after settling; no XSDB launch")
    return n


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
    d,m,values,reference=validate(raw,rev)
    guard=prior_guard(base,d)
    uart=physical.uart_preflight(uart)
    session=out/"receipt";session.mkdir()
    result={"status":"INCOMPLETE_OR_FAILED","host_complete":False,"physical_ddr_verified":False,
        "arm_observed":None,"attempt_reserved":False,"physical_acceptance":False,
        "allocation_release_authorized":False}
    try:
        for n in (*native.INPUTS,SELF,TEST):q.write(session,"inputs/"+n,(q.ROOT/n).read_bytes())
        q.write(session,"owner_revision.txt",(rev+"\n").encode())
        q.write(session,"accepted_original_application_track_a_population_recovery_native.tar.gz",raw)
        q.write(session,"original_consumed_attempt.json",guard)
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
        checked=pop.review_capture(captured,reference)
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
    mode.add_argument("--run-recovery-full1024",action="store_true")
    mode.add_argument("--verify-only",action="store_true")
    p.add_argument("--approve-cold-nps1",action="store_true")
    p.add_argument("--out",type=Path)
    p.add_argument("--uart",type=Path,default=physical.UART_DEVICE)
    a=p.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,native.ARCHIVE,PACK_SHA)
        if a.verify_only:
            if a.approve_cold_nps1 or a.out is not None:raise ValueError("offline verification only")
            d,m,values,reference=validate(archive.read_bytes(),q.current_revision())
            prior_guard(base,d)
            if (base/ATTEMPT).exists():raise ValueError("recovery attempt already consumed")
            with tempfile.TemporaryDirectory() as tmp:q.syntax_check(d[q.RUNNER],Path(tmp))
            print("NPS1_TRACK_A_FULL1024_RECOVERY_EXACT_PACKAGE_OFFLINE_PASS")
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
