#!/usr/bin/env python3
"""Exact reviewed Linux receipt -> offline Track A Vivado route evidence.
No bitstream, hardware manager, programming, boot, or physical authority.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import shutil
import tarfile

from m08_m085_qualified_physical_session import records
from m08_m085_native_boot_review import collect
from m08_m085_static_linux_review import run
from m08_application_build_linux import validate_dt

ROOT=Path(__file__).resolve().parents[1]
LINUX_SHA="96746f8e35522c28b8edb4c73541cc478e8e7cc86b6b470731ae1e866063fabf"
LINUX_REV="9e5d315d988ef7f66ce8cd207dc252b7e21c81b9"
ARCHIVE="original_application_linux_build.tar.gz"
SOURCES=["rtl/m08/"+n+".v" for n in (
    "m08_application_native_pspl_top","m08_application_hpm_control",
    "m08_application_secure_authority","m08_application_control",
    "m08_application_bulk_transport","m08_application_resident_scheduler",
    "m08_m085_normal_control_bridge","m08_m085_axi128_retained_page_engine",
    "m08_m085_axi_retained_observer","m08_m085_ps_reset_observe")]+["rtl/m08_d3c_fabric_por.v"]
SCRIPT="scripts/m08_application_native_route.tcl"
INPUTS=SOURCES+[SCRIPT,"scripts/m08_application_native_route.py"]
def sha(data):return hashlib.sha256(data).hexdigest()
def git_bytes(rev,name):
    return subprocess.check_output(["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT)

def verify_linux(raw):
    if len(raw)!=5953506 or sha(raw)!=LINUX_SHA:raise ValueError("require exact reviewed Linux archive")
    d=records(raw)
    if len(d)!=70 or d["owner_revision.txt"].decode().strip()!=LINUX_REV:
        raise ValueError("Linux source receipt identity")
    for name,data in d.items():
        if name.startswith("inputs/") and data!=git_bytes(LINUX_REV,name[7:]):
            raise ValueError("archived source changed: "+name)
    r=json.loads(d["result.json"]);w=json.loads(d["workload.json"])
    if r.get("status")!="M08_APPLICATION_LINUX_BUILD_ONLY_PASS" or r.get("linux_built") is not True or any(
        r.get(k) is not False for k in ("physical_authorized","board_access","vivado_run","owner_enabled","dt_enabled","console_route_final","bl31_built")):
        raise ValueError("not reviewed disabled Linux build")
    if r["layout"]["layout"]!=w or r["layout"]["capture_bytes"]!=13172 or r["layout"]["owner_enabled"] is not False:
        raise ValueError("capture/workload")
    if (w["hidden"],w["lanes"],w["trace"],w["window"],w["first"],w["frames"])!=(32,8,True,4608,0,1):
        raise ValueError("exact Track A route geometry")
    if sha(d["effective/drivers/misc/nps1_application/m08_application_workload.h"])!=w["header_sha256"]:
        raise ValueError("workload header identity")
    if d["accepted.config"]!=d["resolved.config"] or sha(d["resolved.config"])!="723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595":
        raise ValueError("closed configuration identity")
    validate_dt(d["application_disabled.dtb"])
    image=d["Image"]
    if d["linux_Image_padded.bin"]!=image+bytes(5242880-len(image)):
        raise ValueError("kernel padding")
    return w

def parse_route(path):
    rows=path.read_text().splitlines()
    native=dict(x.split("=",1) for x in rows)
    if len(native)!=len(rows):raise ValueError("duplicate route result")
    expected={"status":"OFFLINE_NPS1_APPLICATION_ROUTE_ONLY","profile":"NPS1_TRACK_A_32_8_TRACE",
              "geometry":"32,8,1","window_bytes":"4608","pool_base":"0x7fe00000",
              "physical_release":"NO","bitstream":"NOT_CREATED",
              "fan_request":"ACTIVE_LOW_CONSTANT_ZERO"}
    if any(native.get(k)!=v for k,v in expected.items()):raise ValueError("route result identity")
    return native

def route(out,linux_archive):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"arm_authorized":False,
            "board_access":False,"bitstream_created":False,"route_observed":False}
    try:
        raw=linux_archive.read_bytes();workload=verify_linux(raw)
        (receipt/"accepted_linux_sha256.txt").write_text(LINUX_SHA+"\n")
        (receipt/"workload.json").write_text(json.dumps(workload,indent=2)+"\n")
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        snap=out/"rtl_snapshot";snap.mkdir()
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            if data!=git_bytes(rev,name):raise ValueError("uncommitted input "+name)
            dest=receipt/"inputs"/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
            if name in SOURCES:(snap/Path(name).name).write_bytes(data)
        vivado=shutil.which("vivado")
        if not vivado:raise ValueError("source Vivado 2025.2 settings")
        run([vivado,"-mode","batch","-source",receipt/"inputs"/SCRIPT,
             "-log",out/"vivado.log","-journal",out/"vivado.jou",
             "-tclargs",out,snap],out,receipt/"vivado_stdout.txt")
        native=parse_route(out/"native_route_result.txt")
        result.update(status="M08_APPLICATION_NATIVE_ROUTE_REVIEW_ONLY",route_observed=True,native=native)
    except Exception as exc:result["error"]=str(exc)
    finally:
        forbidden=[p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file() and p.suffix.lower() in (".bit",".pdi",".xsa")]
        if forbidden:
            result.update(status="INCOMPLETE",error="unexpected programming/platform artifact",
                unexpected_outputs=forbidden,bitstream_created=any(x.endswith((".bit",".pdi")) for x in forbidden))
        for path in sorted(out.iterdir()):
            if path.is_file() and path.suffix in (".txt",".rpt",".log",".jou",".tcl",".v",".xdc"):
                shutil.copyfile(path,receipt/path.name)
        collect(out,receipt,"project",lambda p:p.suffix in (".bd",".xci",".hwh",".rpt") or
                p.name in ("psu_init.c","psu_init.h","psu_init.tcl","runme.log"))
        checkpoints=[{"path":p.relative_to(out).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p.read_bytes())}
                     for p in sorted((out/"project").rglob("*_routed.dcp")) if p.is_file()]
        (receipt/"routed_checkpoints.json").write_text(json.dumps(checkpoints,indent=2)+"\n")
        if result["route_observed"] and len(checkpoints)!=1:
            result.update(status="INCOMPLETE",error="unique routed checkpoint absent")
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix()
              for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(rows)+"\n")
        with tarfile.open(out/"original_application_native_route.tar.gz","x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/"original_application_native_route.tar.gz")
    return 0 if result["status"]=="M08_APPLICATION_NATIVE_ROUTE_REVIEW_ONLY" else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path);p.add_argument("--linux-archive",required=True,type=Path)
    a=p.parse_args();out=a.out.resolve(strict=True);base=(Path.home()/"Thesis_Evidence/M08").resolve()
    if out.parent!=base or not out.name.startswith("m08_application_native_route_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh mktemp evidence directory required")
    return route(out,a.linux_archive.resolve(strict=True))
if __name__=="__main__":raise SystemExit(main())
