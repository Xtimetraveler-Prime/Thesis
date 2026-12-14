#!/usr/bin/env python3
"""Exact full1024 cold experiment; default offline verify. No rebuild or warm retry."""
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

import m08_application_track_b_full1024_native_pack as pack
import m08_application_track_b_trace_off_physical as pilot
import m08_application_track_b_physical as trace1
import m08_application_track_b_full1024_uart_review as review
import m08_application_control_phase2d2_physical as previous
import m08_application_physical as physical
from m08_m085_boot_integration_review import find_archive

q=pack.q
host=pack.host
PACK_SHA="d2947c0227eeb33d93032bafaa42d672f62533acd85ab2ec0307c322ee46c901"
PACK_REV="698d830180c3afc797343d2b8ce351ab2d2a5ec1"
MANIFEST_SHA="d0d71a134955ef3307071d859a0e8d473e733ce7106f9e5218258ae24cc3fdca"
RUNNER_SHA="25f75c6e980c1f932a035cd5b02c952a1442a430f8bf2fd7b86e508f06c3ab1e"
DT_SHA="ace39c90b15717bb0879a66a39b28be38151cee0f3a342bde6e4e70df55192cb"
PRIOR_SHA="800843a8f21451673577eb096a6e5837fb640b8cdbfb339dc3cbb864f231feec"
PRIOR_GUARD_SHA="4e451b8c922600a6633bbc6425daab6fa86d12c69ee925f72407b7aba678bad5"
ATTEMPT="m08_application_track_b_full1024_attempt_"+PACK_SHA+".json"
PREFIX="m08_track_b_full1024_physical_"
ARCHIVE="original_application_track_b_full1024_physical.tar.gz"
SUCCESS="M08_TRACK_B_FULL1024_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"
SELF="scripts/m08_application_track_b_full1024_physical.py"
TEST="tests/test_m08_application_track_b_full1024_physical.py"
REVIEW="scripts/m08_application_track_b_full1024_uart_review.py"
NATIVE_SHA="04ac62218d342a04860dda0c0ddc5d8670364dd5a91a86b349472f6676cd41d0"
ELF_SHA="45e0cb92455e10525059d1ad4f8febe8ad694828f09561932e41f5374a81ac86"
INVENTORY_SHA="3dfa3a1c3bf697e1037187b36aa57cdc17e9b3fe67db2b244c3116e358a47a95"
DDR_BYTES=9474692
HOST_BACKSTOP_SECONDS=pack.HOST_BACKSTOP_SECONDS
UART_LIMIT=2*1024*1024
XSDB_PATH=physical.XSDB_PATH
recovery_quiet_preflight=previous.recovery_quiet_preflight
INPUTS=tuple(dict.fromkeys((*pack.INPUTS,SELF,TEST,REVIEW,physical.SELF,previous.SELF,*pilot.INPUTS)))


def verify_smoke_log(raw):
    """Exact archived terminal evidence, including the observed PTY framing."""
    # Owner's 104-byte log includes CR CR ESC[K CR before the marker.
    # Its SHA-256 matches the accepted Track A smoke log exactly.
    # Do not normalize, strip, or admit other terminal controls.
    q.exact(raw,physical.SMOKE_SHA,"archived XSDB smoke",104)


