#!/usr/bin/env python3
"""Timed Track A population: exact offline preflight; cold release locked until reviewed."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time

import m08_option_b_population_xsdb_completion as completion
import m08_option_b_timed_capture as timed
import m08_option_b_track_a_physical as pilot
import m08_option_b_population_loader as loader

q=completion.q
PACK_SHA=completion.PACK_SHA
RUNNER_SHA=completion.RUNNER_SHA
MANIFEST_SHA=completion.MANIFEST_SHA
XSDB_PATH=pilot.XSDB_PATH
COMPLETION_SHA="33b3940e4259ea761c1b914bb1bfae5fe8930b0eb73bf4f6e34ffe9b8fc990cf"
COMPLETION_REV="0fb4412e0aea7591c1eba9bfa0d8da5b4e4340e6"
COMPLETION_BYTES=16818
SMOKE_SHA="f3d3d12a1845e92041da599b273d0c900f27ef120e545779bf53eeb57fda42b2"
PILOT_PHYSICAL_SHA="dce6bce068eaf16031a7eb40266ceb8f46aa7b67a66fea25a6d97cb43073f01b"
PILOT_GUARD_SHA="efead031abf98a7fb986d6344f942f08c0a3b6dec580057f50c01006bc3ca6ec"
ATTEMPT="m08_option_b_population_attempt_"+PACK_SHA+".json"
PREFIX="m08_option_b_population_physical_"
ARCHIVE="original_option_b_population_physical.tar.gz"
PREFLIGHT_PREFIX="m08_option_b_population_cold_preflight_"
PREFLIGHT_ARCHIVE="original_option_b_population_cold_preflight.tar.gz"
OFFLINE="M08_OPTION_B_POPULATION_COLD_PREFLIGHT_ONLY"
SUCCESS="M08_OPTION_B_POPULATION_TIMED_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"
SELF="scripts/m08_option_b_population_physical.py"
TEST="tests/test_m08_option_b_population_physical.py"
# A new reviewed commit must pin the original owner preflight. No CLI override.
REVIEWED_PREFLIGHT_SHA="cf9a5601cbe09e6b73dde0960301c6f742285902fade9adbd7a99a7c3db1e8c5"
HOST_BACKSTOP_SECONDS=1800
UART_LIMIT=loader.UART_LIMIT
HELPERS=tuple(dict.fromkeys((*completion.INPUTS,
    "scripts/m08_option_b_timed_capture.py","scripts/m08_option_b_track_a_physical.py",
    "scripts/m08_application_physical.py","scripts/m08_application_control_phase2d2_physical.py",
    "scripts/m08_application_track_b_selected_trace_physical.py",
    "scripts/m08_m085_boot_integration_review.py")))


def sha(raw):
    return q.sha(raw)


def check_sources(rev):
    for name in (*HELPERS,SELF,TEST):
        v=(q.ROOT/name).read_bytes()
        if v!=q.git_bytes(rev,name):raise ValueError("uncommitted launcher source "+name)
        if name in HELPERS and v!=q.git_bytes(COMPLETION_REV,name):
            raise ValueError("reviewed helper drift "+name)


def validate_completion(raw,d,rev):
    c=q.records(q.exact(raw,COMPLETION_SHA,"reviewed XSDB completion",COMPLETION_BYTES))
    if len(c)!=10 or c["owner_revision.txt"].decode().strip()!=COMPLETION_REV:
        raise ValueError("completion ledger/revision")
    sources={k[7:]:v for k,v in c.items() if k.startswith("inputs/")}
    if set(sources)!=set(completion.INPUTS):raise ValueError("completion source set")
    for name,v in sources.items():
        if v!=q.git_bytes(COMPLETION_REV,name) or v!=q.git_bytes(rev,name) or v!=(q.ROOT/name).read_bytes():
            raise ValueError("completion source drift "+name)
    expected=dict(status=completion.PASS,pack_sha256=PACK_SHA,physical_release=False,
        physical_authorized=False,board_access=False,boot_authorized=False,arm_authorized=False,
        attempt_reserved=False,expected_outputs_staged=False,timing_measured=False,original_replayed=True,
        xsdb_smoke_pass=True,manifest_sha256=MANIFEST_SHA,runner_sha256=RUNNER_SHA,
        debugger_staging_bytes=loader.DDR_BYTES,capture_bytes=loader.CAPTURE_BYTES,frames=1024,
        xsdb_path=XSDB_PATH,xsdb_smoke_sha256=SMOKE_SHA)
    if json.loads(c["result.json"])!=expected or c["original_pack_result.json"]!=d["result.json"] or c["original_pack_manifest.json"]!=d["manifest.json"]:
        raise ValueError("completion scope or original pack mismatch")
    log=q.exact(c["xsdb_smoke.log"],SMOKE_SHA,"actual offline XSDB smoke")
    if log.count(completion.host.SMOKE_MARKER.encode())!=1 or b"Offline XSDB terminal smoke PASS; no board connection attempted." not in log:
        raise ValueError("completion smoke evidence")
    return c


def validate(pack_raw,completion_raw,oracle_raw,rev):
    check_sources(rev)
    d,path=completion.review(pack_raw,rev)
    if path!=XSDB_PATH:raise ValueError("reviewed XSDB path")
    validate_completion(completion_raw,d,rev)
    compact,_=timed.expected(oracle_raw)
    m=json.loads(d["manifest.json"])
    runner=q.exact(d[q.RUNNER],RUNNER_SHA,"population runner")
    bundle={k[len("candidate_bundle/"):]:v for k,v in d.items() if k.startswith("candidate_bundle/")}
    if set(bundle)!={q.BIT,*("payloads/"+name for name in loader.NAMES)}:
        raise ValueError("exact transport-only bundle")
    return d,m,runner,bundle,compact,d["population_uart_gate.tcl"].decode("ascii")


def require_unused_attempt(base):
    path=base/ATTEMPT
    if path.exists() or path.is_symlink():raise ValueError("population attempt already consumed")


def prior_guards(base,rev):
    from m08_m085_boot_integration_review import find_archive
    retained=pilot.prior_guards(base,rev)
    raw=find_archive(base,pilot.ARCHIVE,PILOT_PHYSICAL_SHA).read_bytes()
    d=q.records(q.exact(raw,PILOT_PHYSICAL_SHA,"accepted Track A physical pilot",32586868))
    if len(d)!=174 or len(retained)!=13 or any(d.get(k)!=v for k,v in retained.items()):
        raise ValueError("thirteen historical guard/archive identities")
    path=base/pilot.ATTEMPT
    if path.is_symlink():raise ValueError("pilot guard symlink")
    guard=q.exact(path.read_bytes(),PILOT_GUARD_SHA,"fourteenth consumed guard")
    if guard!=d["attempt.json"]:raise ValueError("pilot guard/archive mismatch")
    return dict(retained,**{"consumed_option_b_track_a_pilot_attempt.json":guard})


def offline_checks(base,rev):
    require_unused_attempt(base)
    retained=prior_guards(base,rev)
    if len(retained)!=14:raise ValueError("fourteen historical guards required")
    smoke=pilot.fresh_xsdb_smoke()
    require_unused_attempt(base)
    return retained,smoke


def record_inputs(session,rev,d):
    names=tuple(dict.fromkeys((*[k[7:] for k in d if k.startswith("inputs/")],*HELPERS,SELF,TEST)))
    for name in names:q.write(session,"inputs/"+name,(q.ROOT/name).read_bytes())
    q.write(session,"owner_revision.txt",(rev+"\n").encode())


def preflight(base,out,prepared,rev):
    d,m,runner,bundle,compact,gate=prepared
    session=out/"receipt";session.mkdir()
    result=dict(status="INCOMPLETE",physical_authorized=False,board_access=False,
        attempt_reserved=False,physical_release=False,boot_authorized=False,arm_authorized=False,
        expected_outputs_staged=False,release_reviewed=REVIEWED_PREFLIGHT_SHA is not None,
        pack_sha256=PACK_SHA,completion_sha256=COMPLETION_SHA,runner_sha256=RUNNER_SHA,
        manifest_sha256=MANIFEST_SHA,oracle_sha256=timed.ORACLE_SHA,compact_sha256=sha(compact),
        frames=1024,debugger_staging_bytes=loader.DDR_BYTES,capture_bytes=loader.CAPTURE_BYTES,
        host_backstop_seconds=HOST_BACKSTOP_SECONDS)
    try:
        record_inputs(session,rev,d)
        q.write(session,"manifest.json",d["manifest.json"])
        q.write(session,q.RUNNER,runner)
        q.syntax_check(runner,session)
        retained,smoke=offline_checks(base,rev)
        for name,v in retained.items():q.write(session,name,v)
        q.write(session,"fresh_xsdb_smoke.log",smoke)
        result.update(status=OFFLINE,historical_guards_verified=14,xsdb_smoke_pass=True,
            xsdb_path=XSDB_PATH,xsdb_smoke_sha256=sha(smoke),attempt_already_consumed=False)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"result.json",result);q.seal(out,PREFLIGHT_ARCHIVE)
    print(json.dumps(result,indent=2));print(out/PREFLIGHT_ARCHIVE)
    return 0 if result["status"]==OFFLINE else 1


def require_release(raw):
    if REVIEWED_PREFLIGHT_SHA is None:
        raise ValueError("physical release LOCKED: original owner cold preflight and exact-head CI review required")
    if raw is None:raise ValueError("reviewed preflight original required")
    d=q.records(q.exact(raw,REVIEWED_PREFLIGHT_SHA,"reviewed cold preflight"))
    r=json.loads(d["result.json"])
    if (r.get("status")!=OFFLINE or r.get("historical_guards_verified")!=14 or r.get("xsdb_smoke_pass") is not True or
        any(r.get(k) is not False for k in ("physical_authorized","board_access","attempt_reserved","physical_release","boot_authorized","arm_authorized","expected_outputs_staged","attempt_already_consumed")) or
        (r.get("pack_sha256"),r.get("completion_sha256"),r.get("runner_sha256"),r.get("manifest_sha256"),r.get("oracle_sha256"),r.get("compact_sha256"))!=
        (PACK_SHA,COMPLETION_SHA,RUNNER_SHA,MANIFEST_SHA,timed.ORACLE_SHA,timed.COMPACT_SHA)):
        raise ValueError("reviewed preflight scope")
    return d


def reserve(base,out,rev,release_raw):
    require_release(release_raw)
    record=dict(pack_sha256=PACK_SHA,completion_sha256=COMPLETION_SHA,preflight_sha256=REVIEWED_PREFLIGHT_SHA,
        runner_sha256=RUNNER_SHA,manifest_sha256=MANIFEST_SHA,oracle_sha256=timed.ORACLE_SHA,
        owner_revision=rev,session=str(out),operator_approved_cold_population=True,frames=1024,
        trace_cap=1,trace_mode=0,exchanges_per_live=96)
    path=base/ATTEMPT
    with path.open("x") as f:
        json.dump(record,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    fd=os.open(base,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return path.read_bytes()


def decode_uart(raw):
    if len(raw)>UART_LIMIT:raise ValueError("UART extent")
    lines=raw.splitlines()
    begin=b"M08_OPTION_B_CAPTURE_BEGIN";end=b"M08_OPTION_B_CAPTURE_END"
    if lines.count(begin)!=1 or lines.count(end)!=1:raise ValueError("capture envelope")
    a,b=lines.index(begin),lines.index(end)
    if b-a!=1345:raise ValueError("capture line count")
    rows=lines[a+1:b]
    if any(re.fullmatch(rb"[0-9a-f]{128}",row) is None for row in rows):
        raise ValueError("capture hex line")
    observed=bytes.fromhex(b"".join(rows).decode("ascii"))
    if len(observed)!=loader.CAPTURE_BYTES:raise ValueError("capture byte extent")
    return observed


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



def execute(base,out,archive,supplement,oracle_raw,release_raw,uart,prepared,rev):
    release=require_release(release_raw)
    import m08_application_physical as physical
    d,m,runner,bundle,compact,gate=prepared
    retained,smoke=offline_checks(base,rev)
    if any(release.get(n)!=v for n,v in retained.items()):
        raise ValueError("reviewed prior guards changed")
    uart=physical.uart_preflight(uart)
    session=out/"receipt";session.mkdir()
    result=dict(status="INCOMPLETE_OR_FAILED",host_complete=False,physical_ddr_verified=False,
        arm_observed=None,attempt_reserved=False,physical_acceptance=False,allocation_release_authorized=False,
        timing_measured=False,expected_outputs_staged=False)
    try:
        record_inputs(session,rev,d)
        q.write(session,"accepted_"+completion.PACK_ARCHIVE,archive.read_bytes())
        q.write(session,"accepted_"+completion.ARCHIVE,supplement.read_bytes())
        q.write(session,"accepted_"+PREFLIGHT_ARCHIVE,release_raw)
        q.write(session,"fresh_xsdb_smoke.log",smoke)
        for name,v in retained.items():q.write(session,name,v)
        q.write(session,"manifest.json",d["manifest.json"])
        q.write(session,q.RUNNER,runner);q.syntax_check(runner,session)
        for name,v in bundle.items():q.write(session,"verified_bundle/"+name,v)
        def before_launch():
            guard=reserve(base,out,rev,release_raw)
            result["attempt_reserved"]=True
            q.write(session,"attempt.json",guard)
        ok=run_host(session,uart,before_launch)
        if (session/"uart.log").is_file():
            raw=(session/"uart.log").read_bytes()
            if b"NBO1 op=3 rc=0 state=3 " in raw:result["arm_observed"]=True
        if not ok:raise ValueError("host incomplete; preserve evidence")
        result["host_complete"]=True
        pilot.check_staged(session,bundle,m);result["physical_ddr_verified"]=True
        pilot.uart_structure(raw,gate)
        observed=decode_uart(raw)
        q.write(session,"observed_capture.bin",observed)
        print("Capture complete. Power off now; host-only numerical/timing review.",flush=True)
        q.write(session,"host_only_population_oracle.json",oracle_raw)
        checked=timed.compare(observed,compact)
        q.put_json(session,"timed_capture_comparison.json",checked)
        result.update(status=SUCCESS,arm_observed=True,timing_measured=True,
            **{k:v for k,v in checked.items() if k!="service_ns"})
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"application_session_result.json",result)
        q.seal(out,ARCHIVE);print(json.dumps(result,indent=2));print(out/ARCHIVE)
        print("Power off the KV260; do not retry.",flush=True)
    return 0 if result["status"]==SUCCESS else 1


def original(base,path,name):
    actual=path.resolve(strict=True)
    if path.is_symlink() or actual.parent.parent!=base or actual.name!=name or not actual.is_file():
        raise ValueError("exact original owner evidence required: "+name)
    return actual


def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only",action="store_true")
    mode.add_argument("--run-population",action="store_true")
    p.add_argument("--pack",type=Path,required=True)
    p.add_argument("--completion",type=Path,required=True)
    p.add_argument("--oracle",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--preflight",type=Path)
    p.add_argument("--approve-cold-population",action="store_true")
    p.add_argument("--uart",type=Path,default=Path("/dev/ttyUSB1"))
    a=p.parse_args()
    try:
        if a.run_population:
            if REVIEWED_PREFLIGHT_SHA is None:require_release(None)
            if not a.approve_cold_population or a.preflight is None:
                raise ValueError("explicit cold CLI approval and reviewed preflight required")
        elif a.approve_cold_population or a.preflight is not None:
            raise ValueError("offline mode only")
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=original(base,a.pack,completion.PACK_ARCHIVE)
        supplement=original(base,a.completion,completion.ARCHIVE)
        oracle=original(base,a.oracle,"population_oracle.json")
        release_raw=None
        if a.run_population:
            release_raw=original(base,a.preflight,PREFLIGHT_ARCHIVE).read_bytes()
            require_release(release_raw)
        out=a.out.resolve(strict=True)
        prefix=PREFLIGHT_PREFIX if a.verify_only else PREFIX
        if a.out.is_symlink() or out.parent!=base or not out.name.startswith(prefix) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh exclusive output required")
        rev=q.current_revision()
        oracle_raw=oracle.read_bytes()
        prepared=validate(archive.read_bytes(),supplement.read_bytes(),oracle_raw,rev)
        if a.verify_only:return preflight(base,out,prepared,rev)
        return execute(base,out,archive,supplement,oracle_raw,release_raw,a.uart,prepared,rev)
    except (Exception,KeyboardInterrupt) as exc:
        print("Population cold gate refused:",exc,file=sys.stderr);return 1


if __name__=="__main__":raise SystemExit(main())
