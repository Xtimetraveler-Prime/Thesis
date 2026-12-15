#!/usr/bin/env python3
"""One supervised cold Test3 using the independently accepted pack.

No rearm, retry, flash, post-release debugger target access or allocation
release. The operator must preserve cooling and power off on completion
or any fault. Host completion and numerical parity are not independent
physical acceptance or measured bus counts.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys

import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
import m08_m085_test3_pack as pack
import m08_m085_test3_uart_review as uart_review

ROOT=q.ROOT
PACK_REV="cd42423fcedf25266d642ab284219f3da515a661"
PACK_SHA="d9e12f9f39f9e0c53332a4185a04cfbd9799ed05e64552bb17d68b66754aee7e"
PACK_BYTES=11745587
MANIFEST_SHA="192391eb628104bb11ae6ec63b7f7181369ac1f86df5170c7268ef5509606066"
RUNNER_SHA="e239dab1ebd3bfe03a6613b81c09636b40c76c85d1a54ccf6d7b2fe169917041"
XSDB_PATH="/home/dna/Vivado/2025.2/Vivado/bin/xsdb"
SELF="scripts/m08_m085_test3_physical_session.py"
TEST="tests/test_m08_m085_test3_physical_session.py"
EXTRA=(SELF,TEST,"src/neuromorphic_accelerator_v1/__init__.py")
ATTEMPT_NAME="m08_m085_test3_attempt_"+PACK_SHA+".json"

def verify_sources(data,rev):
    inputs={k.removeprefix("inputs/"):v for k,v in data.items() if k.startswith("inputs/")}
    if len(inputs)!=55 or set(inputs)!=set(pack.INPUTS):
        raise ValueError("Test3 preflight input set changed")
    for name,raw in inputs.items():
        if raw!=q.git_bytes(PACK_REV,name) or raw!=q.git_bytes(rev,name) or raw!=(ROOT/name).read_bytes():
            raise ValueError("Test3 input drift: "+name)
    for name in EXTRA:
        if (ROOT/name).read_bytes()!=q.git_bytes(rev,name):
            raise ValueError("uncommitted Test3 launcher input: "+name)
    init=EXTRA[-1]
    if (ROOT/init).read_bytes()!=q.git_bytes(PACK_REV,init):
        raise ValueError("oracle package initializer changed")

def validate(raw,rev):
    q.exact(raw,PACK_SHA,"accepted Test3 pack",PACK_BYTES)
    data=q.records(raw)
    if len(data)!=76 or data["owner_revision.txt"].decode().strip()!=PACK_REV:
        raise ValueError("unexpected Test3 preflight ledger/revision")
    result=json.loads(data["result.json"])
    manifest=json.loads(q.exact(data["manifest.json"],MANIFEST_SHA,"Test3 manifest"))
    if (result.get("status")!=pack.PASS or result.get("stage")!="COMPLETE" or
        result.get("xsdb_smoke_pass") is not True or result.get("recovered_bl31") is not True or
        result.get("board_access") is not False or result.get("bitstream_created") is not False or
        result.get("payloads")!=8 or result.get("manifest_sha256")!=MANIFEST_SHA or
        result.get("xsdb_path")!=XSDB_PATH or manifest.get("owner_revision")!=PACK_REV or
        manifest.get("contains_conditional_arm") is not True):
        raise ValueError("not accepted offline Test3 preflight")
    for obj in (manifest,result):
        if (obj.get("profile")!=pack.PROFILE or obj.get("runner_sha256")!=RUNNER_SHA or
            obj.get("bitstream_sha256")!=q.BIT_SHA or obj.get("bl31_sha256")!=pack.ELF_SHA or
            obj.get("pmu_sha256")!=pack.PMU_SHA or obj.get("debugger_staging_bytes")!=pack.DDR_BYTES or
            any(obj.get(k) is not False for k in ("arm_enabled","physical_release","boot_authorized"))):
            raise ValueError("Test3 package identity or preflight flags")
    verify_sources(data,rev)
    native,segs=pack.native_records(data["reviewed_original_test3_tfa_native.tar.gz"],rev)
    prior=q.validate_pack(data["accepted_original_qualified_pack.tar.gz"])
    q.verify_sources(prior,rev)
    old_rows,rows,payloads=pack.make_payloads(prior,native,segs)
    if list(rows.values())!=manifest["payloads"] or data["bl31.elf"]!=native["bl31.elf"]:
        raise ValueError("Test3 manifest/ELF differs from native source")
    for name,expected in payloads.items():
        if data["payloads/"+name]!=expected:raise ValueError("Test3 payload mismatch: "+name)
    if data[q.BIT]!=prior[q.BIT] or data["original_"+q.RUNNER]!=prior[q.RUNNER]:
        raise ValueError("Test3 unchanged bit/original runner mismatch")
    derived=pack.derive_runner(prior[q.RUNNER],(ROOT/q.STAGE).read_bytes(),
                   (ROOT/pack.OLD_GATE).read_bytes(),(ROOT/pack.GATE).read_bytes(),old_rows,rows)
    if q.exact(derived,RUNNER_SHA,"derived Test3 runner")!=data[q.RUNNER]:
        raise ValueError("Test3 runner differs from independently derived source")
    defs=derived.split(b"if {[catch {m085_run} reason options]} {")
    if (len(defs)!=2 or data["definitions_only.tcl"]!=defs[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n' or
        data["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or
        data["tcl_syntax_stderr.txt"]):
        raise ValueError("Test3 Tcl smoke evidence mismatch")
    smoke=data["xsdb_smoke.log"]
    if smoke.count(host.SMOKE_MARKER.encode())!=1 or smoke.count(
            b"Offline XSDB terminal smoke PASS; no board connection attempted.")!=1:
        raise ValueError("Test3 actual XSDB smoke evidence mismatch")
    xsdb=shutil.which("xsdb")
    if not xsdb or str(Path(xsdb).resolve())!=XSDB_PATH:
        raise ValueError("XSDB executable changed since accepted owner smoke")
    return data

def reserve_attempt(base,out,rev):
    """Exclusive persistent one-use receipt before any UART/XSDB access.

    Even failed preparation/launch consumes the attempt. Preserve this file
    on failures; no deletion/reset command or caller override is provided.
    """
    p=base/ATTEMPT_NAME
    with p.open("x") as f:
        json.dump({"profile":pack.PROFILE,"pack_sha256":PACK_SHA,
                   "owner_revision":rev,"session":str(out),
                   "operator_approved_cold_test3":True},f,indent=2)
        f.write("\n")
    return p.read_bytes()

def prepare(data,raw,session,rev,attempt):
    for name in (*pack.INPUTS,*EXTRA):
        q.write(session,"inputs/"+name,(ROOT/name).read_bytes())
    q.write(session,"owner_revision.txt",(rev+"\n").encode())
    q.write(session,"attempt.json",attempt)
    q.write(session,"accepted_original_test3_pack_preflight.tar.gz",raw)
    for name in ("manifest.json","original_"+q.RUNNER,q.RUNNER):
        q.write(session,name,data[name])
    q.syntax_check(data[q.RUNNER],session)
    # The actual debugger uses a private immutable-by-convention copy of
    # exact archive bytes; the Tcl independently hashes every file again.
    for name in (q.BIT,*("payloads/"+r["name"] for r in json.loads(data["manifest.json"])["payloads"])):
        q.write(session,"verified_bundle/"+name,data[name])
    return {"profile":pack.PROFILE,"pack_sha256":PACK_SHA,"manifest_sha256":MANIFEST_SHA,
            "runner_sha256":RUNNER_SHA,"bitstream_sha256":q.BIT_SHA,
            "bl31_sha256":pack.ELF_SHA,"pmu_sha256":pack.PMU_SHA,
            "debugger_staging_bytes":pack.DDR_BYTES,"contains_conditional_arm":True,
            "cold_test3_operator_approved":True,"actual_arm_state":"requires_uart_review",
            "allocation_release_authorized":False}

def physical(base,archive,out,uart):
    rev=q.current_revision()
    raw=archive.read_bytes()
    data=validate(raw,rev)
    # All offline checks before consuming the one-shot attempt. From this
    # point onward any failure is terminal until independent review.
    attempt=reserve_attempt(base,out,rev)
    session=out/"receipt";session.mkdir()
    result={"status":"INCOMPLETE_OR_FAILED","profile":pack.PROFILE,
            "host_complete":False,"arm_observed":None,"physical_ddr_verified":False,
            "allocation_release_authorized":False,"physical_release":False}
    try:
        rc=host.run(archive,session,uart,
            prepare_session=lambda path,root:prepare(data,raw,root,rev,attempt),
            execution_bundle=session/"verified_bundle")
        if rc!=0:
            raise ValueError("host session failed; preserve original evidence; no retry")
        result["host_complete"]=True
        reviewed,captured=uart_review.review((session/"uart.log").read_bytes())
        q.write(session,"commission_capture.bin",captured)
        q.put_json(session,"uart_numeric_review.json",reviewed)
        result.update(status="TEST3_HOST_AND_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED",
                      arm_observed=True,capture_bytes=len(captured))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"test3_session_result.json",result)
        q.seal(out,"original_test3_physical.tar.gz")
        print(json.dumps(result,indent=2))
        print(out/"original_test3_physical.tar.gz",flush=True)
        print("Power off the KV260; do not retry.",flush=True)
    return 0 if result["host_complete"] and result["arm_observed"] is True else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    modes=ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--verify-only",action="store_true")
    modes.add_argument("--run-test3",action="store_true")
    ap.add_argument("--archive",type=Path,required=True)
    ap.add_argument("--out",type=Path)
    ap.add_argument("--uart",type=Path)
    ap.add_argument("--approve-cold-test3",action="store_true")
    a=ap.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    archive=a.archive.resolve(strict=True)
    if archive.parent.parent!=base or archive.name!="original_test3_pack_preflight.tar.gz":
        ap.error("exact accepted original Test3 archive under M08 required")
    try:
        if a.verify_only:
            if a.out or a.uart or a.approve_cold_test3:ap.error("verify-only has no physical arguments")
            validate(archive.read_bytes(),q.current_revision())
            if (base/ATTEMPT_NAME).exists():raise ValueError("Test3 attempt already consumed")
            print("OFFLINE_TEST3_LAUNCH_BINDING_PASS; no board access")
            return 0
        if not (a.out and a.uart and a.approve_cold_test3):
            ap.error("explicit cold approval, UART and output directory required")
        out=a.out.resolve(strict=True)
        if out.parent!=base or not out.name.startswith("m08_m085_test3_physical_") or any(out.iterdir()):
            ap.error("fresh Test3 physical evidence directory required")
        return physical(base,archive,out,a.uart)
    except (Exception,KeyboardInterrupt) as exc:
        print("Test3 gate refused:",exc,file=sys.stderr)
        return 1

if __name__=="__main__":raise SystemExit(main())
