#!/usr/bin/env python3
"""One supervised cold NPS1 Track A pilot, exact reviewed package only.

No builds, flash, warm retry, allocation release, or post-release debugger.
The operator must power off after success/failure. Original offline pack
is immutable; only the DT transport copy is zero-padded to a word boundary.
"""
import argparse
import json
from pathlib import Path
import shutil
import struct
import sys

import m08_application_native_pack as pack
import m08_application_uart_review as review
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
from m08_m085_boot_integration_review import find_archive

PACK_SHA="4728f027de3d5e03729c35b3e0eb75029b8076c3692c77d269d69e1f35bf506d"
PACK_BYTES=20748254
PACK_REV="576a507dd740ba73b75b7f27fc048101cffb73cb"
MANIFEST_SHA="349038dcf96b5589f754326225f7a14e4f7afdfd79e8e7d0362eb1c977796b33"
RUNNER_SHA="f629173a5187aff10e134c6d70325a0c9504210d34a2379c87ffee722892c3ab"
TRANSPORT_RUNNER_SHA="70139365ccb8c508bbc89c4cf8234bea2f35a6eae85d39acf18ac2d6321e04d1"
DT_SHA="2b71d813f292e9d5e779c6831b1ddf6a264cc1c23a3f8c7c1e68e318a242327e"
PADDED_SHA="539c7a50f4c5f0248a15f60e6f147007578c636c7959b06c3b1cd026b5b17c10"
SMOKE_SHA="8c64a26c1699a2ea7dfef401a9ad1c34cc40056d88e543ea0ea541f714bea272"
XSDB_PATH="/home/dna/Vivado/2025.2/Vivado/bin/xsdb"
ATTEMPT="m08_application_physical_attempt_"+PACK_SHA+".json"
DIR_PREFIX="m08_application_physical_"
ARCHIVE="original_application_physical.tar.gz"
SELF="scripts/m08_application_physical.py"
TEST="tests/test_m08_application_physical.py"
SUCCESS="NPS1_TRACK_A_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"
STAGE=struct.pack("<34I",0x5738304d,1,0x08000000,0,16,0,*([0]*28))


