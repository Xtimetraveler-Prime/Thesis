#!/usr/bin/env python3
"""One cold repaired Track B correctness pilot; exact reviewed preflight only."""
import argparse
import json
import os
from pathlib import Path
import sys

import m08_option_b_track_b_rmw_preflight as f
import m08_application_physical as physical

c,q,p,old=f.c,f.q,f.p,f.old
SELF="scripts/m08_option_b_track_b_rmw_physical.py"
TEST="tests/test_m08_option_b_track_b_rmw_physical.py"
INPUTS=tuple(dict.fromkeys((*f.INPUTS,SELF,TEST)))
PREFLIGHT=("2d6e49302a14fa86947a91d0775c6d08c6168cf59a73a206699c65a494a65504",348063,172)
PREFLIGHT_REV="b59eefb4b6e5cdeb332499b65af87d6750d78beb"
PREFIX="m08_option_b_track_b_rmw_physical_"
ARCHIVE="original_option_b_track_b_rmw_physical.tar.gz"
SUCCESS="M08_OPTION_B_TRACK_B_RMW_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"
ATTEMPT=f.ATTEMPT
SMOKE_MARKER=b"M085_XSDB_TERMINAL_SMOKE_PASS"


def reviewed_gate(raw,rev,prepared):
    """No target access, no guard reservation. Recheck exact immutable receipt."""
    a=c.records(raw,PREFLIGHT)
    c.require(a["owner_revision.txt"]== (PREFLIGHT_REV+"\n").encode(),"reviewed preflight revision")
    c.require({k[7:] for k in a if k.startswith("inputs/")}==set(f.INPUTS),"preflight source set")
    for name in f.INPUTS:
        c.require(a["inputs/"+name]==q.git_bytes(PREFLIGHT_REV,name)==q.git_bytes(rev,name)==(q.ROOT/name).read_bytes(),"preflight source drift "+name)
    for name in (SELF,TEST):
        c.require((q.ROOT/name).read_bytes()==q.git_bytes(rev,name),"uncommitted release input "+name)
    d,m,runner,bundle,reference=prepared
    r=json.loads(a["result.json"])
    expected=dict(status=f.PASS,physical_authorized=False,physical_release=False,board_access=False,
        boot_authorized=False,arm_authorized=False,attempt_reserved=False,release_reviewed=False,
        expected_outputs_staged=False,prepare_sha256=f.PIN[0],runner_sha256=f.RUNNER,
        manifest_sha256=f.MANIFEST,historical_guards_verified=16,attempt_already_consumed=False,
        xsdb_smoke_pass=True,binding_sha256=f.prep.BINDING,bl31_sha256=f.ELF,
        debugger_staging_bytes=p.DDR_BYTES,capture_bytes=630308,exchanges_per_live=96,
        new_guard_name=ATTEMPT,host_backstop_seconds=old.HOST_BACKSTOP_SECONDS,uart_limit=old.UART_LIMIT)
    c.require(r==expected,"reviewed preflight result scope")
    c.require(a["original_prepare_result.json"]==d["result.json"] and a["manifest.json"]==d["manifest.json"]
              and a[q.RUNNER]==runner and c.sha(runner)==f.RUNNER
              and c.sha(a["manifest.json"])==f.MANIFEST and json.loads(a["manifest.json"])==m
              and len(reference)==630308 and c.sha(reference)==c.ORACLE,"reviewed preflight package mismatch")
    replay=a["accepted_trained_axi_replay.json"]
    c.require(replay==d["originals/replay.json"] and c.sha(replay)==c.REPLAY,"repaired trained replay identity")
    old.replay_report(replay)
    prefix=runner.split(b"if {[catch {m085_run} reason options]} {")
    c.require(len(prefix)==2 and a["definitions_only.tcl"]==prefix[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n'
              and a["tcl_syntax_stdout.txt"]==b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" and not a["tcl_syntax_stderr.txt"],"reviewed Tcl syntax proof")
    c.require(a["fresh_xsdb_smoke.log"].count(SMOKE_MARKER)==1,"reviewed XSDB smoke")
    return a


def check_guards(base,rev,failed,admitted):
    f.unused(base)
    guards=f.retained_guards(base,rev,failed)
    c.require(len(guards)==16 and all(admitted.get(k)==v for k,v in guards.items()),
              "historical guards changed since reviewed preflight")
    f.unused(base)
    return guards


def reserve(base,out,rev,preflight):
    """Exclusive persistent guard; never erase it, including after launch failure."""
    c.require((c.sha(preflight),len(preflight))==PREFLIGHT[:2],"exact reviewed preflight required")
    f.unused(base)
    record=dict(prepare_sha256=f.PIN[0],runner_sha256=f.RUNNER,manifest_sha256=f.MANIFEST,
        trained_replay_sha256=c.REPLAY,preflight_sha256=PREFLIGHT[0],owner_revision=rev,session=str(out),
        operator_approved_cold_nbo1=True,hidden=1000,ordinal=0,frames=1,hardware_trace=True,exchanges_per_live=96)
    path=base/ATTEMPT
    with path.open("x") as file:
        json.dump(record,file,indent=2);file.write("\n");file.flush();os.fsync(file.fileno())
    fd=os.open(base,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return path.read_bytes()


def execute(base,out,prepare,preflight,failed,uart,rev):
    session=out/"receipt";session.mkdir()
    result=dict(status="INCOMPLETE_OR_FAILED",host_complete=False,physical_ddr_verified=False,
        arm_observed=None,attempt_reserved=False,physical_acceptance=False,allocation_release_authorized=False,
        timing_measured=False)
    try:
        prepared=f.validate(prepare,rev)
        d,m,runner,bundle,reference=prepared
        admitted=reviewed_gate(preflight,rev,prepared)
        guards=check_guards(base,rev,failed,admitted)
        smoke=old.fresh_xsdb_smoke()
        f.unused(base)
        for name in INPUTS:q.write(session,"inputs/"+name,(q.ROOT/name).read_bytes())
        q.write(session,"owner_revision.txt",(rev+"\n").encode())
        q.write(session,"accepted_"+f.prep.ARCHIVE,prepare)
        q.write(session,"accepted_cold_preflight.tar.gz",preflight)
        q.write(session,"accepted_trained_axi_replay.json",admitted["accepted_trained_axi_replay.json"])
        q.write(session,"fresh_xsdb_smoke.log",smoke)
        for name,value in guards.items():q.write(session,name,value)
        q.write(session,"manifest.json",d["manifest.json"])
        q.write(session,q.RUNNER,runner);q.syntax_check(runner,session)
        for name,value in bundle.items():q.write(session,"verified_bundle/"+name,value)
        uart=physical.uart_preflight(uart)
        def before_launch():
            # Called by the unchanged host only after exclusive quiet UART.
            c.require(check_guards(base,rev,failed,admitted)==guards,"historical guard drift")
            guard=reserve(base,out,rev,preflight)
            result["attempt_reserved"]=True
            q.write(session,"attempt.json",guard)
        ok=old.run_host(session,uart,before_launch)
        if (session/"uart.log").is_file():
            raw=(session/"uart.log").read_bytes()
            if b"NBO1 op=3 rc=0 state=3 " in raw:result["arm_observed"]=True
        if not ok:raise ValueError("host incomplete; preserve evidence")
        result["host_complete"]=True
        old.check_staged(session,bundle,m);result["physical_ddr_verified"]=True
        old.uart_structure(raw,p.GATE)
        observed=p.cap.decode_uart(raw)
        q.write(session,"observed_capture.bin",observed)
        print("Capture complete. Power off now; host-only numerical review.",flush=True)
        checked=p.cap.compare_capture(observed,reference)
        q.put_json(session,"capture_comparison.json",checked)
        result.update(status=SUCCESS,arm_observed=True,**{k:checked[k] for k in ("bytes","sha256","matched_rows","matched_fields")})
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
        # A failed receipt write must not conceal a persistent reservation.
        if (base/ATTEMPT).exists() or (base/ATTEMPT).is_symlink():
            result["attempt_guard_present"]=True
    finally:
        q.put_json(session,"application_session_result.json",result);q.seal(out,ARCHIVE)
        print(json.dumps(result,indent=2));print(out/ARCHIVE)
        print("Power off the KV260; preserve original evidence. Do not retry.",flush=True)
    return 0 if result["status"]==SUCCESS else 1


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-nbo1",action="store_true",required=True)
    ap.add_argument("--approve-cold-nbo1",action="store_true",required=True)
    for name in ("prepare","preflight","failed","out","uart"):ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        out=a.out.resolve(strict=True)
        c.require(not a.out.is_symlink() and out.parent==base and out.name.startswith(PREFIX)
                  and out.is_dir() and not any(out.iterdir()),"fresh M08 physical output required")
        for path,name in ((a.prepare,f.prep.ARCHIVE),(a.preflight,f.ARCHIVE),(a.failed,old.ARCHIVE)):
            c.require(path.is_file() and not path.is_symlink() and path.resolve().parent.parent==base
                      and path.name==name,"original M08 archive required: "+name)
        f.unused(base)
        return execute(base,out,a.prepare.read_bytes(),a.preflight.read_bytes(),a.failed.read_bytes(),a.uart,q.current_revision())
    except (Exception,KeyboardInterrupt) as exc:
        print("Repaired NBO1 cold gate refused:",exc,file=sys.stderr)
        print("Power off the KV260; do not retry.",file=sys.stderr)
        return 1


if __name__=="__main__":raise SystemExit(main())
