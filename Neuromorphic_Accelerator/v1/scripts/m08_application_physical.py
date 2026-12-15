#!/usr/bin/env python3
"""One supervised cold NPS1 Track A pilot, exact reviewed package only.

No builds, flash, warm retry, allocation release, or post-release debugger.
The operator must power off after success/failure. Original offline pack
is immutable; only the DT transport copy is zero-padded to a word boundary.
"""
import argparse
import json
import os
import time
from pathlib import Path
import shutil
import stat
import struct
import sys

import m08_application_native_pack as pack
import m08_application_uart_review as review
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
from m08_m085_boot_integration_review import find_archive

PACK_SHA="4728f027de3d5e03729c35b3e0eb75029b8076c3692c77d269d69e1f35bf506d"
PACK_BYTES=20748254
PACK_REV="576a507dd740ba73b75b7f27fc048101cffb73cb"
MANIFEST_SHA="349038dcf96b5589f754326225f7a14e4f7afdfd79e8e7d0362eb1c977796b33"
RUNNER_SHA="f629173a5187aff10e134c6d70325a0c9504210d34a2379c87ffee722892c3ab"
TRANSPORT_RUNNER_SHA="70139365ccb8c508bbc89c4cf8234bea2f35a6eae85d39acf18ac2d6321e04d1"
DT_SHA="2b71d813f292e9d5e779c6831b1ddf6a264cc1c23a3f8c7c1e68e318a242327e"
PADDED_SHA="539c7a50f4c5f0248a15f60e6f147007578c636c7959b06c3b1cd026b5b17c10"
SMOKE_SHA="8c64a26c1699a2ea7dfef401a9ad1c34cc40056d88e543ea0ea541f714bea272"
XSDB_PATH="/home/dna/Vivado/2025.2/Vivado/bin/xsdb"
ATTEMPT="m08_application_physical_attempt_"+PACK_SHA+".json"
RECOVERY_ATTEMPT="m08_application_prelaunch_recovery_"+PACK_SHA+".json"
NUL_ATTEMPT="m08_application_uart_nul_recovery_"+PACK_SHA+".json"
NUL_SESSION="m08_application_physical_s2vYxm7W"
NUL_ARCHIVE_SHA="2f24e10e38959b22f5509fba389a53242b9c540cec2b0ef7460471857e33e115"
NUL_ARCHIVE_BYTES=47185046
NUL_REV="11c6764f7f7a1b3e38779b7ce0338d18ad850cdd"
FIRST_ARCHIVE_SHA="551b000d967544ed0a1c1fe695d3748452a4a364c247b42f2b698801b1eb820e"
NUL_GUARD_SHA="d277e7dd1912d24235e72b38bbf65141682ced9c0e934cba6382fbc22c997fd4"
FIRST_GUARD_SHA="57fe85d2b491094dc69928b8a0166e0db1e74b89fc81304caec3fd99f4828095"
PRIOR_SESSION="m08_application_physical_1OaebMJL"
PRIOR_LAUNCHER_REV="b73aadaab9d62d2f669f5ef39c82325587e7825f"
UART_DEVICE=Path("/dev/ttyUSB1")
UART_BY_ID=Path("/dev/serial/by-id/usb-Xilinx_ML_Carrier_Card_XFL1RK5M5ILQ-if01-port0")
DIR_PREFIX="m08_application_physical_"
ARCHIVE="original_application_physical.tar.gz"
SELF="scripts/m08_application_physical.py"
TEST="tests/test_m08_application_physical.py"
SUCCESS="NPS1_TRACK_A_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"
STAGE=struct.pack("<34I",0x5738304d,1,0x08000000,0,16,0,*([0]*28))


