#!/usr/bin/env python3
"""Actual active native direct PS/PL synthesis and route; no bitstream or board."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from m08_m085_native_boot_review import RTL, collect, run

ROOT=Path(__file__).resolve().parents[1]
SOURCES=["rtl/m08/"+p for p in RTL if p!="m08_m085_native_pspl_review_top.v"]+[
    "rtl/m08/m08_m085_native_pspl_route_top.v","rtl/m08_d3c_fabric_por.v"]
INPUTS=SOURCES+["scripts/m08_m085_native_boot_review.py",
    "scripts/m08_m085_pmu_patch.py","scripts/m08_m085_native_pspl_route.tcl","scripts/m08_m085_native_route_review.py"]

def route(out,console_fixed_fan=False):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","route_observed":False,"physical_release":False,
            "arm_authorized":False,"bitstream_created":False}
    script="scripts/m08_m085_active_console_route.tcl" if console_fixed_fan else "scripts/m08_m085_native_pspl_route.tcl"
    inputs=[p for p in INPUTS if p!="scripts/m08_m085_native_pspl_route.tcl"]+[script]
    result["profile"]="CONSOLE_FIXED_FAN" if console_fixed_fan else "LEGACY_ACTIVE_ROUTE"
    try:
        vivado=shutil.which("vivado")
        if not vivado:raise RuntimeError("source Vivado 2025.2 settings")
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        snap=out/"rtl_snapshot";snap.mkdir()
        for p in inputs:
            data=(ROOT/p).read_bytes()
            if data!=subprocess.check_output(["git","show",f"{rev}:Neuromorphic_Accelerator/v1/{p}"],cwd=ROOT):
                raise RuntimeError("uncommitted source "+p)
            target=receipt/"inputs"/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
            if p in SOURCES:(snap/Path(p).name).write_bytes(data)
        rc=run([vivado,"-mode","batch","-source",receipt/"inputs"/script,
                "-log",out/"vivado.log","-journal",out/"vivado.jou","-tclargs",out,snap],
               out,receipt/"vivado_stdout.txt")
        if rc:raise RuntimeError("native synthesis/route review failed; preserve reports")
        native=dict(x.split("=",1) for x in (out/"native_route_result.txt").read_text().splitlines())
        if native.get("status")!="OFFLINE_DIRECT_ACTIVE_ROUTE_ONLY" or native.get("physical_release")!="NO":
            raise RuntimeError("native route result missing or inconsistent")
        if console_fixed_fan and native.get("profile")!="CONSOLE_FIXED_FAN":
            raise RuntimeError("missing console/fixed-fan profile")
        result["route_observed"]=True
        result["native"]=native
        result["status"]="DIRECT_ROUTE_DIAGNOSTIC_COMPLETE"
    except Exception as exc:
        result["error"]=str(exc)
    finally:
        # Check all produced files, not merely the receipts. This job must
        # never generate programming artifacts.
        forbidden=[p.relative_to(out).as_posix() for p in out.rglob("*")
                   if p.is_file() and p.suffix.lower() in (".bit",".pdi",".xsa")]
        if forbidden:
            result["status"]="INCOMPLETE";result["error"]="unexpected programming/platform output"
            result["unexpected_outputs"]=forbidden
            result["bitstream_created"]=any(p.endswith((".bit",".pdi")) for p in forbidden)
        for p in sorted(out.iterdir()):
            if p.is_file() and p.suffix in (".txt",".rpt",".log",".jou",".tcl",".v",".xdc"):
                shutil.copyfile(p,receipt/p.name)
        collect(out,receipt,"project",lambda p:p.suffix in (".bd",".xci",".hwh",".rpt") or
                p.name in ("psu_init.c","psu_init.h","psu_init.tcl","runme.log"))
        # Preserve checkpoint provenance without making a programming image.
        checkpoints=[]
        for p in sorted((out/"project").rglob("*_routed.dcp")):
            checkpoints.append({"path":str(p.relative_to(out)),"bytes":p.stat().st_size,
                                "sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
        (receipt/"routed_checkpoints.json").write_text(json.dumps(checkpoints,indent=2)+"\n")
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        rows=[hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(receipt).as_posix()
              for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(rows)+"\n")
        with tarfile.open(out/"original_native_route_review.tar.gz","x:gz") as a:a.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2));print(out/"original_native_route_review.tar.gz")
    return 0 if result["status"]=="DIRECT_ROUTE_DIAGNOSTIC_COMPLETE" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--out",required=True,type=Path);ap.add_argument("--console-fixed-fan",action="store_true")
    out=ap.parse_args().out.resolve(strict=True)
    if out.parent!=(Path.home()/"Thesis_Evidence/M08").resolve() or not out.name.startswith("m08_m085_native_route_review_") or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh mktemp directory under ~/Thesis_Evidence/M08 required")
    return route(out,ap.parse_args().console_fixed_fan)
if __name__=="__main__":sys.exit(main())
