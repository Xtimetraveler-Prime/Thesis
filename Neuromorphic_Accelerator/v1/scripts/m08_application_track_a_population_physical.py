#!/usr/bin/env python3
"""One cold full1024 Track A physical attempt, exact accepted native pack only."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
import tempfile

import m08_application_track_a_population_native as native
import m08_application_track_a_population as pop
import m08_application_physical as physical
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
from m08_m085_boot_integration_review import find_archive

PACK_SHA="24cb7046f968ce7cf1a7628dfd82ed9785e2fb066315326ed0d1e926798a4c67"
PACK_BYTES=38517404
OWNER="dcfde32839af41c72d4f04443a1dc1c0c0f448d1"
MANIFEST_SHA="7530aa5a554f493f61af3e9e67a736e6c060666116940de542242b99e993b1d8"
RUNNER_SHA="734cc9f2c2c2d8300262a765747eeca9d875e9e86ba6a8b545a6804affc145ac"
ELF_SHA="7737c409b001ba6d9e2f55cd42ca7377775aa1b05ec24ffe131d710c9c05987f"
INVENTORY_SHA="ddaa3221a238608c3f8bbf7d2fb130c1ffebf76837605615831dc9be28774cd1"
DDR_BYTES=native.DDR_BYTES
ATTEMPT="m08_application_track_a_full1024_attempt_"+PACK_SHA+".json"
ARCHIVE="original_application_track_a_population_physical.tar.gz"
PREFIX="m08_application_track_a_population_physical_"
SELF="scripts/m08_application_track_a_population_physical.py"
TEST="tests/test_m08_application_track_a_population_physical.py"
SUCCESS="NPS1_TRACK_A_FULL1024_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"


def model(header,workload):
    q.exact(header,native.HEADER_SHA,"accepted population workload")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        q.write(path,"m08_application_workload.h",header)
        q.write(path,"workload.json",workload)
        return pop.validated_workload(path)[4]


def validate(raw,rev):
    d=q.records(q.exact(raw,PACK_SHA,"accepted full1024 native package",PACK_BYTES))
    if len(d)!=167 or d["owner_revision.txt"].decode().strip()!=OWNER:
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
    q.exact(d["original_"+q.RUNNER],native.prior_physical.RUNNER_SHA,"original physical loader")
    q.exact(d["xsdb_smoke.log"],physical.SMOKE_SHA,"native XSDB smoke")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"accepted BL31",655208)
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
    # Exact native archive already independently reviewed. Recheck its
    # nested population and Linux provenance without rebuilding anything.
    q.exact(d["accepted_original_application_track_a_population_inputs.tar.gz"],native.POP_SHA,"accepted population original",285095)
    q.exact(d["accepted_original_application_track_a_population_linux.tar.gz"],native.LINUX_SHA,"accepted Linux original",6871523)
    q.exact(d["accepted_original_application_track_a_batch_native.tar.gz"],native.prior_physical.PACK_SHA,"accepted four-frame package",native.prior_physical.PACK_BYTES)
    return d,m,values,model(d["m08_application_workload.h"],d["workload.json"])


def reserve(base,out,rev):
    record={"pack_sha256":PACK_SHA,"runner_sha256":RUNNER_SHA,"manifest_sha256":MANIFEST_SHA,
            "owner_revision":rev,"session":str(out),"operator_approved_cold_nps1":True,"frames":1024}
    path=base/ATTEMPT
    with path.open("x") as f:
        json.dump(record,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    return path.read_bytes()


def capture(text):
    # Only the dedicated PID1 emits this frame; no kernel message is legal
    # inside the hex body. Do not turn a partial/fault stream into success.
    if len(text)>native.UART_LIMIT:raise ValueError("UART log extent")
    text=text.decode("ascii",errors="strict").replace("\r","")
    if re.search(r"(?i)kernel panic|\bPANIC\b|\bSError\b|unhandled exception|M085_STARTUP_QUALIFY FAILED|M085_TEST3 PMU_TRANSPORT_FAILED|M08_APPLICATION_(?:SYSFS_FAILED|CAPTURE_UNAVAILABLE)|NPS1 op=[123] rc=-\d+|NPS1 op=2 rc=0",text):
        raise ValueError("terminal UART fault")
    markers=("M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
             "M085_STARTUP_QUALIFY PASS; ARM disabled",
             "NPS1 boot payload hashes verified; ARM not yet attempted",
             "M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1",
             "M08_APPLICATION_INIT","M08_APPLICATION_CAPTURE_BEGIN","M08_APPLICATION_CAPTURE_END",
             "M08_APPLICATION_IDLE_NO_COMMANDS")
    pos=[text.find(m) for m in markers]
    if pos!=sorted(set(pos)) or any(i<0 or text.count(m)!=1 for i,m in zip(pos,markers)):
        raise ValueError("UART marker order/identity")
    ops=list(re.finditer(r"NPS1 op=([123]) rc=(-?\d+) state=(\d+) seq=(\d+)(?=\n)",text))
    if (text.count("NPS1 op=")!=2 or len(ops)!=2 or
        tuple(tuple(map(int,m.groups()[:3])) for m in ops)!=((1,0,1),(3,0,3)) or
        not 0<int(ops[0][4])<int(ops[1][4])<=0xffffffff or
        not pos[3]<ops[0].start()<ops[1].start()<pos[4]):
        raise ValueError("UART provider evidence")
    lines=text.splitlines()
    start=lines.index(markers[6]);end=lines.index(markers[7])
    body=lines[start+1:end]
    if len(body)!=(pop.CAPTURE_BYTES+63)//64 or any(len(s)!=min(128,2*pop.CAPTURE_BYTES-i*128) or
                              not re.fullmatch(r"[0-9a-f]+",s) for i,s in enumerate(body)):
        raise ValueError("capture shape")
    raw=bytes.fromhex("".join(body))
    if len(raw)!=pop.CAPTURE_BYTES:raise ValueError("capture size")
    return raw



def clock_evidence(raw):
    text=raw.decode("ascii").replace("\r","")
    owner=text.index("M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1")
    switches=list(re.finditer(r"clocksource: Switched to clocksource (\S+)",text))
    timers=list(re.finditer(r"arch_timer: cp15 timer\(s\) running at ([0-9.]+)MHz \(phys\)\.",text))
    if (len(switches)!=1 or switches[0][1]!="arch_sys_counter" or switches[0].start()>=owner or
        len(timers)!=1 or timers[0][1]!="99.99" or timers[0].start()>=switches[0].start()):
        raise ValueError("expected physical timer/clocksource evidence absent or changed")
    return {"clocksource":"arch_sys_counter","reported_timer_mhz":timers[0][1],
            "clock":pop.CLOCK,"scope":"kernel raw monotonic ns; not PL or A53 cycles"}


def check_staged(session,values,m):
    # The previous helper pins the OLD DT digest. Keep the same physical
    # readback/stage requirements, but require the new bound DT prefix.
    for n in ("before","observed","after"):
        if (session/("stage_"+n+".bin")).read_bytes()!=physical.STAGE:
            raise ValueError("physical M08W stage "+n)
    directory=session/"ddr_readbacks"
    rows=[r for r in m["payloads"] if "address" in r]
    if {p.name for p in directory.iterdir()}!={r["name"] for r in rows}:
        raise ValueError("physical DDR readback set")
    for row in rows:
        n=row["name"]
        if (directory/n).read_bytes()!=values[n]:raise ValueError("physical DDR readback "+n)
    dt=(directory/"linux.dtb").read_bytes()
    if q.sha(dt[:46310])!=native.DT_SHA or dt[46310:]!=b"\0\0":
        raise ValueError("physical bound DT prefix")
    return True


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
            result["prelaunch_isolated_nul_bytes"]=physical.nul_quiet_preflight(fd,pre)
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
            deadline=time.monotonic()+660
            while proc.poll() is None:
                if time.monotonic()>=deadline:raise RuntimeError("host session deadline; power off")
                host.capture(fd,serial,.05)
                if serial.tell()>native.UART_LIMIT:raise RuntimeError("UART extent exceeded; power off")
                if terminal_open:terminal_open=host.drain_terminal(master,terminal,0)
            result["xsdb_exit_code"]=proc.returncode
            host.finish_terminal(master,terminal)
            deadline=time.monotonic()+.3
            while time.monotonic()<deadline:
                host.capture(fd,serial,max(0,min(.1,deadline-time.monotonic())))
            if proc.returncode!=0:raise RuntimeError("XSDB failed; see original log; power off")
            if serial.tell()>native.UART_LIMIT:raise RuntimeError("UART extent exceeded; power off")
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
    uart=physical.uart_preflight(uart)
    session=out/"receipt";session.mkdir()
    result={"status":"INCOMPLETE_OR_FAILED","host_complete":False,"physical_ddr_verified":False,
        "arm_observed":None,"attempt_reserved":False,"physical_acceptance":False,
        "allocation_release_authorized":False}
    try:
        for n in (*native.INPUTS,SELF,TEST):q.write(session,"inputs/"+n,(q.ROOT/n).read_bytes())
        q.write(session,"owner_revision.txt",(rev+"\n").encode())
        q.write(session,"accepted_original_application_track_a_population_native.tar.gz",raw)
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
        result.update(status=SUCCESS,arm_observed=True,frames=checked["frames"],
            capture_bytes=len(captured),commands=checked["commands"],
            verified_output_counts=checked["frames"]*10,clocksource=clock["clocksource"],
            median_service_ns=checked["median_service_ns"],p95_service_ns=checked["p95_service_ns"],
            sum_service_ns=checked["sum_service_ns"],population_span_ns=checked["population_span_ns"])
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
    mode.add_argument("--run-full1024",action="store_true")
    mode.add_argument("--verify-only",action="store_true")
    p.add_argument("--approve-cold-nps1",action="store_true")
    p.add_argument("--out",type=Path)
    p.add_argument("--uart",type=Path,default=physical.UART_DEVICE)
    a=p.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,"original_application_track_a_population_native.tar.gz",PACK_SHA)
        if a.verify_only:
            if a.approve_cold_nps1 or a.out is not None:raise ValueError("offline verification only")
            d,m,values,reference=validate(archive.read_bytes(),q.current_revision())
            with tempfile.TemporaryDirectory() as tmp:q.syntax_check(d[q.RUNNER],Path(tmp))
            print("NPS1_TRACK_A_FULL1024_EXACT_PACKAGE_OFFLINE_PASS")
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
