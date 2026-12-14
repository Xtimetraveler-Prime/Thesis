#!/usr/bin/env python3
"""Exact scaled cold pilot; default offline verify. No rebuild or warm retry."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile
import time

import m08_application_track_b_native_pack as pack
import m08_application_track_b_uart_review as review
import m08_application_control_phase2d2_physical as previous
import m08_application_physical as physical
from m08_m085_boot_integration_review import find_archive

q=pack.q
host=pack.host
PACK_SHA="c8f97b1057c23e60625d4e237dcd5105a6a54981f78b5c27e89432e3f335a4af"
PACK_REV="a13ac57cc6e8017eb92c94fc780078112163851d"
MANIFEST_SHA="37a49cacf6546076b875fcfef73e4bcb5761f8de88232738ce143ccd7e04dd4f"
RUNNER_SHA="cb9ba7338cb06155cf8ad23729bd5ebcc0df3558a2a5aaba366f12a179515c4b"
DT_SHA="cecf1b82a7c3861501cf8a74139ac270e2124e7f4e07e0a9f6193937536d1d7c"
PRIOR_SHA="ca269805dcfb4ca6d714ae9375549a2da80917fdb65048512603a46f5f77fd8e"
PRIOR_GUARD_SHA="3b824a00ffc901a18d1ea0aff556356e75e34eaaf2200950d21c8ebc8ef3ef5a"
ATTEMPT="m08_application_track_b_trace1_attempt_"+PACK_SHA+".json"
PREFIX="m08_track_b_trace1_physical_"
ARCHIVE="original_application_track_b_trace1_physical.tar.gz"
SUCCESS="M08_TRACK_B_TRACE1_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"
SELF="scripts/m08_application_track_b_physical.py"
TEST="tests/test_m08_application_track_b_physical.py"
REVIEW="scripts/m08_application_track_b_uart_review.py"
DDR_BYTES=9212588
HOST_BACKSTOP_SECONDS=600
UART_LIMIT=2*1024*1024
XSDB_PATH=physical.XSDB_PATH
recovery_quiet_preflight=previous.recovery_quiet_preflight
INPUTS=tuple(dict.fromkeys((*pack.INPUTS,SELF,TEST,REVIEW,physical.SELF,previous.SELF)))


def verify_smoke_log(raw):
    """Only terminal framing may differ; the pinned archive remains immutable."""
    marker=b"M085_XSDB_TERMINAL_SMOKE_PASS"
    done=b"Offline XSDB terminal smoke PASS; no board connection attempted."
    # PTY line endings and blank lines, SGR, and common terminal mode
    # toggles. Allow these only between/around complete literal messages,
    # never inside them. Unknown bytes and extra printable text fail closed.
    fmt=rb"(?:[ \t\r\n]|\x1b\[(?:[0-9;]*m|\?(?:1|7|25|1034|2004)[hl])|\x1b[=>])*"
    if len(raw)>4096 or not re.fullmatch(fmt+re.escape(marker)+fmt+rb"[\r\n]"+fmt+re.escape(done)+fmt,raw):
        raise ValueError("offline XSDB smoke: unexpected archived bytes "+repr(raw[:512]))


def validate(base,raw,rev):
    d=q.records(q.exact(raw,PACK_SHA,"exact scaled offline pack"))
    if d["owner_revision.txt"].decode().strip()!=PACK_REV:
        raise ValueError("pack revision")
    pack.source_identity(d,pack.INPUTS,PACK_REV,rev)
    m=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"scaled manifest"))
    r=json.loads(d["result.json"])
    if r!=dict(status=pack.PASS,physical_release=False,board_access=False,
               boot_authorized=False,arm_authorized=False,xsdb_smoke_pass=True,
               xsdb_path=XSDB_PATH,runner_sha256=RUNNER_SHA,manifest_sha256=MANIFEST_SHA):
        raise ValueError("pack result scope")
    verify_smoke_log(d["xsdb_smoke.log"])
    with tempfile.TemporaryDirectory() as tmp:
        nd,values,inv,protected=pack.native_records(d["accepted_original_track_b_tfa_native.tar.gz"],Path(tmp),rev)
    route_raw=find_archive(base,pack.clock.ex.route.ARCHIVE,pack.clock.ex.ROUTE_SHA).read_bytes()
    linux_raw=find_archive(base,pack.clock.ex.route.l.ARCHIVE,pack.clock.ex.route.LINUX_SHA).read_bytes()
    cr=pack.clock_records(d["accepted_original_track_b_clock_review.tar.gz"],route_raw,linux_raw,rev)
    if json.loads(d["clock_disposition.json"])!=dict(clock_original_sha256=pack.CLOCK_SHA,
        route_sha256=pack.clock.ex.ROUTE_SHA,reported_timing_coverage_accepted=True,
        check_timing_counts=cr["check_timing_counts"],cdc_full_coverage_proven=False,physical_authorized=False):
        raise ValueError("clock disposition")
    old=find_archive(base,"original_test4_full_native_pack.tar.gz",pack.previous.PACK_SHA).read_bytes()
    original,rows=pack.prior_loader(old)
    runner,new=pack.derive(original,rows,values)
    if original!=d["original_"+q.RUNNER] or runner!=q.exact(d[q.RUNNER],RUNNER_SHA,"scaled loader"):
        raise ValueError("loader derivation")
    parts=runner.split(b"if {[catch {m085_run} reason options]} {")
    if (len(parts)!=2 or d["definitions_only.tcl"]!=parts[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n'
        or d["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or d["tcl_syntax_stderr.txt"]):
        raise ValueError("Tcl proof")
    if (m["payloads"]!=new or m["profile"]!="NPS1_TRACK_B_TRACE1_COLD_PILOT_OFFLINE_ONLY" or
        m["owner_revision"]!=PACK_REV or m["runner_sha256"]!=RUNNER_SHA or
        m["native_sha256"]!=pack.NATIVE_SHA or m["binding_sha256"]!=pack.native.BINDING_SHA or
        m["clock_original_sha256"]!=pack.CLOCK_SHA or m["bitstream_sha256"]!=q.sha(values["nps1_application.bit"]) or
        (m["hidden"],m["lanes"],m["trace"],m["frames"],m["window_bytes"],m["normal_abi"])!=(1000,8,True,1,97536,65536) or
        (m["capture_bytes"],m["capture_lines"],m["debugger_staging_bytes"],m["commands"],m["exchanges_per_live"],m["uart_timeout_ms"])!=(315204,4926,9212586,27,96,180000) or
        any(m.get(k) is not False for k in ("physical_release","boot_authorized","arm_authorized"))):
        raise ValueError("scaled manifest scope")
    if d[q.BIT]!=values["nps1_application.bit"] or d["bl31.elf"]!=values["bl31.elf"] or any(d["payloads/"+n]!=values[k] for n,k in pack.NAMES.items()):
        raise ValueError("pack payload drift")
    for n in ("workload.json","m08_application_workload.h"):
        if d[n]!=protected[n]:raise ValueError("workload drift")
    header=q.exact(d["m08_application_workload.h"],review.HEADER_SHA,"scaled original header")
    a,b,pixels=review.inputs(header)
    if q.sha(pixels)!=review.PIXELS_SHA:raise ValueError("original pixels")
    return d,m


def transport(d,m):
    dt=q.exact(d["payloads/linux.dtb"],DT_SHA,"bound DT",46310)
    if struct.unpack_from(">II",dt)!=(0xd00dfeed,46310):raise ValueError("FDT totalsize")
    padded=dt+b"\0\0"
    original=q.exact(d[q.RUNNER],RUNNER_SHA,"offline scaled runner")
    anchor=("linux.dtb 46310 "+DT_SHA).encode()
    if original.count(anchor)!=1:raise ValueError("DT transport anchor")
    runner=original.replace(anchor,("linux.dtb 46312 "+q.sha(padded)).encode(),1)
    rows=[];values={}
    for row in m["payloads"]:
        r=dict(row);n=r["name"];v=padded if n=="linux.dtb" else d["payloads/"+n]
        r.update(bytes=len(v),sha256=q.sha(v))
        if r.get("address")!=pack.ADDR[n] or ("address" in r and (r["address"]%4 or len(v)%4)):
            raise ValueError("unaligned transport")
        rows.append(r);values[n]=v
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows if "address" in r)
    if len(rows)!=8 or set(values)!=set(pack.NAMES) or len(spans)!=6 or sum(z-a for a,z in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("transport extent")
    return runner,values,dict(original_manifest_sha256=MANIFEST_SHA,runner_sha256=q.sha(runner),
        payloads=rows,debugger_staging_bytes=DDR_BYTES,dt_bound_bytes=46310,dt_bound_sha256=DT_SHA,
        dt_transport_padding_bytes=2,physical_acceptance=False,allocation_release_authorized=False)


def guards(base,rev):
    baseline=previous.baseline_bytes(base,rev)
    raw=find_archive(base,previous.candidate.ARCHIVE,previous.PACK_SHA).read_bytes()
    d,m,values,_=previous.validate(raw,rev,baseline)
    phys=q.records(q.exact(find_archive(base,previous.ARCHIVE,PRIOR_SHA).read_bytes(),PRIOR_SHA,"ninth physical original",84539483))
    retained=dict(baseline[-1])
    if len(retained)!=8 or any(phys.get(n)!=v for n,v in retained.items()):
        raise ValueError("eight historical guard drift")
    g=q.exact((base/previous.ATTEMPT).read_bytes(),PRIOR_GUARD_SHA,"ninth guard")
    if ((base/previous.ATTEMPT).is_symlink() or phys["attempt.json"]!=g or phys["accepted_"+previous.candidate.ARCHIVE]!=raw or
        phys["manifest.json"]!=d["manifest.json"] or phys[q.RUNNER]!=d[q.RUNNER] or phys["verified_bundle/"+q.BIT]!=d[q.BIT] or
        any(phys["verified_bundle/payloads/"+n]!=v for n,v in values.items())):
        raise ValueError("ninth physical identity")
    for row in m["payloads"]:
        if "address" in row and phys["ddr_readbacks/"+row["name"]]!=values[row["name"]]:
            raise ValueError("ninth staged readback")
    if json.loads(phys["application_session_result.json"])["status"]!=previous.SUCCESS:
        raise ValueError("ninth terminal")
    retained["consumed_phase2d2_attempt.json"]=g
    return retained


def preflight(base,archive,rev):
    for n in INPUTS:
        if (q.ROOT/n).read_bytes()!=q.git_bytes(rev,n):raise ValueError("uncommitted input "+n)
    d,m=validate(base,archive.read_bytes(),rev)
    runner,values,tm=transport(d,m)
    prior=guards(base,rev)
    if (base/ATTEMPT).exists() or (base/ATTEMPT).is_symlink():raise ValueError("attempt already consumed")
    return d,m,runner,values,tm,prior


def reserve(base,out,rev,tm):
    record=dict(pack_sha256=PACK_SHA,runner_sha256=tm["runner_sha256"],manifest_sha256=MANIFEST_SHA,
        owner_revision=rev,session=str(out),operator_approved_cold_nps1=True,frames=1,hardware_trace=True)
    with (base/ATTEMPT).open("x") as f:
        json.dump(record,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    return (base/ATTEMPT).read_bytes()


def check_staged(session,values,tm):
    for n in ("before","observed","after"):
        if (session/("stage_"+n+".bin")).read_bytes()!=physical.STAGE:raise ValueError("M08W staging "+n)
    directory=session/"ddr_readbacks"
    rows=[r for r in tm["payloads"] if "address" in r]
    if {p.name for p in directory.iterdir()}!={r["name"] for r in rows}:raise ValueError("DDR readback set")
    for r in rows:
        if (directory/r["name"]).read_bytes()!=values[r["name"]]:raise ValueError("DDR readback "+r["name"])
    dt=(directory/"linux.dtb").read_bytes()
    if q.sha(dt[:46310])!=DT_SHA or dt[46310:]!=b"\0\0":raise ValueError("bound DT readback")
    return True


def timer_evidence(raw):
    text=raw.decode("ascii").replace("\r","")
    owner=text.index("M08_APPLICATION_OWNER terminal rc=0 frames=1 capture=1 retained=1")
    switches=list(re.finditer(r"clocksource: Switched to clocksource (\S+)",text))
    timers=list(re.finditer(r"arch_timer: cp15 timer\(s\) running at ([0-9.]+)MHz \(phys\)\.",text))
    if len(switches)!=1 or switches[0][1]!="arch_sys_counter" or len(timers)!=1 or timers[0][1]!="99.99" or not timers[0].start()<switches[0].start()<owner:
        raise ValueError("physical timer evidence")
    return dict(clocksource="arch_sys_counter",reported_timer_mhz="99.99",scope="kernel raw monotonic ns")


def run_host(session,uart,before_launch,tm):
    """Application-only host; use unchanged shared UART and PTY primitives."""
    result={"status":"INCOMPLETE_OR_FAILED","xsdb_started":False,
        "xsdb_exit_code":None,"arm_enabled":False,"physical_release":False,
        "pack_sha256":PACK_SHA,"runner_sha256":tm["runner_sha256"],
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
            deadline=time.monotonic()+HOST_BACKSTOP_SECONDS
            while proc.poll() is None:
                if time.monotonic()>=deadline:raise RuntimeError("host session deadline; power off")
                host.capture(fd,serial,.05)
                if serial.tell()>UART_LIMIT:raise RuntimeError("UART extent exceeded; power off")
                if terminal_open:terminal_open=host.drain_terminal(master,terminal,0)
            result["xsdb_exit_code"]=proc.returncode
            host.finish_terminal(master,terminal)
            deadline=time.monotonic()+.3
            while time.monotonic()<deadline:
                host.capture(fd,serial,max(0,min(.1,deadline-time.monotonic())))
            if proc.returncode!=0:raise RuntimeError("XSDB failed; see original log; power off")
            if serial.tell()>UART_LIMIT:raise RuntimeError("UART extent exceeded; power off")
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



def execute(base,out,archive,uart,prepared):
    rev=q.current_revision()
    d,m,runner,values,tm,prior=prepared
    uart=physical.uart_preflight(uart)
    session=out/"receipt";session.mkdir()
    result=dict(status="INCOMPLETE_OR_FAILED",host_complete=False,physical_ddr_verified=False,
        arm_observed=None,attempt_reserved=False,physical_acceptance=False,allocation_release_authorized=False)
    try:
        for n in INPUTS:q.write(session,"inputs/"+n,(q.ROOT/n).read_bytes())
        q.write(session,"owner_revision.txt",(rev+"\n").encode())
        q.write(session,"accepted_"+pack.ARCHIVE,archive.read_bytes())
        for n,v in prior.items():q.write(session,n,v)
        q.write(session,"manifest.json",d["manifest.json"])
        q.put_json(session,"transport_manifest.json",tm)
        q.write(session,"original_"+q.RUNNER,d[q.RUNNER])
        q.write(session,q.RUNNER,runner)
        q.syntax_check(runner,session)
        q.write(session,"bound_linux.dtb",d["payloads/linux.dtb"])
        q.write(session,"verified_bundle/"+q.BIT,d[q.BIT])
        for n,v in values.items():q.write(session,"verified_bundle/payloads/"+n,v)
        def before_launch():
            attempt=reserve(base,out,rev,tm)
            result["attempt_reserved"]=True
            q.write(session,"attempt.json",attempt)
        rc=run_host(session,uart,before_launch,tm)
        if (session/"uart.log").is_file():
            raw=(session/"uart.log").read_bytes()
            if b"NPS1 op=3 rc=0 state=3 " in raw:result["arm_observed"]=True
        if rc:raise ValueError("host incomplete; preserve evidence")
        result["host_complete"]=True
        check_staged(session,values,tm)
        result["physical_ddr_verified"]=True
        captured=review.capture(raw)
        q.write(session,"inference_capture.bin",captured)
        print("Capture complete. Power off now; CPU-only numerical review.",flush=True)
        checked,_=review.review(raw,d["m08_application_workload.h"],d["workload.json"])
        q.put_json(session,"uart_numeric_review.json",checked)
        q.put_json(session,"clock_evidence.json",timer_evidence(raw))
        sched=previous.scheduling_evidence(raw)
        q.put_json(session,"scheduling_evidence.json",sched)
        if sched["warning_count"]:raise ValueError("RCU/lockup warnings")
        result.update(status=SUCCESS,arm_observed=True,frames=1,trace_rows=checked["trace_rows"],
            trace_fields=checked["trace_fields"],service_ns=checked["service_ns"],prediction=checked["prediction"],
            counts=checked["counts"],commands=checked["commands"],capture_bytes=len(captured))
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
    mode.add_argument("--verify-only",action="store_true")
    mode.add_argument("--run-trace1",action="store_true")
    p.add_argument("--approve-cold-nps1",action="store_true")
    p.add_argument("--out",type=Path)
    p.add_argument("--uart",type=Path,default=physical.UART_DEVICE)
    a=p.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,pack.ARCHIVE,PACK_SHA)
        if a.verify_only and (a.approve_cold_nps1 or a.out is not None):raise ValueError("offline only")
        if not a.verify_only and (not a.approve_cold_nps1 or a.out is None):raise ValueError("explicit cold approval and output required")
        prepared=preflight(base,archive,q.current_revision())
        _,_,runner,_,tm,prior=prepared
        with tempfile.TemporaryDirectory() as tmp:q.syntax_check(runner,Path(tmp))
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=XSDB_PATH:raise ValueError("source exact reviewed XSDB")
        for tool in ("tclsh","sha256sum","cmp","fuser"):
            if not shutil.which(tool):raise ValueError("missing "+tool)
        if host.check_xsdb()!=0:raise ValueError("offline XSDB terminal smoke")
        if a.verify_only:
            print(json.dumps(dict(status="M08_TRACK_B_TRACE1_EXACT_PACKAGE_OFFLINE_PASS",pack_sha256=PACK_SHA,
                transport=tm,prior_guards={n:q.sha(v) for n,v in prior.items()},host_backstop_seconds=HOST_BACKSTOP_SECONDS,
                uart_limit=UART_LIMIT,attempt_consumed=False,board_access=False,physical_authorized=False),indent=2))
            return 0
        out=a.out.resolve(strict=True)
        if a.out.is_symlink() or out.parent!=base or not out.name.startswith(PREFIX) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh physical output required")
        return execute(base,out,archive,a.uart,prepared)
    except (Exception,KeyboardInterrupt) as exc:
        print("Track B gate refused:",exc,file=sys.stderr)
        print("Power off the KV260; do not retry automatically.",file=sys.stderr)
        return 1


if __name__=="__main__":raise SystemExit(main())
