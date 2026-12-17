#!/usr/bin/env python3
"""Fresh committed-source Vivado 2025.2 route evidence only; no bit/XSA/board."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

ROOT=Path(__file__).resolve().parents[1]
SOURCES=["rtl/m08/"+n+".v" for n in (
    "m08_option_b_native_pspl_top","m08_option_b_hpm_control",
    "m08_option_b_secure_authority","m08_option_b_frame_control",
    "m08_option_b_read_observer","m08_m085_normal_control_bridge",
    "m08_option_b_axi_frame","m08_option_b_axi_read","m08_option_b_burst_frame",
    "m08_option_b_burst_buffer","m08_option_b_frame_engine","m08_option_b_tick_engine",
    "m08_option_b_accumulator","m08_option_b_weight_reader","m08_application_lif24",
    "m08_m085_ps_reset_observe")]+["rtl/m08_d3c_fabric_por.v"]
SCRIPT="scripts/m08_option_b_native_route.tcl"
INPUTS=SOURCES+[SCRIPT,"scripts/m08_option_b_native_route.py"]


def sha(raw):return hashlib.sha256(raw).hexdigest()


def parse_route(path,hidden):
    rows=path.read_text().splitlines()
    result=dict(x.split("=",1) for x in rows)
    if len(result)!=len(rows):raise ValueError("duplicate result")
    expected=dict(status="OFFLINE_NBO1_OPTION_B_ROUTE_ONLY",
                  profile=f"NBO1_{hidden}_16_TRACE",geometry=f"{hidden},16,1",
                  window_bytes="1048576",pool_base="0x7fe00000",physical_release="NO",
                  bitstream="NOT_CREATED",fan_request="ACTIVE_LOW_CONSTANT_ZERO")
    if any(result.get(k)!=v for k,v in expected.items()):raise ValueError("route identity")
    return result


def route(out,hidden):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",hidden=hidden,route_observed=False,
                physical_authorized=False,board_access=False,bitstream_created=False)
    try:
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        snap=out/"rtl_snapshot";snap.mkdir()
        for name in INPUTS:
            raw=(ROOT/name).read_bytes()
            committed=subprocess.check_output(["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT)
            if raw!=committed:raise ValueError("uncommitted input "+name)
            path=receipt/"inputs"/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
            if name in SOURCES:(snap/Path(name).name).write_bytes(raw)
        vivado=shutil.which("vivado")
        if not vivado:raise ValueError("source Vivado 2025.2 settings")
        with (receipt/"vivado_stdout.txt").open("x") as log:
            subprocess.run([vivado,"-mode","batch","-source",str(receipt/"inputs"/SCRIPT),
                "-log",str(out/"vivado.log"),"-journal",str(out/"vivado.jou"),
                "-tclargs",str(out),str(snap),str(hidden)],cwd=out,stdout=log,
                stderr=subprocess.STDOUT,check=True)
        result.update(status="M08_OPTION_B_NATIVE_ROUTE_REVIEW_ONLY",
                      route_observed=True,native=parse_route(out/"native_route_result.txt",hidden))
    except Exception as exc:result["error"]=str(exc)
    finally:
        for path in sorted(out.iterdir()):
            if path.is_file() and path.suffix in (".txt",".rpt",".log",".jou",".tcl",".v",".xdc"):
                shutil.copyfile(path,receipt/path.name)
        project=out/"project"
        for path in sorted(project.rglob("*")):
            if path.is_file() and (path.suffix in (".bd",".xci",".hwh",".rpt") or
                                   path.name in ("psu_init.c","psu_init.h","psu_init.tcl","runme.log")):
                dest=receipt/path.relative_to(out);dest.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,dest)
        checkpoints=[dict(path=x.relative_to(out).as_posix(),bytes=x.stat().st_size,
                          sha256=sha(x.read_bytes())) for x in project.rglob("*_routed.dcp") if x.is_file()]
        (receipt/"routed_checkpoints.json").write_text(json.dumps(checkpoints,indent=2)+"\n")
        forbidden=[x.relative_to(out).as_posix() for x in out.rglob("*") if x.is_file()
                   and x.suffix.lower() in (".bit",".pdi",".xsa")]
        if forbidden or (result["route_observed"] and len(checkpoints)!=1):
            result.update(status="INCOMPLETE",error="unexpected output or absent unique checkpoint",
                          unexpected_outputs=forbidden,bitstream_created=any(x.endswith((".bit",".pdi")) for x in forbidden))
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        rows=[sha(x.read_bytes())+"  "+x.relative_to(receipt).as_posix()
              for x in sorted(receipt.rglob("*")) if x.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(rows)+"\n")
        with tarfile.open(out/"original_option_b_native_route.tar.gz","x:gz") as ar:
            ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2));print(out/"original_option_b_native_route.tar.gz")
    return 0 if result["status"]=="M08_OPTION_B_NATIVE_ROUTE_REVIEW_ONLY" else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hidden",type=int,choices=(32,1000),required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();out=a.out.resolve(strict=True)
    base=(Path.home()/"Thesis_Evidence/M08").resolve()
    if out.parent!=base or not out.name.startswith("m08_option_b_native_route_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh mktemp evidence directory required")
    return route(out,a.hidden)


if __name__=="__main__":raise SystemExit(main())