def validate(raw,rev):
    d=q.records(q.exact(raw,PACK_SHA,"independently accepted NPS1 offline package",PACK_BYTES))
    if len(d)!=87 or d["owner_revision.txt"].decode().strip()!=PACK_REV:
        raise ValueError("package ledger/revision")
    names={n[7:] for n in d if n.startswith("inputs/")}
    if len(names)!=65 or names!=set(pack.INPUTS):raise ValueError("package source set")
    for n in names:
        v=d["inputs/"+n]
        if v!=q.git_bytes(PACK_REV,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("package source drift "+n)
    for n in (SELF,TEST):
        if (q.ROOT/n).read_bytes()!=q.git_bytes(rev,n):
            raise ValueError("uncommitted launcher input "+n)
    m=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"reviewed manifest"))
    result=json.loads(d["result.json"])
    if (result["status"]!=pack.PASS or result["xsdb_smoke_pass"] is not True or
        result["xsdb_path"]!=XSDB_PATH or result["manifest_sha256"]!=MANIFEST_SHA or
        result["runner_sha256"]!=RUNNER_SHA or
        any(result.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized")) or
        m["owner_revision"]!=PACK_REV or m["runner_sha256"]!=RUNNER_SHA or
        m["native_sha256"]!=pack.NATIVE_SHA or m["binding_sha256"]!=pack.native.BINDING_SHA or
        m["bl31_sha256"]!=pack.ELF_SHA or m["debugger_staging_bytes"]!=5477018 or
        m["capture_bytes"]!=review.CAPTURE_BYTES or m["commands"]!=27 or
        m["contains_conditional_arm"] is not True or
        any(m.get(k) is not False for k in ("physical_release","boot_authorized","arm_authorized"))):
        raise ValueError("offline package identity/scope")
    q.exact(d["xsdb_smoke.log"],SMOKE_SHA,"original native XSDB smoke",104)
    q.exact(d["accepted_original_application_tfa_native.tar.gz"],pack.NATIVE_SHA,"native original",17667393)
    q.exact(d["bl31.elf"],pack.ELF_SHA,"native BL31",655192)
    q.exact(d[q.BIT],m["bitstream_sha256"],"accepted application bit",7797842)
    q.exact(d["original_"+q.RUNNER],pack.previous.RUNNER_SHA,"historical loader")
    runner=q.exact(d[q.RUNNER],RUNNER_SHA,"accepted NPS1 offline loader")
    parts=runner.split(b"if {[catch {m085_run} reason options]} {")
    if (len(parts)!=2 or d["definitions_only.tcl"]!=parts[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n' or
        d["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or d["tcl_syntax_stderr.txt"]):
        raise ValueError("offline Tcl proof")
    rows=m["payloads"]
    if len(rows)!=8 or {r["name"] for r in rows}!=set(pack.NAMES):
        raise ValueError("payload set")
    for row in rows:
        name=row["name"]
        if row.get("address")!=pack.ADDR[name]:raise ValueError("payload address")
        q.exact(d["payloads/"+name],row["sha256"],name,row["bytes"])
    # Check reference input eligibility locally before consuming an attempt;
    # compute no expected output and stage no reference bytes.
    w=json.loads(d["workload.json"])
    a,b,pixels=review.inputs(q.exact(d["m08_application_workload.h"],review.HEADER_SHA,"original workload"))
    if w["header_sha256"]!=review.HEADER_SHA or w["selected_pixels_sha256"]!=review.PIXELS_SHA or q.sha(pixels)!=review.PIXELS_SHA:
        raise ValueError("workload identity")
    return d,m


def transport(d,m):
    """Exact two zero bytes AFTER the FDT totalsize; never change bound DT."""
    dt=q.exact(d["payloads/linux.dtb"],DT_SHA,"measured DT",46310)
    if struct.unpack_from(">II",dt)!=(0xd00dfeed,46310):
        raise ValueError("FDT totalsize")
    padded=q.exact(dt+b"\0\0",PADDED_SHA,"word-aligned DT transport",46312)
    runner=q.exact(d[q.RUNNER],RUNNER_SHA,"offline runner")
    old=("linux.dtb 46310 "+DT_SHA).encode()
    new=("linux.dtb 46312 "+PADDED_SHA).encode()
    if runner.count(old)!=1:raise ValueError("DT transport anchor")
    runner=q.exact(runner.replace(old,new,1),TRANSPORT_RUNNER_SHA,"reviewed aligned loader")
    rows=[];values={}
    for row in m["payloads"]:
        r=dict(row);n=r["name"]
        v=padded if n=="linux.dtb" else d["payloads/"+n]
        r.update(bytes=len(v),sha256=q.sha(v))
        if "address" in r and (r["address"]%4 or len(v)%4):
            raise ValueError("unaligned transport")
        rows.append(r);values[n]=v
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows if "address" in r)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=5477020 or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("transport range")
    return runner,values,{"original_manifest_sha256":MANIFEST_SHA,"runner_sha256":TRANSPORT_RUNNER_SHA,
        "payloads":rows,"debugger_staging_bytes":5477020,"dt_bound_bytes":46310,
        "dt_bound_sha256":DT_SHA,"dt_transport_padding_bytes":2,
        "physical_acceptance":False,"allocation_release_authorized":False}


def uart_preflight(path):
    # Resolve the intended carrier/interface, not just any ttyUSB number.
    # This is stat/fuser only; the shared host still acquires exclusive UART.
    device=path.resolve(strict=True)
    if device!=UART_BY_ID.resolve(strict=True) or not stat.S_ISCHR(device.stat().st_mode):
        raise ValueError("UART must match the previously verified KV260 interface 01")
    host.require_users(device,set())
    return device


def no_launch_receipt(records,guard,prior,d,m):
    """Admit only the reported /ttyUSB1 ENOENT before UART open/XSDB start.

    No generic failed-run exception: require exact historical source,
    prepared bundle, original guard, exact terminal records and no extra
    files (including even empty UART/XSDB logs or DDR/stage evidence).
    """
    rev=records["owner_revision.txt"].decode("ascii").strip()
    expected_guard={"pack_sha256":PACK_SHA,"runner_sha256":TRANSPORT_RUNNER_SHA,
                    "owner_revision":rev,"session":str(prior),"operator_approved_cold_nps1":True}
    if records["attempt.json"]!=guard or json.loads(guard)!=expected_guard:
        raise ValueError("original attempt guard mismatch")
    expected_host={"status":"INCOMPLETE_OR_FAILED","xsdb_started":False,"xsdb_exit_code":None,
        "arm_enabled":False,"physical_release":False,"pack_sha256":PACK_SHA,
        "runner_sha256":TRANSPORT_RUNNER_SHA,"manifest_sha256":MANIFEST_SHA,
        "debugger_staging_bytes":5477020,"cold_nps1_operator_approved":True,
        "allocation_release_authorized":False,
        "error":"[Errno 2] No such file or directory: '/ttyUSB1'"}
    expected_result={"status":"INCOMPLETE_OR_FAILED","host_complete":False,
        "physical_ddr_verified":False,"arm_observed":None,"attempt_reserved":True,
        "physical_acceptance":False,"allocation_release_authorized":False,
        "error":"host incomplete or failed; preserve original evidence"}
    if (json.loads(records["host_session_result.json"])!=expected_host or
        json.loads(records["application_session_result.json"])!=expected_result):
        raise ValueError("not exact prelaunch missing-path refusal")
    runner,values,tm=transport(d,m)
    expected={"owner_revision.txt":(rev+"\n").encode(),"attempt.json":guard,
        "host_session_result.json":records["host_session_result.json"],
        "application_session_result.json":records["application_session_result.json"],
        "manifest.json":d["manifest.json"],
        "transport_manifest.json":(json.dumps(tm,indent=2)+"\n").encode(),
        "original_"+q.RUNNER:d[q.RUNNER],q.RUNNER:runner,
        "definitions_only.tcl":runner.split(b"if {[catch {m085_run} reason options]} {")[0]+
            b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n',
        "tcl_syntax_stdout.txt":b"M085_QUALIFIED_TCL_SYNTAX_PASS\n","tcl_syntax_stderr.txt":b"",
        "bound_linux.dtb":d["payloads/linux.dtb"],
        "verified_bundle/"+q.BIT:d[q.BIT]}
    expected.update({"verified_bundle/payloads/"+n:v for n,v in values.items()})
    original=q.exact(records["accepted_original_application_native_pack.tar.gz"],PACK_SHA,"first attempt package",PACK_BYTES)
    expected["accepted_original_application_native_pack.tar.gz"]=original
    for n in (*pack.INPUTS,SELF,TEST):
        old=q.git_bytes(PRIOR_LAUNCHER_REV,n)
        if q.git_bytes(rev,n)!=old:raise ValueError("first attempt source drift "+n)
        expected["inputs/"+n]=old
    if records!=expected:raise ValueError("first attempt receipt set/bytes differ; recovery refused")
    return rev


def recovery_evidence(base,d,m):
    prior=base/PRIOR_SESSION
    archive=prior/ARCHIVE
    guard=base/ATTEMPT
    if (not prior.is_dir() or prior.is_symlink() or not archive.is_file() or archive.is_symlink() or
        not guard.is_file() or guard.is_symlink()):
        raise ValueError("original failed session/archive/guard required")
    raw=archive.read_bytes()
    records=q.records(raw)
    rev=no_launch_receipt(records,guard.read_bytes(),prior,d,m)
    return raw,{"prior_session":str(prior),"prior_owner_revision":rev,
        "prior_archive_sha256":q.sha(raw),"prior_attempt_sha256":q.sha(records["attempt.json"]),
        "classification":"EXACT_PRELAUNCH_UART_PATH_ENOENT_NO_XSDB",
        "independent_physical_acceptance":False}


def nul_recovery_evidence(base):
    """Only the independently reviewed second archive and both original guards."""
    prior=base/NUL_SESSION
    path=prior/ARCHIVE
    for p in (prior,path,base/ATTEMPT,base/RECOVERY_ATTEMPT):
        if p.is_symlink():raise ValueError("unexpected symlink in prior evidence")
    raw=q.exact(path.read_bytes(),NUL_ARCHIVE_SHA,"second original prelaunch refusal",NUL_ARCHIVE_BYTES)
    d=q.records(raw)
    if len(d)!=93 or d["owner_revision.txt"].decode().strip()!=NUL_REV:
        raise ValueError("second original receipt identity")
    first=q.records(q.exact(d["original_prelaunch_failure.tar.gz"],FIRST_ARCHIVE_SHA,"first original refusal",23599765))
    first_guard=q.exact((base/ATTEMPT).read_bytes(),FIRST_GUARD_SHA,"first original guard")
    second_guard=q.exact((base/RECOVERY_ATTEMPT).read_bytes(),NUL_GUARD_SHA,"second original guard")
    if (first["attempt.json"]!=first_guard or d["attempt.json"]!=second_guard or
        json.loads(first_guard)["session"]!=str(base/PRIOR_SESSION) or
        json.loads(second_guard)["session"]!=str(prior)):
        raise ValueError("prior guards differ from original receipts")
    h=json.loads(d["host_session_result.json"])
    if (h.get("xsdb_started") is not False or h.get("xsdb_exit_code") is not None or
        h.get("exclusive_uart") is not True or h.get("uart_device")!=str(UART_DEVICE) or
        h.get("uart_bytes")!=1 or h.get("physical_release") is not False or
        h.get("error")!="Unexpected prelaunch UART bytes; retained without truncation; no XSDB launch" or
        d["uart.log"]!=b"\0" or d["xsdb.log"] or
        any(n.startswith(("stage_","ddr_readbacks/")) or n=="xsdb_exit_code.txt" for n in d)):
        raise ValueError("not exact one-NUL no-launch evidence")
    return raw,{"prior_archive_sha256":NUL_ARCHIVE_SHA,"prior_attempt_sha256":NUL_GUARD_SHA,
        "first_archive_sha256":FIRST_ARCHIVE_SHA,"first_attempt_sha256":FIRST_GUARD_SHA,
        "prior_owner_revision":NUL_REV,"classification":"EXACT_SINGLE_NUL_PRELAUNCH_NO_XSDB",
        "independent_physical_acceptance":False}


def reserve_nul(base,out,rev,metadata):
    path=base/NUL_ATTEMPT
    record={"pack_sha256":PACK_SHA,"runner_sha256":TRANSPORT_RUNNER_SHA,
        "owner_revision":rev,"session":str(out),"operator_approved_cold_nps1":True,
        "uart_nul_recovery":metadata}
    with path.open("x") as f:
        json.dump(record,f,indent=2)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    return path.read_bytes()


def prelaunch_window(fd,log,seconds=2):
    """Retain raw bytes in a separate prelaunch file, bounded time/size."""
    deadline=time.monotonic()+seconds
    total=0
    while time.monotonic()<deadline:
        total+=host.capture(fd,log,max(0,min(.1,deadline-time.monotonic())))
        if total>1:break
    return total


def nul_quiet_preflight(fd,log):
    # Only a single isolated NUL is tolerated, never boot text, repeated NUL,
    # or ongoing activity. Require a full additional quiet window in all
    # cases. Keep prelaunch bytes distinct from the fresh boot transcript.
    n=prelaunch_window(fd,log)
    log.flush()
    log.seek(0)
    if n>1 or log.read() not in (b"",b"\0"):
        raise RuntimeError("Unexpected prelaunch UART data; no XSDB launch")
    log.seek(0,os.SEEK_END)
    if prelaunch_window(fd,log):
        raise RuntimeError("UART not quiet after settling; no XSDB launch")
    return n


def run_nul_host(session,uart,before_launch):
    """Application-only host; use unchanged shared UART and PTY primitives."""
    result={"status":"INCOMPLETE_OR_FAILED","xsdb_started":False,
        "xsdb_exit_code":None,"arm_enabled":False,"physical_release":False,
        "pack_sha256":PACK_SHA,"runner_sha256":TRANSPORT_RUNNER_SHA,
        "manifest_sha256":MANIFEST_SHA,"debugger_staging_bytes":5477020,
        "cold_nps1_operator_approved":True,"allocation_release_authorized":False}
    proc=None;master=None
    try:
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=XSDB_PATH:
            raise ValueError("source exact reviewed Vivado 2025.2 XSDB")
        with host.exclusive_uart(uart) as fd, (session/"prelaunch_uart.bin").open("xb+") as pre, \
                (session/"uart.log").open("xb") as serial, (session/"xsdb.log").open("xb") as terminal:
            result.update(uart_device=str(uart.resolve()),capture_pid=os.getpid(),exclusive_uart=True)
            result["prelaunch_isolated_nul_bytes"]=nul_quiet_preflight(fd,pre)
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
            while proc.poll() is None:
                host.capture(fd,serial,.05)
                if terminal_open:terminal_open=host.drain_terminal(master,terminal,0)
            result["xsdb_exit_code"]=proc.returncode
            host.finish_terminal(master,terminal)
            deadline=time.monotonic()+.3
            while time.monotonic()<deadline:
                host.capture(fd,serial,max(0,min(.1,deadline-time.monotonic())))
            if proc.returncode!=0:raise RuntimeError("XSDB failed; see original log; power off")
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


def reserve(base,out,rev,*,recovery=None):
    # Atomic exclusive reservation before any board interaction; never reset.
    path=base/(RECOVERY_ATTEMPT if recovery is not None else ATTEMPT)
    record={"pack_sha256":PACK_SHA,"runner_sha256":TRANSPORT_RUNNER_SHA,
            "owner_revision":rev,"session":str(out),"operator_approved_cold_nps1":True}
    if recovery is not None:record["prelaunch_recovery"]=recovery
    with path.open("x") as f:
        json.dump(record,f,indent=2)
        f.write("\n")
    return path.read_bytes()


def prepare(d,raw,m,session,rev):
    runner,values,tm=transport(d,m)
    for n in (*pack.INPUTS,SELF,TEST):q.write(session,"inputs/"+n,(q.ROOT/n).read_bytes())
    q.write(session,"owner_revision.txt",(rev+"\n").encode())
    q.write(session,"accepted_original_application_native_pack.tar.gz",raw)
    q.write(session,"manifest.json",d["manifest.json"])
    q.put_json(session,"transport_manifest.json",tm)
    q.write(session,"original_"+q.RUNNER,d[q.RUNNER])
    q.write(session,q.RUNNER,runner)
    q.syntax_check(runner,session)
    q.write(session,"bound_linux.dtb",d["payloads/linux.dtb"])
    q.write(session,"verified_bundle/"+q.BIT,d[q.BIT])
    for n,v in values.items():q.write(session,"verified_bundle/payloads/"+n,v)
    return values,tm


def check_staged(session,values,tm):
    for n in ("before","observed","after"):
        if (session/("stage_"+n+".bin")).read_bytes()!=STAGE:
            raise ValueError("physical M08W staging record "+n)
    directory=session/"ddr_readbacks"
    rows=[r for r in tm["payloads"] if "address" in r]
    if {p.name for p in directory.iterdir()}!={r["name"] for r in rows}:
        raise ValueError("physical DDR readback set")
    for r in rows:
        n=r["name"];actual=(directory/n).read_bytes()
        if actual!=values[n]:raise ValueError("physical DDR readback mismatch "+n)
    dt=(directory/"linux.dtb").read_bytes()
    if q.sha(dt[:46310])!=DT_SHA or dt[46310:]!=b"\0\0":
        raise ValueError("physical bound DT prefix")
    return True


def physical(base,archive,out,uart,*,recover_prelaunch=False,recover_uart_nul=False):
    rev=q.current_revision();raw=archive.read_bytes()
    d,m=validate(raw,rev)
    recovery=recovery_evidence(base,d,m) if recover_prelaunch else None
    nul_recovery=nul_recovery_evidence(base) if recover_uart_nul else None
    uart=uart_preflight(uart)
    session=out/"receipt";session.mkdir()
    result={"status":"INCOMPLETE_OR_FAILED","host_complete":False,
            "physical_ddr_verified":False,"arm_observed":None,
            "attempt_reserved":False,"physical_acceptance":False,"allocation_release_authorized":False}
    try:
        values,tm=prepare(d,raw,m,session,rev)
        if recovery is not None:
            prior_raw,metadata=recovery
            q.write(session,"original_prelaunch_failure.tar.gz",prior_raw)
            q.put_json(session,"prelaunch_recovery.json",metadata)
        else:
            metadata=None
        if nul_recovery is not None:
            prior_raw,nul_metadata=nul_recovery
            q.write(session,"original_uart_nul_failure.tar.gz",prior_raw)
            q.put_json(session,"uart_nul_recovery.json",nul_metadata)
            def before_launch():
                attempt=reserve_nul(base,out,rev,nul_metadata)
                result["attempt_reserved"]=True
                q.write(session,"attempt.json",attempt)
            rc=run_nul_host(session,uart,before_launch)
        else:
            attempt=reserve(base,out,rev,recovery=metadata)
            result["attempt_reserved"]=True
            q.write(session,"attempt.json",attempt)
            rc=host.run(archive,session,uart,
                prepare_session=lambda path,root:{"pack_sha256":PACK_SHA,"runner_sha256":TRANSPORT_RUNNER_SHA,
                     "manifest_sha256":MANIFEST_SHA,"debugger_staging_bytes":5477020,
                     "cold_nps1_operator_approved":True,"allocation_release_authorized":False},
                execution_bundle=session/"verified_bundle")
        if (session/"uart.log").is_file():
            uart_data=(session/"uart.log").read_bytes()
            # Do not interpret absence of a success marker as absence of an
            # attempted ARM. Preserve unknown on incomplete/fault evidence.
            if b"NPS1 op=3 rc=0 state=3 " in uart_data:result["arm_observed"]=True
        if rc:raise ValueError("host incomplete or failed; preserve original evidence")
        result["host_complete"]=True
        if not check_staged(session,values,tm):raise ValueError("physical staging")
        result["physical_ddr_verified"]=True
        checked,captured=review.review(uart_data,d["m08_application_workload.h"],d["workload.json"])
        q.write(session,"inference_capture.bin",captured)
        q.put_json(session,"uart_numeric_review.json",checked)
        result.update(status=SUCCESS,arm_observed=True,capture_bytes=len(captured),
                      commands=checked["commands"],trace_fields=checked["trace_fields"],
                      prediction=checked["prediction"],counts=checked["counts"])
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
    p.add_argument("--run-nps1",action="store_true",required=True)
    p.add_argument("--approve-cold-nps1",action="store_true",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--uart",type=Path,default=UART_DEVICE)
    p.add_argument("--recover-prelaunch",action="store_true",
        help="one cold recovery only for the exact archived /ttyUSB1 path refusal")
    p.add_argument("--recover-uart-nul",action="store_true",
        help="one cold recovery for the exact independently reviewed single-NUL refusal")
    a=p.parse_args()
    if a.recover_prelaunch and a.recover_uart_nul:p.error("select only one recovery")
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,"original_application_native_pack.tar.gz",PACK_SHA)
        out=a.out.resolve(strict=True)
        if out.parent!=base or not out.name.startswith(DIR_PREFIX) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh NPS1 physical evidence directory required")
        if (base/NUL_ATTEMPT).exists():raise ValueError("NPS1 UART NUL recovery already consumed")
        if a.recover_uart_nul:
            if not all((base/n).is_file() for n in (ATTEMPT,RECOVERY_ATTEMPT)):
                raise ValueError("both previous guards required")
        elif (base/RECOVERY_ATTEMPT).exists():raise ValueError("NPS1 recovery already consumed")
        elif a.recover_prelaunch:
            if not (base/ATTEMPT).is_file():raise ValueError("original consumed guard required")
        elif (base/ATTEMPT).exists():raise ValueError("NPS1 attempt already consumed")
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=XSDB_PATH:
            raise ValueError("source exact reviewed Vivado 2025.2 XSDB")
        for tool in ("tclsh","sha256sum","cmp","fuser"):
            if not shutil.which(tool):raise ValueError("missing "+tool)
        return physical(base,archive,out,a.uart,recover_prelaunch=a.recover_prelaunch,
                        recover_uart_nul=a.recover_uart_nul)
    except (Exception,KeyboardInterrupt) as exc:
        print("NPS1 gate refused:",exc,file=sys.stderr)
        print("Power off the KV260; do not retry automatically.",file=sys.stderr)
        return 1


if __name__=="__main__":raise SystemExit(main())
