#!/usr/bin/env python3
"""Guarded Track A one-shot physical launcher; locked until exact preflight review."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import time

import m08_option_b_guarded_cold_preflight as g
import m08_application_physical as physical

q=g.q
XSDB_PATH=g.pilot.XSDB_PATH
HOST_BACKSTOP_SECONDS=g.transport.HOST_BACKSTOP_SECONDS
UART_LIMIT=g.UART_LIMIT
# Only a subsequent reviewed commit may pin the actual original preflight.
# Never accept operator-supplied hashes or reuse a consumed guard.
REVIEWED_PREFLIGHT_SHA="d80abd05d8bcf4d0955e9667950fe3c530986ffb224ac6741fc5b6864ecff3c4"
REVIEWED_PREFLIGHT_REV="792bfcf53e1e16feeeacf06c63020c916d7c65a1"
ARCHIVE="original_option_b_guarded_population_physical.tar.gz"
PREFIX="m08_option_b_guarded_population_physical_"
SUCCESS="M08_OPTION_B_GUARDED_POPULATION_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"
SELF="scripts/m08_option_b_guarded_physical.py"
TEST="tests/test_m08_option_b_guarded_physical.py"


def admitted(raw,rev):
    g.need(REVIEWED_PREFLIGHT_SHA is not None and REVIEWED_PREFLIGHT_REV is not None,
           "physical release LOCKED: exact owner preflight and release CI review required")
    d=q.records(q.exact(raw,REVIEWED_PREFLIGHT_SHA,"reviewed guarded cold preflight"))
    g.need(d["owner_revision.txt"].decode().strip()==REVIEWED_PREFLIGHT_REV,"preflight revision")
    qnames={k[7:] for k in d if k.startswith("inputs/")}
    g.need(qnames==set(g.INPUTS),"reviewed source set")
    for name in g.INPUTS:
        old=d["inputs/"+name];current=(q.ROOT/name).read_bytes()
        g.need(old==q.git_bytes(REVIEWED_PREFLIGHT_REV,name) and current==q.git_bytes(rev,name),
               "reviewed source provenance "+name)
        if name!=SELF:g.need(current==old,"reviewed helper drift "+name)
    r=json.loads(d["result.json"])
    g.need(r.get("status")==g.PASS and "error" not in r and all(r.get(k) is True for k in
        ("native_replayed","loader_derived","synthetic_gate_pass","xsdb_smoke_pass")) and
        all(r.get(k) is False for k in ("physical_release","physical_authorized","board_access",
        "boot_authorized","arm_authorized","attempt_reserved","expected_outputs_staged","timing_measured",
        "release_reviewed")) and
        (r.get("native_sha256"),r.get("binding_sha256"),r.get("historical_guards_verified"),
         r.get("debugger_staging_bytes"),r.get("capture_bytes"),r.get("frames"),r.get("new_guard_name"))==
        (g.NATIVE_SHA,g.BINDING_SHA,18,g.DDR_BYTES,g.CAPTURE_BYTES,1024,g.ATTEMPT),"preflight scope")
    values,inv,base=g.accepted_native(d["accepted_native.tar.gz"],rev)
    runner,rows,gate,bundle=g.derive(d["prior_"+q.RUNNER],d["prior_manifest.json"],values,inv)
    m=json.loads(d["manifest.json"])
    g.need(d[q.RUNNER]==runner and d["guarded_uart_gate.tcl"]==gate.encode() and
        q.sha(runner)==r["runner_sha256"]==m["runner_sha256"] and
        q.sha(d["manifest.json"])==r["manifest_sha256"] and rows==m["payloads"] and
        m["bitstream_sha256"]==q.sha(values["nbo1_option_b.bit"]) and
        m["physical_authorized"] is False and m["expected_outputs_staged"] is False,
        "reviewed runner and manifest")
    g.need(bundle=={k[17:]:v for k,v in d.items() if k.startswith("candidate_bundle/")},
           "reviewed transport bundle")
    prefix=runner.split(b"if {[catch {m085_run} reason options]} {")
    g.need(len(prefix)==2 and d["definitions_only.tcl"]==prefix[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n'
           and d["tcl_syntax_stdout.txt"]==b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" and
           not d["tcl_syntax_stderr.txt"],"reviewed Tcl syntax")
    g.need(d["fresh_xsdb_smoke.log"].count(b"M085_XSDB_TERMINAL_SMOKE_PASS")==1 and
           r["xsdb_path"]==XSDB_PATH,"reviewed smoke")
    return d,m,runner,gate,bundle,base


def reserve(base,rev,out,raw):
    g.need(REVIEWED_PREFLIGHT_SHA is not None and q.sha(raw)==REVIEWED_PREFLIGHT_SHA,
           "exact reviewed release required")
    g.unused(base)
    record=dict(native_sha256=g.NATIVE_SHA,preflight_sha256=REVIEWED_PREFLIGHT_SHA,
        binding_sha256=g.BINDING_SHA,owner_revision=rev,session=str(out),
        operator_approved_cold_population=True,frames=1024,trace_cap=1,trace_mode=0,
        exchanges_per_live=96,capture_bytes=g.CAPTURE_BYTES)
    path=base/g.ATTEMPT
    with path.open("x") as f:
        json.dump(record,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    fd=os.open(base,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return path.read_bytes()


def run_host(session,uart,before_launch):
    import m08_m085_startup_physical_session as host
    import m08_application_control_phase2d2_physical as previous
    import m08_m085_qualified_physical_session as q
    result=dict(status="INCOMPLETE_OR_FAILED",xsdb_started=False,xsdb_exit_code=None,
        physical_acceptance=False,allocation_release_authorized=False)
    proc=None;master=None
    try:
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=XSDB_PATH:raise ValueError("exact reviewed XSDB required")
        with host.exclusive_uart(uart) as fd, (session/"prelaunch_uart.bin").open("xb+") as pre, \
                (session/"uart.log").open("xb") as serial, (session/"xsdb.log").open("xb") as terminal:
            result.update(uart_device=str(uart.resolve()),capture_pid=os.getpid(),exclusive_uart=True)
            result["prelaunch_initial_nul_bytes"]=previous.recovery_quiet_preflight(fd,pre)
            result["prelaunch_quiet_pass"]=True
            host.require_users(uart.resolve(),{os.getpid()})
            before_launch()
            env=dict(os.environ,BUNDLE=str(session/"verified_bundle"),SESSION=str(session))
            proc,master=host.launch_terminal([xsdb,str(session/q.RUNNER)],env)
            result.update(xsdb_started=True,xsdb_terminal="dedicated_controlling_pty")
            terminal_open=True;deadline=time.monotonic()+HOST_BACKSTOP_SECONDS
            while proc.poll() is None:
                if time.monotonic()>=deadline:raise RuntimeError("host deadline; power off")
                host.capture(fd,serial,.05)
                if serial.tell()>UART_LIMIT:raise RuntimeError("UART extent; power off")
                if terminal_open:terminal_open=host.drain_terminal(master,terminal,0)
            result["xsdb_exit_code"]=proc.returncode
            host.finish_terminal(master,terminal)
            deadline=time.monotonic()+.3
            while time.monotonic()<deadline:
                host.capture(fd,serial,max(0,min(.1,deadline-time.monotonic())))
            if proc.returncode or serial.tell()>UART_LIMIT:raise RuntimeError("XSDB failure or UART extent; power off")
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
        print("Power off the KV260. Preserve original evidence; no retry.",flush=True)
    return result["status"]=="HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED"



def execute(base,out,raw,uart,rev,prepared):
    d,m,runner,gate,bundle,boot=prepared
    g.unused(base)
    retained=g.historical(base,rev)
    g.need(len(retained)==18 and all(d.get(k)==v for k,v in retained.items()),"reviewed historical guards")
    capture,oracle,pixels,stats=g.reference(g.find_archive(base,g.transport.ARCHIVE,g.BASE_SHA).read_bytes(),boot)
    g.need((capture,oracle,pixels)==(d["host_only_baseline_capture.bin"],
           d["host_only_population_oracle.json"],d["host_only_pixels.bin"]),"reviewed host-only reference")
    smoke=g.pilot.fresh_xsdb_smoke()
    uart=physical.uart_preflight(uart)
    session=out/"receipt";session.mkdir()
    result=dict(status="INCOMPLETE_OR_FAILED",host_complete=False,physical_ddr_verified=False,
        arm_observed=None,attempt_reserved=False,physical_acceptance=False,allocation_release_authorized=False,
        timing_measured=False,expected_outputs_staged=False)
    try:
        for name in g.INPUTS:q.write(session,"inputs/"+name,(q.ROOT/name).read_bytes())
        q.write(session,"owner_revision.txt",(rev+"\n").encode())
        q.write(session,"accepted_"+g.ARCHIVE,raw)
        q.write(session,"fresh_xsdb_smoke.log",smoke)
        for name,v in retained.items():q.write(session,name,v)
        q.write(session,"manifest.json",d["manifest.json"]);q.write(session,q.RUNNER,runner)
        q.syntax_check(runner,session)
        for name,v in bundle.items():q.write(session,"verified_bundle/"+name,v)
        def before_launch():
            g.need(g.historical(base,rev)==retained,"historical guard drift")
            guard=reserve(base,rev,out,raw)
            result["attempt_reserved"]=True
            q.write(session,"attempt.json",guard)
        ok=run_host(session,uart,before_launch)
        if (session/"uart.log").is_file():
            uart_raw=(session/"uart.log").read_bytes()
            if b"NBO1 op=3 rc=0 state=3 " in uart_raw:result["arm_observed"]=True
        g.need(ok,"host incomplete; preserve evidence")
        result["host_complete"]=True
        g.pilot.check_staged(session,bundle,m);result["physical_ddr_verified"]=True
        g.pilot.uart_structure(uart_raw,gate)
        observed=g.decode_uart(uart_raw);q.write(session,"observed_capture.bin",observed)
        print("Capture complete. Power off now; host-only counter and numerical review.",flush=True)
        checked=g.compare(observed,capture,pixels)
        q.put_json(session,"guarded_capture_comparison.json",checked)
        result.update(status=SUCCESS,arm_observed=True,timing_measured=True,
            **{k:v for k,v in checked.items() if k!="frames"})
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"application_session_result.json",result)
        q.seal(out,ARCHIVE);print(json.dumps(result,indent=2));print(out/ARCHIVE)
        print("Power off the KV260; do not retry.",flush=True)
    return 0 if result["status"]==SUCCESS else 1


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--preflight",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--uart",type=Path,required=True)
    ap.add_argument("--approve-cold-population",action="store_true")
    a=ap.parse_args()
    try:
        g.need(REVIEWED_PREFLIGHT_SHA is not None,"physical release LOCKED: exact owner preflight required")
        g.need(a.approve_cold_population,"explicit operator cold approval required")
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        out=a.out.resolve(strict=True);original=a.preflight.resolve(strict=True)
        g.need(not a.out.is_symlink() and not a.preflight.is_symlink() and out.parent==base and
            out.name.startswith(PREFIX) and out.is_dir() and not any(out.iterdir()) and
            original.parent.parent==base and original.name==g.ARCHIVE,"fresh output and original preflight required")
        raw=original.read_bytes();rev=q.current_revision()
        prepared=admitted(raw,rev)
        return execute(base,out,raw,a.uart,rev,prepared)
    except (Exception,KeyboardInterrupt) as exc:
        print("Guarded cold gate refused:",exc,file=sys.stderr);return 1


if __name__=="__main__":raise SystemExit(main())