def validate(base,raw,rev):
    d=q.records(q.exact(raw,PACK_SHA,"exact trace-off offline pack",77809810))
    if len(d)!=163 or d["owner_revision.txt"].decode().strip()!=PACK_REV:
        raise ValueError("pack revision/ledger")
    pack.prior.source_identity(d,pack.INPUTS,PACK_REV,rev)
    m=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"trace-off manifest"))
    result=json.loads(d["result.json"])
    if result!=dict(status=pack.PASS,physical_release=False,physical_authorized=False,board_access=False,
               boot_authorized=False,arm_authorized=False,xsdb_smoke_pass=True,independent_acceptance=False,
               xsdb_path=XSDB_PATH,runner_sha256=RUNNER_SHA,manifest_sha256=MANIFEST_SHA):
        raise ValueError("pack result scope")
    verify_smoke_log(d["xsdb_smoke.log"])
    # The native builder originally required the pack and native owner commits
    # to be equal. Replay at that commit, plus current source identity above.
    nr=q.exact(d["accepted_original_track_b_full1024_tfa_native.tar.gz"],NATIVE_SHA,"exact native original",72978616)
    with tempfile.TemporaryDirectory() as tmp:
        nd,values,inv,protected=pack.native_records(nr,NATIVE_SHA,Path(tmp),PACK_REV)
    pack.prior.source_identity(nd,pack.native.INPUTS,PACK_REV,rev)
    if len(nd)!=210 or json.loads(nd["result.json"])["linked_instruction_words"]!=10584:
        raise ValueError("native ledger/instruction count")
    q.exact(nd["payload_inventory.json"],INVENTORY_SHA,"exact inventory")
    q.exact(values["bl31.elf"],ELF_SHA,"exact BL31",655192)
    if pack.native.linked_tables(values["bl31_load0.bin"],json.loads(nd["binding/binding.json"])["binding"])!=dict(descriptor_offset=45856,boot_table_offset=45616):
        raise ValueError("linked table offsets")
    cr=pack.clock_disposition(protected)
    if json.loads(d["clock_disposition.json"])!=cr:
        raise ValueError("clock disposition")
    old=find_archive(base,"original_test4_full_native_pack.tar.gz",pack.previous.PACK_SHA).read_bytes()
    original,rows=pack.prior.prior_loader(old)
    aligned=pack.transport(values,inv)
    runner,new=pack.derive(original,rows,aligned)
    if original!=d["original_"+q.RUNNER] or runner!=q.exact(d[q.RUNNER],RUNNER_SHA,"trace-off loader"):
        raise ValueError("loader derivation")
    parts=runner.split(b"if {[catch {m085_run} reason options]} {")
    if (len(parts)!=2 or d["definitions_only.tcl"]!=parts[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n'
        or d["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or d["tcl_syntax_stderr.txt"]):
        raise ValueError("Tcl proof")
    expected=dict(profile="NPS1_TRACK_B_FULL1024_TRACE_OFF_COLD_OFFLINE_ONLY",owner_revision=PACK_REV,
        native_sha256=NATIVE_SHA,binding_sha256=pack.native.BINDING_SHA,bl31_sha256=ELF_SHA,
        bitstream_sha256=q.sha(values["nps1_application.bit"]),runner_sha256=RUNNER_SHA,
        original_runner_sha256=pack.previous.RUNNER_SHA,payloads=new,debugger_staging_bytes=DDR_BYTES,
        dt_bound_bytes=46310,dt_bound_sha256=DT_SHA,dt_transport_padding_bytes=2,capture_bytes=86016,capture_lines=1344,
        commands_per_frame=27,commands=27648,hidden=1000,lanes=8,trace=False,frames=1024,normal_abi=65536,
        window_bytes=97536,exchanges_per_live=96,uart_timeout_ms=pack.UART_TIMEOUT_MS,host_backstop_seconds=HOST_BACKSTOP_SECONDS,
        clock_review_sha256=cr["clock_review_sha256"],contains_conditional_arm=True,
        physical_release=False,boot_authorized=False,arm_authorized=False)
    if m!=expected:raise ValueError("trace-off manifest scope")
    if (d[q.BIT]!=values["nps1_application.bit"] or d["bl31.elf"]!=values["bl31.elf"]
        or d["bound_linux.dtb"]!=values["application_candidate.dtb"]
        or any(d["payloads/"+n]!=aligned[k] for n,k in pack.NAMES.items())):
        raise ValueError("pack payload drift")
    for n in ("workload.json","m08_application_workload.h"):
        if d[n]!=protected[n]:raise ValueError("workload drift")
    header=q.exact(d["m08_application_workload.h"],review.HEADER_SHA,"scaled original header")
    pixels=review.inputs(header)
    if q.sha(pixels)!=review.PIXELS_SHA:raise ValueError("original pixels")
    return d,m


def transport(d,m):
    dt=q.exact(d["bound_linux.dtb"],DT_SHA,"bound DT",46310)
    if struct.unpack_from(">II",dt)!=(0xd00dfeed,46310) or d["payloads/linux.dtb"]!=dt+b"\0\0":
        raise ValueError("FDT transport identity")
    runner=q.exact(d[q.RUNNER],RUNNER_SHA,"offline trace-off runner")
    rows=m["payloads"]
    values={r["name"]:q.exact(d["payloads/"+r["name"]],r["sha256"],r["name"],r["bytes"]) for r in rows}
    for row in rows:
        n=row["name"];v=values[n]
        if row.get("address")!=pack.ADDR[n] or ("address" in row and (row["address"]%4 or len(v)%4)):
            raise ValueError("unaligned transport")
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows if "address" in r)
    if len(rows)!=8 or set(values)!=set(pack.NAMES) or len(spans)!=6 or sum(z-a for a,z in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("transport extent")
    return runner,values,dict(original_manifest_sha256=MANIFEST_SHA,runner_sha256=RUNNER_SHA,
        payloads=rows,debugger_staging_bytes=DDR_BYTES,dt_bound_bytes=46310,dt_bound_sha256=DT_SHA,
        dt_transport_padding_bytes=2,physical_acceptance=False,allocation_release_authorized=False)


def guards(base,rev):
    retained=pilot.guards(base,rev)
    phys=q.records(q.exact(find_archive(base,pilot.ARCHIVE,PRIOR_SHA).read_bytes(),
        PRIOR_SHA,"eleventh physical original",47944395))
    if len(phys)!=182 or len(retained)!=10 or any(phys.get(n)!=v for n,v in retained.items()):
        raise ValueError("ten earlier guard drift")
    path=base/pilot.ATTEMPT
    if path.is_symlink():raise ValueError("eleventh guard symlink")
    g=q.exact(path.read_bytes(),PRIOR_GUARD_SHA,"eleventh persistent guard")
    if phys["attempt.json"]!=g or json.loads(phys["application_session_result.json"])["status"]!=pilot.SUCCESS:
        raise ValueError("eleventh physical identity")
    old=q.records(q.exact(phys["accepted_"+pilot.pack.ARCHIVE],pilot.PACK_SHA,"eleventh original pack"))
    if phys["manifest.json"]!=old["manifest.json"]:raise ValueError("eleventh manifest")
    runner,values,tm=pilot.transport(old,json.loads(old["manifest.json"]))
    if (phys[q.RUNNER]!=runner or json.loads(phys["transport_manifest.json"])!=tm
        or phys["verified_bundle/"+q.BIT]!=old[q.BIT]
        or any(phys["verified_bundle/payloads/"+n]!=v for n,v in values.items())):
        raise ValueError("eleventh staged identity")
    for row in tm["payloads"]:
        if "address" in row and phys["ddr_readbacks/"+row["name"]]!=values[row["name"]]:
            raise ValueError("eleventh staged readback")
    retained["consumed_track_b_trace_off_attempt.json"]=g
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
        owner_revision=rev,session=str(out),operator_approved_cold_nps1=True,frames=1024,hardware_trace=False)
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
    owner=text.index("M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1")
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



def execute(base,out,archive,uart,prepared,oracle):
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
        q.write(session,"bound_linux.dtb",d["bound_linux.dtb"])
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
        checked,_=review.review(raw,d["m08_application_workload.h"],d["workload.json"],oracle)
        q.write(session,"comparison_only_scalar_oracle.json",oracle)
        q.put_json(session,"uart_numeric_review.json",checked)
        q.put_json(session,"population_timing_summary.json",checked["ordinary_timing"])
        q.put_json(session,"clock_evidence.json",timer_evidence(raw))
        sched=previous.scheduling_evidence(raw)
        q.put_json(session,"scheduling_evidence.json",sched)
        if sched["warning_count"]:raise ValueError("RCU/lockup warnings")
        result.update(status=SUCCESS,arm_observed=True,frames=1024,trace_rows=0,trace_fields=0,
            service_ns=[f["service_ns"] for f in checked["frames"]],
            predictions=[f["prediction"] for f in checked["frames"]],
            counts=[f["counts"] for f in checked["frames"]],commands=checked["commands"],
            reported_axi_bytes=checked["reported_axi_bytes"],capture_bytes=len(captured))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"application_session_result.json",result)
        q.seal(out,ARCHIVE)
        print(json.dumps({k:v for k,v in result.items() if k not in ("service_ns","predictions","counts")},indent=2));print(out/ARCHIVE,flush=True)
        print("Power off the KV260; do not retry.",flush=True)
    return 0 if result["status"]==SUCCESS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only",action="store_true")
    mode.add_argument("--run-full1024",action="store_true")
    p.add_argument("--approve-cold-nps1",action="store_true")
    p.add_argument("--out",type=Path)
    p.add_argument("--oracle",type=Path,required=True)
    p.add_argument("--uart",type=Path,default=physical.UART_DEVICE)
    a=p.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,pack.ARCHIVE,PACK_SHA)
        if a.verify_only and (a.approve_cold_nps1 or a.out is not None):raise ValueError("offline only")
        if not a.verify_only and (not a.approve_cold_nps1 or a.out is None):raise ValueError("explicit cold approval and output required")
        prepared=preflight(base,archive,q.current_revision())
        d,_,runner,_,tm,prior=prepared
        oracle=review.source.pinned(a.oracle,review.source.ORACLE_SHA)
        review.expected_rows(d["m08_application_workload.h"],d["workload.json"],oracle)
        with tempfile.TemporaryDirectory() as tmp:q.syntax_check(runner,Path(tmp))
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=XSDB_PATH:raise ValueError("source exact reviewed XSDB")
        for tool in ("tclsh","sha256sum","cmp","fuser"):
            if not shutil.which(tool):raise ValueError("missing "+tool)
        if host.check_xsdb()!=0:raise ValueError("offline XSDB terminal smoke")
        if a.verify_only:
            print(json.dumps(dict(status="M08_TRACK_B_FULL1024_EXACT_PACKAGE_OFFLINE_PASS",pack_sha256=PACK_SHA,
                transport=tm,prior_guards={n:q.sha(v) for n,v in prior.items()},host_backstop_seconds=HOST_BACKSTOP_SECONDS,
                uart_limit=UART_LIMIT,attempt_consumed=False,board_access=False,physical_authorized=False),indent=2))
            return 0
        out=a.out.resolve(strict=True)
        if a.out.is_symlink() or out.parent!=base or not out.name.startswith(PREFIX) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh physical output required")
        return execute(base,out,archive,a.uart,prepared,oracle)
    except (Exception,KeyboardInterrupt) as exc:
        print("Track B gate refused:",exc,file=sys.stderr)
        print("Power off the KV260; do not retry automatically.",file=sys.stderr)
        return 1


if __name__=="__main__":raise SystemExit(main())
