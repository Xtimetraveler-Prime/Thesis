#!/usr/bin/env python3
"""One supervised cold diagnostic Test3; exact reviewed preflight only.

No rebuild, flash, warm retry, rearm, post-release debugger access, or
allocation release. Terminal diagnostics are not a numerical pass.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys

import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
import m08_m085_test3_diagnostic_pack as pack
import m08_m085_test3_uart_review as uart
from m08_m085_boot_integration_review import find_archive

ROOT=q.ROOT
PACK_REV="8dd61613a411b63a5d0225cb40f74eb2c2fc9a9a"
PACK_SHA="1c38a2314095941fe8450ec6604c69ffa5b5c6640888e23b1e5b664e6a4f0908"
PACK_BYTES=33641716
MANIFEST_SHA="469417a402781ffb2d3d6c5c8e63cb263955d2b39692694ba63f9f5b6622d04f"
DDR_BYTES=5427964
XSDB_PATH=pack.historical.XSDB_PATH
ATTEMPT_NAME="m08_m085_test3_diagnostic_attempt_"+PACK_SHA+".json"
ARCHIVE="original_test3_diagnostic_physical.tar.gz"
DIR_PREFIX="m08_m085_test3_diagnostic_physical_"
SELF="scripts/m08_m085_test3_diagnostic_physical.py"
TEST="tests/test_m08_m085_test3_diagnostic_physical.py"
INPUTS=(*pack.INPUTS,SELF,TEST)
READY="M085_DIAG PROFILE_READY"
FAILED=re.compile(r"M085_TEST3 PMU_FAILED seq=([1-9][0-9]*) rc=0 status=00000001 state=2 reason=3 event=([45])")
COMPLETE=re.compile(r"M085_DIAG COMPLETE seq=([1-9][0-9]*) event=([45]) bank=([12]) status=([0-9a-f]{8}) base=([0-9a-f]{8}) isr=([0-9a-f]{8}) raw1=([0-9a-f]{8}) raw2=([0-9a-f]{8}) xppu_offset=([0-9a-f]{8})")
UNAVAILABLE=re.compile(r"M085_DIAG UNAVAILABLE seq=([1-9][0-9]*) event=([45])")
FAULT_OWNER="M085 owner terminal rc=-1 state=6 capture_valid=0"

def validate(raw,rev):
    data=q.records(q.exact(raw,PACK_SHA,"independently accepted diagnostic preflight",PACK_BYTES))
    if len(data)!=91 or data["owner_revision.txt"].decode().strip()!=PACK_REV:
        raise ValueError("diagnostic preflight ledger/revision")
    names={k.removeprefix("inputs/") for k in data if k.startswith("inputs/")}
    if names!=set(pack.INPUTS) or len(names)!=70:raise ValueError("preflight source set")
    for name in names:
        v=data["inputs/"+name]
        if v!=q.git_bytes(PACK_REV,name) or v!=q.git_bytes(rev,name) or v!=(ROOT/name).read_bytes():
            raise ValueError("diagnostic preflight source drift: "+name)
    for name in (SELF,TEST):
        if (ROOT/name).read_bytes()!=q.git_bytes(rev,name):raise ValueError("uncommitted launcher: "+name)
    result=json.loads(data["result.json"])
    manifest=json.loads(q.exact(data["manifest.json"],MANIFEST_SHA,"diagnostic manifest"))
    if (result.get("status")!=pack.PASS or result.get("stage")!="COMPLETE" or
        result.get("xsdb_smoke_pass") is not True or result.get("board_access") is not False or
        result.get("bitstream_created") is not False or result.get("payloads")!=8 or
        result.get("manifest_sha256")!=MANIFEST_SHA or result.get("xsdb_path")!=XSDB_PATH or
        manifest.get("owner_revision")!=PACK_REV or manifest.get("contains_conditional_arm") is not True):
        raise ValueError("diagnostic preflight status")
    for obj in (manifest,result):
        if (obj.get("profile")!=pack.PROFILE or obj.get("runner_sha256")!=pack.RUNNER_SHA or
            obj.get("bitstream_sha256")!=q.BIT_SHA or obj.get("bl31_sha256")!=pack.ELF_SHA or
            obj.get("pmu_sha256")!=pack.PMU_SHA or obj.get("debugger_staging_bytes")!=DDR_BYTES or
            any(obj.get(k) is not False for k in ("arm_enabled","physical_release","boot_authorized"))):
            raise ValueError("diagnostic identity/flags")
    native,segs,prior_raw=pack.native_records(data["reviewed_original_diagnostic_bl31_native.tar.gz"],rev)
    if data["accepted_original_test3_pack_preflight.tar.gz"]!=prior_raw:
        raise ValueError("prior Test3 provenance mismatch")
    prior=pack.previous_records(prior_raw,rev)
    old_rows,rows,payloads,total=pack.payloads(prior,native,segs)
    if total!=DDR_BYTES or list(rows.values())!=manifest["payloads"] or data["bl31.elf"]!=native["bl31.elf"]:
        raise ValueError("payload geometry/ELF mismatch")
    for name,v in payloads.items():
        if data["payloads/"+name]!=v:raise ValueError("payload mismatch: "+name)
    if data[q.BIT]!=q.exact(prior[q.BIT],q.BIT_SHA,"unchanged bit",7797837) or data["original_"+q.RUNNER]!=prior[q.RUNNER]:
        raise ValueError("original bit/runner mismatch")
    derived=pack.derive(prior,old_rows,rows)
    if derived!=data[q.RUNNER]:raise ValueError("diagnostic runner mismatch")
    defs=derived.split(b"if {[catch {m085_run} reason options]} {")
    if len(defs)!=2 or data["definitions_only.tcl"]!=defs[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n' or \
       data["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or data["tcl_syntax_stderr.txt"]:
        raise ValueError("Tcl definitions evidence mismatch")
    smoke=data["xsdb_smoke.log"]
    if smoke.count(host.SMOKE_MARKER.encode())!=1 or smoke.count(
        b"Offline XSDB terminal smoke PASS; no board connection attempted.")!=1:
        raise ValueError("native XSDB smoke missing")
    xsdb=shutil.which("xsdb")
    if not xsdb or str(Path(xsdb).resolve())!=XSDB_PATH:
        raise ValueError("XSDB differs from accepted smoke")
    return data

def reserve_attempt(base,out,rev,cooling):
    if not cooling.strip():raise ValueError("operator cooling observation required")
    path=base/ATTEMPT_NAME
    with path.open("x") as f:
        json.dump({"profile":pack.PROFILE,"pack_sha256":PACK_SHA,"owner_revision":rev,
                   "session":str(out),"operator_approved_cold_diagnostic":True,
                   "operator_cooling_observation":cooling},f,indent=2)
        f.write("\n")
    return path.read_bytes()

def prepare(data,raw,session,rev,attempt):
    for name in INPUTS:q.write(session,"inputs/"+name,(ROOT/name).read_bytes())
    q.write(session,"owner_revision.txt",(rev+"\n").encode())
    q.write(session,"attempt.json",attempt)
    q.write(session,"accepted_original_diagnostic_pack_preflight.tar.gz",raw)
    for name in ("manifest.json","original_"+q.RUNNER,q.RUNNER):q.write(session,name,data[name])
    q.syntax_check(data[q.RUNNER],session)
    for name in (q.BIT,*("payloads/"+r["name"] for r in json.loads(data["manifest.json"])["payloads"])):
        q.write(session,"verified_bundle/"+name,data[name])
    return {"profile":pack.PROFILE,"pack_sha256":PACK_SHA,"manifest_sha256":MANIFEST_SHA,
            "runner_sha256":pack.RUNNER_SHA,"bitstream_sha256":q.BIT_SHA,
            "bl31_sha256":pack.ELF_SHA,"pmu_sha256":pack.PMU_SHA,
            "debugger_staging_bytes":DDR_BYTES,"contains_conditional_arm":True,
            "cold_diagnostic_operator_approved":True,"allocation_release_authorized":False}

def normalize(raw):
    s=raw.decode("ascii")
    uart.require(not any(ord(c)<32 and c not in "\t\r\n" for c in s),"UART control bytes")
    return s.replace("\r","")

def strip_ready(s):
    # Match exact line payload, allowing the EL3 NOTICE prefix. Do not
    # remove or hide any other diagnostic marker on a success path.
    uart.require(s.count(READY)==1 and s.count("M085_DIAG ")==1,"diagnostic readiness")
    lines=s.splitlines(keepends=True)
    idx=next(i for i,line in enumerate(lines) if READY in line)
    uart.require(lines[idx].rstrip().endswith(READY) and idx>0 and
                 lines[idx-1].rstrip().endswith(uart.READY),"diagnostic readiness order")
    return "".join(lines[:idx]+lines[idx+1:])

def review_fault(raw):
    s=normalize(raw)
    # Preserve the original failure evidence; remove only the expected
    # unavailable-capture marker from the original boot/probe checker.
    uart.require(s.count("M085_CAPTURE_UNAVAILABLE")==1,"fault capture availability marker")
    boot=s.replace("M085_CAPTURE_UNAVAILABLE","")
    uart.require(not uart.FAULT.search(boot) and "M085_CAPTURE_BEGIN" not in s and
                 "M085_CAPTURE_END" not in s and "M085_TEST3 PMU_TRANSPORT_FAILED" not in s,
                 "safety/transport fault or unexpected capture")
    uart.check_boot(boot)
    entries=[]
    for line in s.splitlines():
        marks=list(re.finditer(r"M085_TEST3 |M085_DIAG ",line))
        if marks:
            uart.require(len(marks)==1,"repeated provider marker")
            entries.append(line[marks[0].start():].strip())
    uart.require(len(entries) in (12,13) and entries[:2]==[uart.READY,READY],"diagnostic event inventory")
    fail,diag,live=entries[-3:]
    m=FAILED.fullmatch(fail)
    uart.require(m is not None,"failed LIVE reply")
    seq,event=map(int,m.groups())
    uart.require(seq<=0xffffffff and live=="M085_TEST3 LIVE_FAILED state=5 seq=%d"%seq,"terminal LIVE state")
    prefix=entries[2:-3]
    specs=[(uart.SEAL,(),1),(uart.STATUS,("00000040",),None),(uart.OP,("1","1"),None),
           (uart.ARM,(),None),(uart.STATUS,("0000004b",),None),(uart.OP,("3","2"),None)]
    if len(prefix)==8:specs.append((uart.STATUS,("0000006b",),None))
    specs.append((uart.STATUS,("00000073",),None))
    uart.require(len(prefix)==len(specs),"active generation prefix")
    last=0
    for row,(pattern,values,first) in zip(prefix,specs):
        m=pattern.fullmatch(row)
        uart.require(m is not None and m.groups()[:-1]==values,"provider prefix")
        n=int(m.groups()[-1])
        uart.require(last<n<seq and (first is None or n==first),"provider sequence")
        last=n
    result={"status":"DIAGNOSTIC_EVIDENCE_UNAVAILABLE_WORKLOAD_FAILED",
            "failed_sequence":seq,"event":event,"workload_failed":True,"arm_observed":True,
            "physical_ddr_verified":False,"allocation_release_authorized":False}
    m=UNAVAILABLE.fullmatch(diag)
    if m is not None:
        uart.require(tuple(map(int,m.groups()))==(seq,event),"unavailable echo")
    else:
        m=COMPLETE.fullmatch(diag)
        uart.require(m is not None,"missing or malformed diagnostic record")
        ds,de,bank=map(int,m.groups()[:3])
        status,base,isr,r1,r2,offset=map(lambda x:int(x,16),m.groups()[3:])
        uart.require((ds,de,bank)==(seq,event,6-event),"diagnostic sequence/event/bank")
        allowed=(base in range(0xfd000000,0xfd060000,0x10000) or
                 base in (0xfd5d0000,0xffa70000,0xff980000))
        uart.require((not base and not any((isr,r1,r2,offset))) or
                     (allowed and event==5 and status&0x03000000 and isr),"diagnostic XPU consistency")
        uart.require(base==0xff980000 or not offset,"unexpected XPPU offset")
        result.update(status="DIAGNOSTIC_EVIDENCE_COMPLETE_WORKLOAD_FAILED",bank=bank,
                      bank_status="%08x"%status,xpu_base="%08x"%base,isr="%08x"%isr,
                      raw1="%08x"%r1,raw2="%08x"%r2,xppu_offset="%08x"%offset)
    markers=["M085_CSR_PROBE EL3_BOOT PASS status=00000040; ARM disabled",
             uart.READY,READY,"M085_CSR_PROBE LINUX_CLAIM PASS status=00000040; ARM disabled",
             *prefix,fail,diag,live,FAULT_OWNER,uart.boot.INIT,"M085_CAPTURE_UNAVAILABLE",uart.boot.IDLE]
    positions=[uart.one(s,x) for x in markers]
    uart.require(positions==sorted(set(positions)) and s.count("M085 owner terminal")==1,"terminal marker order")
    return result

def physical(base,archive,out,uart_device,cooling):
    rev=q.current_revision()
    raw=archive.read_bytes()
    data=validate(raw,rev)
    attempt=reserve_attempt(base,out,rev,cooling)
    session=out/"receipt";session.mkdir()
    result={"status":"INCOMPLETE_OR_FAILED","profile":pack.PROFILE,
            "host_complete":False,"arm_observed":None,"physical_ddr_verified":False,
            "allocation_release_authorized":False,"physical_release":False}
    try:
        rc=host.run(archive,session,uart_device,
            prepare_session=lambda path,root:prepare(data,raw,root,rev,attempt),
            execution_bundle=session/"verified_bundle")
        if not (session/"uart.log").is_file():raise ValueError("no UART capture")
        observed=(session/"uart.log").read_bytes()
        if rc!=0:
            # A valid fault is useful evidence, but must still exit nonzero.
            fault=review_fault(observed)
            q.put_json(session,"uart_fault_review.json",fault)
            result.update(status=fault["status"],arm_observed=True,workload_failed=True)
        else:
            result["host_complete"]=True
            checked,captured=uart.review(strip_ready(normalize(observed)).encode("ascii"))
            q.write(session,"commission_capture.bin",captured)
            q.put_json(session,"uart_numeric_review.json",checked)
            result.update(status="TEST3_DIAGNOSTIC_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED",
                          arm_observed=True,capture_bytes=len(captured))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"test3_session_result.json",result)
        q.seal(out,ARCHIVE)
        print(json.dumps(result,indent=2))
        print(out/ARCHIVE,flush=True)
        print("Power off the KV260; do not retry.",flush=True)
    return 0 if result["status"]=="TEST3_DIAGNOSTIC_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-test3-diagnostic",action="store_true",required=True)
    ap.add_argument("--approve-cold-test3",action="store_true",required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--uart",type=Path,required=True)
    ap.add_argument("--cooling-note",required=True)
    a=ap.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,pack.ARCHIVE,PACK_SHA)
        out=a.out.resolve(strict=True)
        if out.parent!=base or not out.name.startswith(DIR_PREFIX) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh diagnostic physical evidence directory required")
        if (base/ATTEMPT_NAME).exists():raise ValueError("diagnostic attempt already consumed")
        return physical(base,archive,out,a.uart,a.cooling_note)
    except (Exception,KeyboardInterrupt) as exc:
        print("Diagnostic Test3 gate refused:",exc,file=sys.stderr)
        return 1

if __name__=="__main__":raise SystemExit(main())
