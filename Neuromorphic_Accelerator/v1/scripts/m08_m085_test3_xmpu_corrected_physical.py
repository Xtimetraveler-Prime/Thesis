#!/usr/bin/env python3
"""One cold supervised corrected-XMPU Test3, exact accepted archive only.

No build, retry, flash, rearm, post-release target operations or free.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys

import m08_m085_test3_xmpu_corrected_pack as pack
import m08_m085_test3_xmpu_review as review
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
from m08_m085_boot_integration_review import find_archive
from m08_m085_volatile_boot_pack import load_segments

ROOT=q.ROOT
PACK_REV="277c93c0eaa5d5ba3ab232dabdee1661de3fd6c0"
PACK_SHA="11086805971306eccc08ad0e7fc5b39b4fcf9781bf0e925d807138959cc2a132"
PACK_BYTES=41629014
MANIFEST_SHA="b4650da577487fc968206e3570de12fc93b8b8b05a636276c1a4aff8cc246dea"
RUNNER_SHA="a51d654a769a08b38c55ff93cd1f4bc3c656dc5adb480f4d6f07e2f4668c666c"
ELF_SHA="a8ee6bfaee5ac3139246122d4e7a728e1b97b8ff94fb2e2bf23293d2a810e377"
PMU_SHA=pack.pack.PMU_SHA
DDR_BYTES=5427964
LOADS=((0x1000,57344,5,"69a91e85b54a0b4051cac15cbaa53882769d8107995fd0a0d275b81833332121"),
       (0xf000,77824,6,"a0b925b34747b910756932a417a641afc8a71b0746663a5dee94c3668180228d"))
ATTEMPT_NAME="m08_m085_test3_xmpu_corrected_attempt_"+PACK_SHA+".json"
ARCHIVE="original_test3_xmpu_corrected_physical.tar.gz"
DIR_PREFIX="m08_m085_test3_xmpu_corrected_physical_"
SELF="scripts/m08_m085_test3_xmpu_corrected_physical.py"
TEST="tests/test_m08_m085_test3_xmpu_corrected_physical.py"
INPUTS=(*pack.INPUTS,SELF,TEST)
SUCCESS="TEST3_XMPU_CORRECTED_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"

def validate(raw,rev):
    d=q.records(q.exact(raw,PACK_SHA,"independently accepted corrected native pack",PACK_BYTES))
    if len(d)!=154 or d["owner_revision.txt"].decode().strip()!=PACK_REV:
        raise ValueError("corrected archive ledger/revision")
    names={k.removeprefix("inputs/") for k in d if k.startswith("inputs/")}
    if names!=set(pack.INPUTS) or len(names)!=77:raise ValueError("corrected source set")
    for name in names:
        v=d["inputs/"+name]
        if v!=q.git_bytes(PACK_REV,name) or v!=q.git_bytes(rev,name) or v!=(ROOT/name).read_bytes():
            raise ValueError("corrected source drift: "+name)
    for name in (SELF,TEST):
        if (ROOT/name).read_bytes()!=q.git_bytes(rev,name):raise ValueError("uncommitted launcher: "+name)
    result=json.loads(d["result.json"])
    manifest=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"corrected manifest"))
    if (result.get("status")!=pack.PASS or result.get("stage")!="COMPLETE" or
        result.get("xsdb_smoke_pass") is not True or result.get("bl31_built") is not True or
        result.get("payloads")!=8 or result.get("bl31_bytes")!=652864 or
        result.get("linked_instruction_words")!=10655 or result.get("manifest_sha256")!=MANIFEST_SHA or
        result.get("xsdb_path")!=pack.previous.XSDB_PATH or manifest.get("owner_revision")!=PACK_REV or
        manifest.get("xmpu_region_words")!=[0x7fe00,0x7fe00] or
        manifest.get("contains_conditional_arm") is not True or
        any(result.get(k) is not False for k in ("board_access","pmu_rebuilt","bitstream_created"))):
        raise ValueError("corrected native pack status")
    for obj in (result,manifest):
        if (obj.get("profile")!=pack.PROFILE or obj.get("runner_sha256")!=RUNNER_SHA or
            obj.get("bl31_sha256")!=ELF_SHA or obj.get("pmu_sha256")!=PMU_SHA or
            obj.get("bitstream_sha256")!=q.BIT_SHA or obj.get("debugger_staging_bytes")!=DDR_BYTES or
            any(obj.get(k) is not False for k in ("arm_enabled","physical_release","boot_authorized"))):
            raise ValueError("corrected pack identity/flags")
    prior=pack.original_records(d["accepted_original_diagnostic_physical.tar.gz"],rev)
    native=q.records(q.exact(prior["reviewed_original_diagnostic_bl31_native.tar.gz"],
                             pack.pack.NATIVE_SHA,"original diagnostic native",pack.pack.NATIVE_BYTES))
    header=pack.verify_overlay(native["inputs/"+pack.OLD_HEADER],d["inputs/"+pack.HEADER])
    if d["effective_hp0_xmpu.h"]!=header or d["effective_package/m085_hp0_xmpu.h"]!=header:
        raise ValueError("effective XMPU header")
    effective={Path(n).name:v for n,v in native.items() if n.startswith("inputs/firmware/")}
    effective["m085_hp0_xmpu.h"]=header
    effective["m085_custom_svc.c"]=native["test3_custom_svc.c"]
    if {k.removeprefix("effective_package/"):v for k,v in d.items() if k.startswith("effective_package/")}!=effective:
        raise ValueError("effective TF-A package drift")
    for prefix in ("upstream/","patched/"):
        if {k:v for k,v in d.items() if k.startswith(prefix)}!={k:v for k,v in native.items() if k.startswith(prefix)}:
            raise ValueError("vendor source/patch drift")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"reviewed corrected executable",652864)
    listing=q.exact(d["bl31_disassembly.txt"],"8d609ae8bdc205711bf6c03230b3b480cd14ff691c859af8ca63df61ca209103","reviewed linked listing")
    q.exact(d["bl31.map"],"a6d347075a0a4aa2276a626ab2945a5b30ffc9fabc3fd2cdfa53057bbfeb8e34","reviewed map")
    q.exact(d["readelf.txt"],"4026ca5fac60318fa6e73dba399b00d43ae2af8189b5763c926d535277178f6b","reviewed ELF metadata")
    if pack.old.code_words(elf,listing)!=10655 or not pack.native.build_log_ok(d["build.txt"].decode()):
        raise ValueError("corrected compile/link proof")
    segs=load_segments(elf,0x1000,0,0x200000)
    if tuple((a,len(v),f,q.sha(v)) for a,v,f in segs)!=LOADS:raise ValueError("corrected LOAD geometry")
    layout=[{"name":"bl31_load%d.bin"%i,"address":a,"bytes":n,"flags":f,"sha256":h}
            for i,(a,n,f,h) in enumerate(LOADS)]
    if result["load_layout"]!=layout or json.loads(d["load_layout.json"])!=layout:raise ValueError("LOAD metadata")
    a,z,values,total=pack.payloads(prior,segs)
    if total!=DDR_BYTES or list(z.values())!=manifest["payloads"]:raise ValueError("payload manifest")
    for name,v in values.items():
        if d["payloads/"+name]!=v:raise ValueError("corrected payload: "+name)
    if d[q.BIT]!=prior[q.BIT] or d["original_"+q.RUNNER]!=prior[q.RUNNER]:
        raise ValueError("original bit/runner mismatch")
    runner=q.exact(pack.derive_runner(prior[q.RUNNER],a,z),RUNNER_SHA,"corrected runner")
    if d[q.RUNNER]!=runner:raise ValueError("corrected runner drift")
    defs=runner.split(b"if {[catch {m085_run} reason options]} {")
    if len(defs)!=2 or d["definitions_only.tcl"]!=defs[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n' or \
       d["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or d["tcl_syntax_stderr.txt"]:
        raise ValueError("Tcl syntax evidence")
    smoke=d["xsdb_smoke.log"]
    if smoke.count(host.SMOKE_MARKER.encode())!=1 or smoke.count(
        b"Offline XSDB terminal smoke PASS; no board connection attempted.")!=1:
        raise ValueError("XSDB smoke evidence")
    xsdb=shutil.which("xsdb")
    if not xsdb or str(Path(xsdb).resolve())!=pack.previous.XSDB_PATH:
        raise ValueError("XSDB differs from accepted smoke")
    return d

def reserve_attempt(base,out,rev):
    path=base/ATTEMPT_NAME
    with path.open("x") as f:
        json.dump({"profile":pack.PROFILE,"pack_sha256":PACK_SHA,"owner_revision":rev,
                   "session":str(out),"operator_approved_cold_diagnostic":True},f,indent=2)
        f.write("\n")
    return path.read_bytes()

def prepare(data,raw,session,rev,attempt):
    for name in INPUTS:q.write(session,"inputs/"+name,(ROOT/name).read_bytes())
    q.write(session,"owner_revision.txt",(rev+"\n").encode())
    q.write(session,"attempt.json",attempt)
    q.write(session,"accepted_original_xmpu_corrected_native_pack.tar.gz",raw)
    for name in ("manifest.json","original_"+q.RUNNER,q.RUNNER):q.write(session,name,data[name])
    q.syntax_check(data[q.RUNNER],session)
    for name in (q.BIT,*("payloads/"+r["name"] for r in json.loads(data["manifest.json"])["payloads"])):
        q.write(session,"verified_bundle/"+name,data[name])
    return {"profile":pack.PROFILE,"pack_sha256":PACK_SHA,"manifest_sha256":MANIFEST_SHA,
            "runner_sha256":RUNNER_SHA,"bitstream_sha256":q.BIT_SHA,
            "bl31_sha256":ELF_SHA,"pmu_sha256":PMU_SHA,
            "debugger_staging_bytes":DDR_BYTES,"contains_conditional_arm":True,
            "cold_diagnostic_operator_approved":True,"allocation_release_authorized":False}

def physical(base,archive,out,uart_device):
    rev=q.current_revision()
    raw=archive.read_bytes()
    data=validate(raw,rev)
    attempt=reserve_attempt(base,out,rev)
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
            fault=review.review_fault(observed)
            q.put_json(session,"uart_fault_review.json",fault)
            result.update(status=fault["status"],arm_observed=True,workload_failed=True)
        else:
            result["host_complete"]=True
            checked,captured=review.review_success(observed)
            q.write(session,"commission_capture.bin",captured)
            q.put_json(session,"uart_numeric_review.json",checked)
            result.update(status=SUCCESS,
                          arm_observed=True,capture_bytes=len(captured))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"test3_session_result.json",result)
        q.seal(out,ARCHIVE)
        print(json.dumps(result,indent=2))
        print(out/ARCHIVE,flush=True)
        print("Power off the KV260; do not retry.",flush=True)
    return 0 if result["status"]==SUCCESS else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-test3-xmpu-corrected",action="store_true",required=True)
    ap.add_argument("--approve-cold-test3",action="store_true",required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--uart",type=Path,required=True)
    a=ap.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,pack.ARCHIVE,PACK_SHA)
        out=a.out.resolve(strict=True)
        if out.parent!=base or not out.name.startswith(DIR_PREFIX) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh corrected XMPU physical evidence directory required")
        if (base/ATTEMPT_NAME).exists():raise ValueError("corrected XMPU attempt already consumed")
        return physical(base,archive,out,a.uart)
    except (Exception,KeyboardInterrupt) as exc:
        print("Corrected XMPU Test3 gate refused:",exc,file=sys.stderr)
        return 1

if __name__=="__main__":raise SystemExit(main())
