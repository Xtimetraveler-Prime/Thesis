#!/usr/bin/env python3
"""OBR-only A53 polling matched experiment. Distinct cold one-shot guard.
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

import m08_application_control_phase2d2_native as candidate
import m08_application_control_phase2d_physical as previous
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
PACK_SHA="88ccf513e7fbcc0bb0feb3c6ab0be41723e37df8ada14b5175fe00189a34e92c"
PACK_BYTES=79143200
OWNER="bd8e498d35d9cca4c58b4bf2f77e353b89c57944"
ELF_SHA="e34b67eef6f6e85b06caf1a54b4850d7467b20e73e93437fe46466f92ab0862f"
RX_SHA="d63501d539406155fe4d09abd2df5bd50cb651515ab4652a14f0f6a0e12ba17e"
RUNNER_SHA="78f0dc7d1ef930b2bd1c4d5d4db3d65c23ca29bce3c49c8717e74b21d2edd20b"
MANIFEST_SHA="b0a8b0ab426217bc1a1c6599b7befed7d854253b92d08ebae40adf3290a0361a"
DDR_BYTES=snapshot.DDR_BYTES
ATTEMPT="m08_application_track_a_full1024_phase2d2_obr_only_attempt_"+PACK_SHA+".json"
ARCHIVE="original_control_phase2d2_physical.tar.gz"
PREFIX="m08_control_phase2d2_physical_"
SELF="scripts/m08_application_control_phase2d2_physical.py"
TEST="tests/test_m08_application_control_phase2d2_physical.py"
SUCCESS="NPS1_TRACK_A_FULL1024_PHASE2D2_OBR_ONLY_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"

BINDING_SHA="8c188cb3bf3aaad572fcbd43927b59b46df8df369bfab848d15c7255f716a9dd"
HEADER_SHA="b2a32b2dc7fdd1771fc753ee5523d8c31fb9833cdfa1a09ae0051188e388da53"


def baseline_bytes(base,rev):
    phys=candidate.s.physical_receipt(find_archive(base,previous.ARCHIVE,candidate.s.PHYSICAL_SHA).read_bytes())
    raw=find_archive(base,previous.candidate.ARCHIVE,previous.PACK_SHA).read_bytes()
    if raw!=phys["accepted_"+previous.candidate.ARCHIVE]:
        raise ValueError("accepted Phase 2D.1 native drift")
    old_baseline=previous.baseline_bytes(base,rev)
    d,m,values,reference=previous.validate(raw,rev,old_baseline)
    if (m!=json.loads(phys["manifest.json"]) or phys["binding/binding.json"]!=d["binding/binding.json"]
        or phys[q.RUNNER]!=d[q.RUNNER] or phys["verified_bundle/"+q.BIT]!=d[q.BIT]
        or any(phys["verified_bundle/payloads/"+n]!=v for n,v in values.items())):
        raise ValueError("accepted Phase 2D.1 matched bundle")
    for row in m["payloads"]:
        if "address" in row and phys["ddr_readbacks/"+row["name"]]!=values[row["name"]]:
            raise ValueError("accepted readback "+row["name"])
    guards=dict(old_baseline[-1])
    if len(guards)!=7 or any(phys.get(n)!=v for n,v in guards.items()):
        raise ValueError("prior consumed guard drift")
    g=q.exact((base/previous.ATTEMPT).read_bytes(),candidate.s.GUARD_SHA,"consumed Phase 2D.1 guard")
    if g!=phys["attempt.json"]:
        raise ValueError("Phase 2D.1 guard drift")
    guards["consumed_phase2d_attempt.json"]=g
    return phys,raw,d,m,values,reference,guards


SOURCE_SHA="67b71450e4be401a4911423b9da69c1330ede3985e4f262407055112560b8715"
RW_SHA="c7ba02ef535065fa195c5d274cf22b00c3b23cfa7c62553fdee5fd35264e4fc0"


def source_review(d,phys,rev):
    sources={n[7:]:v for n,v in d.items() if n.startswith("inputs/")}
    want={n[7:]:v for n,v in phys.items() if n.startswith("inputs/")}
    if len(want)!=171:
        raise ValueError("Phase 2D.1 physical source extent")
    for n,v in want.items():
        if v!=q.git_bytes(candidate.s.PHYSICAL_OWNER,n):
            raise ValueError("historical physical source "+n)
    for n in (candidate.s.SELF,candidate.s.TEST,candidate.SELF,candidate.TEST):
        if n in want:
            raise ValueError("duplicate Phase 2D.2 source "+n)
        want[n]=q.git_bytes(OWNER,n)
    if len(sources)!=175 or sources!=want:
        raise ValueError("Phase 2D.2 native source extent")
    for n,v in sources.items():
        if v!=q.git_bytes(OWNER,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("Phase 2D.2 native source drift "+n)
    for n in (SELF,TEST):
        if (q.ROOT/n).read_bytes()!=q.git_bytes(rev,n):
            raise ValueError("uncommitted Phase 2D.2 launcher "+n)


def derive(old_runner,manifest,values):
    """Only one changed payload, the reviewed BL31 RX; all spans retained."""
    text=q.exact(old_runner,previous.RUNNER_SHA,"accepted Phase 2D.1 runner").decode("ascii")
    once=snap.source.once
    text=once(text,"# M08.5 distinct NPS1 Track A full1024 fixed-route A53 polling, XSDB 2025.2.",
        "# M08.5 distinct NPS1 Track A full1024 OBR-only A53 polling, XSDB 2025.2.")
    rows=[]
    if len(manifest["payloads"])!=8 or len(values)!=8 or set(values)!={r["name"] for r in manifest["payloads"]}:
        raise ValueError("transport set")
    for row in manifest["payloads"]:
        r=dict(row);n=r["name"];v=values[n]
        if n=="bl31_load0.bin":
            q.exact(v,RX_SHA,"reviewed OBR-only RX",61440)
            if (r["bytes"],r["sha256"])!=(61440,previous.RX_SHA):
                raise ValueError("original RX identity")
            text=once(text,"%s %d %s"%(n,r["bytes"],r["sha256"]),
                "%s %d %s"%(n,len(v),q.sha(v)))
            r["sha256"]=q.sha(v)
        else:
            q.exact(v,r["sha256"],"retained "+n,r["bytes"])
        rows.append(r)
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows if "address" in r)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("staging extent")
    runner=text.encode("ascii")
    m=dict(manifest,payloads=rows,profile="NPS1_TRACK_A_FULL1024_PHASE2D2_OBR_ONLY_OFFLINE_ONLY",
        owner_revision=OWNER,bl31_sha256=ELF_SHA,runner_sha256=q.sha(runner),
        original_runner_sha256=previous.RUNNER_SHA,fixed_route_native_sha256=PACK_SHA,
        ordered_reads_per_poll=1,exchanges_per_live=96)
    return runner,m


def validate(raw,rev,baseline):
    d=q.records(q.exact(raw,PACK_SHA,"reviewed Phase 2D.2 native original",PACK_BYTES))
    if len(d)!=252 or d["owner_revision.txt"].decode().strip()!=OWNER:
        raise ValueError("Phase 2D.2 native identity")
    phys,old_raw,old,m,retained,reference,guards=baseline
    if d["accepted_"+previous.candidate.ARCHIVE]!=old_raw:
        raise ValueError("nested Phase 2D.1 native drift")
    source_review(d,phys,rev)
    if len(guards)!=8 or any(d.get(n)!=v for n,v in guards.items()):
        raise ValueError("eight archived consumed guards")
    r=json.loads(d["result.json"])
    if (r["status"]!=candidate.PASS or r["bl31_built"] is not True or
        r["bl31_sha256"]!=ELF_SHA or r["bl31_bytes"]!=666616 or r["binding_sha256"]!=BINDING_SHA or
        r["linked_instruction_words"]!=10915 or r["changed_instruction_words"]!=3016 or
        r["exchanges_per_live"]!=96 or r["ordered_reads_per_poll"]!=1 or
        any(r.get(k) is not False for k in ("loader_created","physical_release","boot_authorized","arm_authorized",
            "board_access","pmu_rebuilt","fsbl_rebuilt","linux_rebuilt","bitstream_created","coalescing_used"))):
        raise ValueError("Phase 2D.2 native terminal")
    for n in ("binding/binding.json","binding/m08_application_package.h","boot_layout.json"):
        if d[n]!=old[n]:
            raise ValueError("retained binding/layout "+n)
    if {n:v for n,v in d.items() if n.startswith("upstream/")}!={n:v for n,v in old.items() if n.startswith("upstream/")}:
        raise ValueError("vendor drift")
    key=candidate.s.IPI
    original=old["effective/"+key]
    new=q.exact(candidate.s.specialize(original),SOURCE_SHA,"reviewed OBR-only source")
    if d["source_original/"+key]!=original or d["source_candidate/"+key]!=new:
        raise ValueError("exact polling transform replay")
    effective={n:v for n,v in old.items() if n.startswith("effective/")}
    effective["effective/"+key]=new
    if effective!={n:v for n,v in d.items() if n.startswith("effective/")}:
        raise ValueError("effective source drift")
    if d["source_differential.txt"]!=b"M08_PHASE2D2_POLL_DIFFERENTIAL_PASS cases=69634 reads=2_to_1\n":
        raise ValueError("actual differential terminal")
    if d["review/mmio.h"]!=old["review/mmio.h"]:
        raise ValueError("volatile MMIO implementation drift")
    if not candidate.native.build_log_ok(d["build.txt"].decode()):
        raise ValueError("native build log")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"reviewed OBR-only BL31",666616)
    segs=candidate.linked(elf,json.loads(d["binding/binding.json"]))
    values=dict(retained)
    q.exact(segs[0][1],RX_SHA,"reviewed RX",61440)
    q.exact(segs[1][1],RW_SHA,"reviewed RW",126976)
    if segs[1][1]!=values["bl31_load1.bin"]:
        raise ValueError("BL31 RW drift")
    rows=[]
    for i,(addr,v,flags) in enumerate(segs):
        name="bl31_load%d.bin"%i
        if d["bl31_loads/"+name]!=v:
            raise ValueError("native staged LOAD "+name)
        rows.append(dict(name=name,address=addr,bytes=len(v),flags=flags,sha256=q.sha(v)))
    if json.loads(d["bl31_inventory.json"])!=dict(loads=rows,binding_sha256=BINDING_SHA,
            retained_boot_payloads=m["payloads"],physical_authorized=False):
        raise ValueError("native LOAD inventory")
    delta=candidate.pack.machine_delta(elf,d["bl31_disassembly.txt"],old)
    if (delta!=json.loads(d["instruction_delta.json"]) or
            (delta["old_words"],delta["new_words"],delta["changed_words"])!=(10919,10915,3016)):
        raise ValueError("native instruction delta")
    values["bl31_load0.bin"]=segs[0][1]
    runner,manifest=derive(old[q.RUNNER],m,values)
    d[q.RUNNER]=q.exact(runner,RUNNER_SHA,"reviewed derived runner")
    d["manifest.json"]=q.exact((json.dumps(manifest,indent=2)+"\n").encode(),MANIFEST_SHA,"reviewed derived manifest")
    d[q.BIT]=old[q.BIT]
    d["bound_linux.dtb"]=old["bound_linux.dtb"]
    return d,manifest,values,reference


def reserve(base,out,rev):
    record={"pack_sha256":PACK_SHA,"runner_sha256":RUNNER_SHA,"manifest_sha256":MANIFEST_SHA,
            "owner_revision":rev,"session":str(out),"operator_approved_cold_nps1":True,
            "frames":1024,"hardware_trace":False,"component_profile":True,"control_snapshot":True,"optimized_pmu":True,"singleton_ipi0":True,"fixed_route_polling":True,"ordered_reads_per_poll":1,"obr_only":True}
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
    baseline=baseline_bytes(base,rev)
    d,m,values,reference=validate(raw,rev,baseline)
    guards=baseline[-1]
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
    mode.add_argument("--run-phase2d2-full1024",action="store_true")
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
            rev=q.current_revision()
            baseline=baseline_bytes(base,rev)
            d,m,values,reference=validate(archive.read_bytes(),rev,baseline)
            if (base/ATTEMPT).exists():raise ValueError("profile attempt already consumed")
            with tempfile.TemporaryDirectory() as tmp:q.syntax_check(d[q.RUNNER],Path(tmp))
            print("NPS1_TRACK_A_FULL1024_PHASE2D2_OBR_ONLY_EXACT_PACKAGE_OFFLINE_PASS")
            return 0
        if not a.approve_cold_nps1 or a.out is None:raise ValueError("explicit cold approval and output required")
        out=a.out.resolve(strict=True)
        if a.out.is_symlink() or out.parent!=base or not out.name.startswith(PREFIX) or not out.is_dir() or any(out.iterdir()):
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