def validate(raw,rev):
    d=q.records(q.exact(raw,PACK_SHA,"independently accepted NPS1 offline package",PACK_BYTES))
    if len(d)!=87 or d["owner_revision.txt"].decode().strip()!=PACK_REV:
        raise ValueError("package ledger/revision")
    names={n[7:] for n in d if n.startswith("inputs/")}
    if len(names)!=65 or names!=set(pack.INPUTS):raise ValueError("package source set")
    for n in names:
        v=d["inputs/"+n]
        if v!=q.git_bytes(PACK_REV,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("package source drift "+n)
    for n in (SELF,TEST):
        if (q.ROOT/n).read_bytes()!=q.git_bytes(rev,n):
            raise ValueError("uncommitted launcher input "+n)
    m=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"reviewed manifest"))
    result=json.loads(d["result.json"])
    if (result["status"]!=pack.PASS or result["xsdb_smoke_pass"] is not True or
        result["xsdb_path"]!=XSDB_PATH or result["manifest_sha256"]!=MANIFEST_SHA or
        result["runner_sha256"]!=RUNNER_SHA or
        any(result.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized")) or
        m["owner_revision"]!=PACK_REV or m["runner_sha256"]!=RUNNER_SHA or
        m["native_sha256"]!=pack.NATIVE_SHA or m["binding_sha256"]!=pack.native.BINDING_SHA or
        m["bl31_sha256"]!=pack.ELF_SHA or m["debugger_staging_bytes"]!=5477018 or
        m["capture_bytes"]!=review.CAPTURE_BYTES or m["commands"]!=27 or
        m["contains_conditional_arm"] is not True or
        any(m.get(k) is not False for k in ("physical_release","boot_authorized","arm_authorized"))):
        raise ValueError("offline package identity/scope")
    q.exact(d["xsdb_smoke.log"],SMOKE_SHA,"original native XSDB smoke",104)
    q.exact(d["accepted_original_application_tfa_native.tar.gz"],pack.NATIVE_SHA,"native original",17667393)
    q.exact(d["bl31.elf"],pack.ELF_SHA,"native BL31",655192)
    q.exact(d[q.BIT],m["bitstream_sha256"],"accepted application bit",7797842)
    q.exact(d["original_"+q.RUNNER],pack.previous.RUNNER_SHA,"historical loader")
    runner=q.exact(d[q.RUNNER],RUNNER_SHA,"accepted NPS1 offline loader")
    parts=runner.split(b"if {[catch {m085_run} reason options]} {")
    if (len(parts)!=2 or d["definitions_only.tcl"]!=parts[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n' or
        d["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or d["tcl_syntax_stderr.txt"]):
        raise ValueError("offline Tcl proof")
    rows=m["payloads"]
    if len(rows)!=8 or {r["name"] for r in rows}!=set(pack.NAMES):
        raise ValueError("payload set")
    for row in rows:
        name=row["name"]
        if row.get("address")!=pack.ADDR[name]:raise ValueError("payload address")
        q.exact(d["payloads/"+name],row["sha256"],name,row["bytes"])
    # Check reference input eligibility locally before consuming an attempt;
    # compute no expected output and stage no reference bytes.
    w=json.loads(d["workload.json"])
    a,b,pixels=review.inputs(q.exact(d["m08_application_workload.h"],review.HEADER_SHA,"original workload"))
    if w["header_sha256"]!=review.HEADER_SHA or w["selected_pixels_sha256"]!=review.PIXELS_SHA or q.sha(pixels)!=review.PIXELS_SHA:
        raise ValueError("workload identity")
    return d,m


def transport(d,m):
    """Exact two zero bytes AFTER the FDT totalsize; never change bound DT."""
    dt=q.exact(d["payloads/linux.dtb"],DT_SHA,"measured DT",46310)
    if struct.unpack_from(">II",dt)!=(0xd00dfeed,46310):
        raise ValueError("FDT totalsize")
    padded=q.exact(dt+b"\0\0",PADDED_SHA,"word-aligned DT transport",46312)
    runner=q.exact(d[q.RUNNER],RUNNER_SHA,"offline runner")
    old=("linux.dtb 46310 "+DT_SHA).encode()
    new=("linux.dtb 46312 "+PADDED_SHA).encode()
    if runner.count(old)!=1:raise ValueError("DT transport anchor")
    runner=q.exact(runner.replace(old,new,1),TRANSPORT_RUNNER_SHA,"reviewed aligned loader")
    rows=[];values={}
    for row in m["payloads"]:
        r=dict(row);n=r["name"]
        v=padded if n=="linux.dtb" else d["payloads/"+n]
        r.update(bytes=len(v),sha256=q.sha(v))
        if "address" in r and (r["address"]%4 or len(v)%4):
            raise ValueError("unaligned transport")
        rows.append(r);values[n]=v
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows if "address" in r)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=5477020 or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("transport range")
    return runner,values,{"original_manifest_sha256":MANIFEST_SHA,"runner_sha256":TRANSPORT_RUNNER_SHA,
        "payloads":rows,"debugger_staging_bytes":5477020,"dt_bound_bytes":46310,
        "dt_bound_sha256":DT_SHA,"dt_transport_padding_bytes":2,
        "physical_acceptance":False,"allocation_release_authorized":False}


def reserve(base,out,rev):
    # Atomic exclusive reservation before any board interaction; never reset.
    path=base/ATTEMPT
    with path.open("x") as f:
        json.dump({"pack_sha256":PACK_SHA,"runner_sha256":TRANSPORT_RUNNER_SHA,
                   "owner_revision":rev,"session":str(out),"operator_approved_cold_nps1":True},f,indent=2)
        f.write("\n")
    return path.read_bytes()


def prepare(d,raw,m,session,rev):
    runner,values,tm=transport(d,m)
    for n in (*pack.INPUTS,SELF,TEST):q.write(session,"inputs/"+n,(q.ROOT/n).read_bytes())
    q.write(session,"owner_revision.txt",(rev+"\n").encode())
    q.write(session,"accepted_original_application_native_pack.tar.gz",raw)
    q.write(session,"manifest.json",d["manifest.json"])
    q.put_json(session,"transport_manifest.json",tm)
    q.write(session,"original_"+q.RUNNER,d[q.RUNNER])
    q.write(session,q.RUNNER,runner)
    q.syntax_check(runner,session)
    q.write(session,"bound_linux.dtb",d["payloads/linux.dtb"])
    q.write(session,"verified_bundle/"+q.BIT,d[q.BIT])
    for n,v in values.items():q.write(session,"verified_bundle/payloads/"+n,v)
    return values,tm


def check_staged(session,values,tm):
    for n in ("before","observed","after"):
        if (session/("stage_"+n+".bin")).read_bytes()!=STAGE:
            raise ValueError("physical M08W staging record "+n)
    directory=session/"ddr_readbacks"
    rows=[r for r in tm["payloads"] if "address" in r]
    if {p.name for p in directory.iterdir()}!={r["name"] for r in rows}:
        raise ValueError("physical DDR readback set")
    for r in rows:
        n=r["name"];actual=(directory/n).read_bytes()
        if actual!=values[n]:raise ValueError("physical DDR readback mismatch "+n)
    dt=(directory/"linux.dtb").read_bytes()
    if q.sha(dt[:46310])!=DT_SHA or dt[46310:]!=b"\0\0":
        raise ValueError("physical bound DT prefix")
    return True


def physical(base,archive,out,uart):
    rev=q.current_revision();raw=archive.read_bytes()
    d,m=validate(raw,rev)
    session=out/"receipt";session.mkdir()
    result={"status":"INCOMPLETE_OR_FAILED","host_complete":False,
            "physical_ddr_verified":False,"arm_observed":None,
            "attempt_reserved":False,"physical_acceptance":False,"allocation_release_authorized":False}
    try:
        values,tm=prepare(d,raw,m,session,rev)
        attempt=reserve(base,out,rev)
        result["attempt_reserved"]=True
        q.write(session,"attempt.json",attempt)
        rc=host.run(archive,session,uart,
            prepare_session=lambda path,root:{"pack_sha256":PACK_SHA,"runner_sha256":TRANSPORT_RUNNER_SHA,
                 "manifest_sha256":MANIFEST_SHA,"debugger_staging_bytes":5477020,
                 "cold_nps1_operator_approved":True,"allocation_release_authorized":False},
            execution_bundle=session/"verified_bundle")
        if (session/"uart.log").is_file():
            uart_data=(session/"uart.log").read_bytes()
            # Do not interpret absence of a success marker as absence of an
            # attempted ARM. Preserve unknown on incomplete/fault evidence.
            if b"NPS1 op=3 rc=0 state=3 " in uart_data:result["arm_observed"]=True
        if rc:raise ValueError("host incomplete or failed; preserve original evidence")
        result["host_complete"]=True
        if not check_staged(session,values,tm):raise ValueError("physical staging")
        result["physical_ddr_verified"]=True
        checked,captured=review.review(uart_data,d["m08_application_workload.h"],d["workload.json"])
        q.write(session,"inference_capture.bin",captured)
        q.put_json(session,"uart_numeric_review.json",checked)
        result.update(status=SUCCESS,arm_observed=True,capture_bytes=len(captured),
                      commands=checked["commands"],trace_fields=checked["trace_fields"],
                      prediction=checked["prediction"],counts=checked["counts"])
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
    p.add_argument("--run-nps1",action="store_true",required=True)
    p.add_argument("--approve-cold-nps1",action="store_true",required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--uart",type=Path,required=True)
    a=p.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,"original_application_native_pack.tar.gz",PACK_SHA)
        out=a.out.resolve(strict=True)
        if out.parent!=base or not out.name.startswith(DIR_PREFIX) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh NPS1 physical evidence directory required")
        if (base/ATTEMPT).exists():raise ValueError("NPS1 attempt already consumed")
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=XSDB_PATH:
            raise ValueError("source exact reviewed Vivado 2025.2 XSDB")
        for tool in ("tclsh","sha256sum","cmp","fuser"):
            if not shutil.which(tool):raise ValueError("missing "+tool)
        return physical(base,archive,out,a.uart)
    except (Exception,KeyboardInterrupt) as exc:
        print("NPS1 gate refused:",exc,file=sys.stderr)
        print("Power off the KV260; do not retry automatically.",file=sys.stderr)
        return 1


if __name__=="__main__":raise SystemExit(main())
