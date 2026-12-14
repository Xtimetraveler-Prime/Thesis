#!/usr/bin/env python3
"""Singleton IPI0 PMU matched experiment. Distinct cold one-shot guard.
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

import m08_application_control_phase2c_irq_pack as candidate
import m08_application_control_phase2_pmu_physical as previous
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
PACK_SHA="b2fc5b9a54e8c779c1d9ae9a52c275bcd7d0fdeac3478a712eb5b8cd98f31c0b"
PACK_BYTES=76713262
OWNER="b43ec1a8b3da6f65fbcbac39f83a8dbd8202b12a"
ELF_SHA="77c00389a5503f9b25609bdccf9007ee25e15a697e072d198fdc561f99578720"
RX_SHA="b5a4e37f8e4c8562c8789ef9ed73f428e1fbd0ec14d892b806c44ff7244ef8c3"
RUNNER_SHA="6ca4e73a3c0c141471e4a193df194cb5c4ac599764528bdcaf1c135639682505"
MANIFEST_SHA="a00073bfc80013b6b4538e2e5de8d63d48515a86e321a6f35bb3f399c44d8570"
DDR_BYTES=snapshot.DDR_BYTES
ATTEMPT="m08_application_track_a_full1024_phase2c_irq_attempt_"+PACK_SHA+".json"
ARCHIVE="original_control_phase2c_irq_physical.tar.gz"
PREFIX="m08_control_phase2c_irq_physical_"
SELF="scripts/m08_application_control_phase2c_irq_physical.py"
TEST="tests/test_m08_application_control_phase2c_irq_physical.py"
SUCCESS="NPS1_TRACK_A_FULL1024_PHASE2C_IRQ_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"

BINDING_SHA="8c188cb3bf3aaad572fcbd43927b59b46df8df369bfab848d15c7255f716a9dd"
HEADER_SHA="b2a32b2dc7fdd1771fc753ee5523d8c31fb9833cdfa1a09ae0051188e388da53"


def baseline_bytes(base,rev):
    """Reopen actual Phase 2B physical control, bound package and all six guards."""
    raw=find_archive(base,previous.ARCHIVE,candidate.PHYSICAL_SHA).read_bytes()
    phys=q.records(q.exact(raw,candidate.PHYSICAL_SHA,"accepted Phase 2B physical",candidate.PHYSICAL_BYTES))
    if (len(phys)!=203 or phys["owner_revision.txt"].decode().strip()!=candidate.PHYSICAL_OWNER or
            json.loads(phys["application_session_result.json"])["status"]!=previous.SUCCESS):
        raise ValueError("Phase 2B physical terminal")
    old_raw=find_archive(base,candidate.previous.ARCHIVE,previous.PACK_SHA).read_bytes()
    if old_raw!=phys["accepted_"+candidate.previous.ARCHIVE]:
        raise ValueError("accepted Phase 2B package drift")
    baseline=previous.baseline_bytes(base)
    old,m,values,reference=previous.validate(old_raw,rev,baseline)
    if (m!=json.loads(phys["manifest.json"]) or
            phys["binding/binding.json"]!=old["binding/binding.json"] or
            phys[q.RUNNER]!=old[q.RUNNER]):
        raise ValueError("matched Phase 2B control")
    guards=dict(previous.prior_guard(base,baseline))
    if len(guards)!=5 or any(phys.get(n)!=v for n,v in guards.items()):
        raise ValueError("prior consumed guard drift")
    guard=q.exact((base/previous.ATTEMPT).read_bytes(),candidate.GUARD_SHA,"consumed Phase 2B guard")
    if guard!=phys["attempt.json"]:
        raise ValueError("Phase 2B guard drift")
    guards["consumed_phase2_pmu_attempt.json"]=guard
    if len(guards)!=6:
        raise ValueError("six consumed guards required")
    return phys,old_raw,old,m,values,reference,guards


def source_review(d,phys,opt,rev):
    sources={n[7:]:v for n,v in d.items() if n.startswith("inputs/")}
    want={n[7:]:v for n,v in phys.items() if n.startswith("inputs/")}
    if len(want)!=158:
        raise ValueError("Phase 2B source extent")
    for n,v in want.items():
        if v!=q.git_bytes(candidate.PHYSICAL_OWNER,n):
            raise ValueError("historical physical source "+n)
    for n,v in opt.items():
        if not n.startswith("inputs/"):continue
        key=n[7:]
        if v!=q.git_bytes(candidate.NATIVE_OWNER,key) or (key in want and v!=want[key]):
            raise ValueError("historical IRQ native source "+key)
        want[key]=v
    for n in (candidate.SELF,candidate.TEST):
        want[n]=q.git_bytes(OWNER,n)
    if len(sources)!=163 or sources!=want:
        raise ValueError("IRQ package input extent")
    for n,v in sources.items():
        if v!=q.git_bytes(OWNER,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("IRQ package source drift "+n)
    for n in (SELF,TEST):
        if (q.ROOT/n).read_bytes()!=q.git_bytes(rev,n):
            raise ValueError("uncommitted IRQ launcher "+n)


def validate(raw,rev,baseline):
    d=q.records(q.exact(raw,PACK_SHA,"accepted IRQ bound package",PACK_BYTES))
    if len(d)!=248 or d["owner_revision.txt"].decode().strip()!=OWNER:
        raise ValueError("IRQ package identity")
    phys,old_raw,old,m,retained,reference,guards=baseline
    values=dict(retained)
    opt,pmu_elf=candidate.irq_original(d["accepted_"+candidate.NATIVE_ARCHIVE])
    if d["accepted_"+candidate.previous.ARCHIVE]!=old_raw or values["pmufw.elf"]!=opt["original_pmufw.elf"]:
        raise ValueError("matched PMU baseline")
    source_review(d,phys,opt,rev)
    if len(guards)!=6 or any(d[n]!=v for n,v in guards.items()):
        raise ValueError("archived consumed guard drift")
    r=json.loads(d["result.json"])
    if (r["status"]!=candidate.PASS or r["bl31_built"] is not True or r["loader_created"] is not True or
        r["bl31_sha256"]!=ELF_SHA or r["bl31_bytes"]!=666112 or r["binding_sha256"]!=BINDING_SHA or
        r["linked_instruction_words"]!=10915 or r["changed_instruction_words"]!=0 or
        r["pmu_sha256"]!=candidate.PMU_SHA or r["runner_sha256"]!=RUNNER_SHA or
        r["manifest_sha256"]!=MANIFEST_SHA or r["exchanges_per_live"]!=96 or
        any(r.get(k) is not False for k in ("physical_release","boot_authorized","arm_authorized","board_access",
            "pmu_rebuilt","fsbl_rebuilt","linux_rebuilt","bitstream_created","coalescing_used"))):
        raise ValueError("IRQ native package terminal")
    rec=json.loads(old["binding/binding.json"])
    binding,header=candidate.rebind(rec,old[candidate.HEADER])
    q.exact(header,HEADER_SHA,"reviewed IRQ binding header")
    if (binding["binding_sha256"]!=BINDING_SHA or json.loads(d["binding/binding.json"])!=binding or
            d[candidate.HEADER]!=header or d["boot_layout.json"]!=old["boot_layout.json"] or
            d["bound_linux.dtb"]!=old["bound_linux.dtb"]):
        raise ValueError("binding or layout replay")
    if {n:v for n,v in d.items() if n.startswith("upstream/")}!={n:v for n,v in old.items() if n.startswith("upstream/")}:
        raise ValueError("vendor drift")
    effective={n:v for n,v in old.items() if n.startswith("effective/")}
    effective["effective/"+candidate.EFFECTIVE_HEADER]=header
    if effective!={n:v for n,v in d.items() if n.startswith("effective/")}:
        raise ValueError("effective source replay")
    if not candidate.native.build_log_ok(d["build.txt"].decode()):
        raise ValueError("native build log")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"reviewed IRQ BL31",666112)
    segs=candidate.native.load_segments(elf,0x1000,0,0x200000)
    if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,61440,5),(0x10000,126976,6)] or segs[1][1]!=values["bl31_load1.bin"]:
        raise ValueError("BL31 geometry or RW delta")
    q.exact(segs[0][1],RX_SHA,"reviewed IRQ RX",61440)
    delta=candidate.pack.machine_delta(elf,d["bl31_disassembly.txt"],old)
    if delta!=json.loads(d["instruction_delta.json"]) or delta["old_words"]!=10915 or delta["new_words"]!=10915 or delta["changed_words"]:
        raise ValueError("BL31 instruction delta")
    review=candidate.rx_review(values["bl31_load0.bin"],segs[0][1],rec,binding)
    if review!=json.loads(d["rx_delta.json"]) or review["changed_bytes"]!=38:
        raise ValueError("RX byte delta")
    values["bl31_load0.bin"]=segs[0][1]
    values["pmufw.elf"]=pmu_elf
    runner,manifest=candidate.derive(old[q.RUNNER],m,values,ELF_SHA,OWNER,BINDING_SHA)
    q.exact(runner,RUNNER_SHA,"reviewed IRQ runner")
    q.exact(d["manifest.json"],MANIFEST_SHA,"reviewed IRQ manifest")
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
            "frames":1024,"hardware_trace":False,"component_profile":True,"control_snapshot":True,"optimized_pmu":True,"singleton_ipi0":True}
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
    mode.add_argument("--run-phase2c-irq-full1024",action="store_true")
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
            print("NPS1_TRACK_A_FULL1024_PHASE2C_IRQ_EXACT_PACKAGE_OFFLINE_PASS")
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
