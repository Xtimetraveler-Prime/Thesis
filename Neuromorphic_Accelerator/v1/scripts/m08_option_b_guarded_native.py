#!/usr/bin/env python3
"""Guarded Option B native route-only candidate; never export or program."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

import m08_option_b_native_route as base
import m08_option_b_pl_readout as rtl
import m08_option_b_guarded_owner as owner

ROOT = base.ROOT
PINS = {
    "scripts/m08_option_b_native_route.py": "6e0ba8adcce5e8e1ec5a41fb8bcdf72b7e6d95ed",
    base.SCRIPT: "81503fa71d07297d069b0ef185e5365bf5d3f03d",
    "rtl/m08/m08_m085_ps_reset_observe.v": "99082ba72ee914279315c5cbb02ea0aefdb5ff2b",
    "rtl/m08_d3c_fabric_por.v": "6815ea4473b425e523786d7902c13b733a3c22ac",
    "scripts/m08_option_b_guarded_owner.py": "dbdb2a39c42e3c5a67d0f94420c7e5447bf16a68",
    "kernel/m08_option_b_snapshot.h": "4130abb7e02c2e5afb11399204a3e45512bbd43b",
    "kernel/m08_option_b_console_init.c": "9c9703d30d56e87ac6938d324c923eb772b1d421",
    "kernel/Kbuild.option_b": "fc4ae8875625f3c586c4c75fa1b6b22535ef7116",
    "kernel/m08_option_b_review.dtso": "2d25190c4bdae6749ccb6e7252b8889ca13a0ec9",
}
ROUTE_EDITS = [
    ("m08_option_b_read_observer m08_m085_ps_reset_observe} {",
     "m08_option_b_read_observer m08_m085_ps_reset_observe m08_option_b_pl_profile} {"),
    ("status=OFFLINE_NBO1_OPTION_B_ROUTE_ONLY", "status=OFFLINE_NBO1_OPTION_B_GUARDED_ROUTE_ONLY"),
    ("profile=NBO1_${hidden}_16_TRACE", "profile=NBO1_${hidden}_16_TRACE_GUARDED"),
    ('puts $f "bitstream=NOT_CREATED"', 'puts $f "abi=0x00020000"\nputs $f "bitstream=NOT_CREATED"'),
    ("M08_OPTION_B_NATIVE_ROUTE_COMPLETE_NO_BITSTREAM", "M08_OPTION_B_GUARDED_ROUTE_COMPLETE_NO_BITSTREAM"),
]

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def pinned(name):
    raw = (ROOT/name).read_bytes()
    if owner.old.gitblob(raw) != PINS[name]:
        raise ValueError("source pin mismatch: " + name)
    return raw

def sources(hidden):
    if hidden not in (32, 1000):
        raise ValueError("geometry")
    for name in PINS:
        pinned(name)
    projected = rtl.sources()
    expected = {Path(n).name for n in base.SOURCES} | {rtl.p.MON}
    files = {n: v for n,v in projected.items() if not n.startswith("tb_")}
    for n in ("rtl/m08/m08_m085_ps_reset_observe.v", "rtl/m08_d3c_fabric_por.v"):
        files[Path(n).name] = pinned(n)
    if set(files) != expected:
        raise ValueError("native RTL source closure")
    tcl = owner.project(pinned(base.SCRIPT), ROUTE_EDITS)
    # Carry the matching owner source and output-only PID1 projection for review,
    # not synthesis, Linux build, or a package release.
    linux = owner.sources(hidden)
    linux["m08_option_b_console_init.c"] = owner.project(
        pinned("kernel/m08_option_b_console_init.c"), [
            ("/option_b_capture", "/option_b_profile_capture_v2"),
            ("M08_OPTION_B_CAPTURE_BEGIN", "M08_OPTION_B_GUARDED_CAPTURE_BEGIN"),
            ("M08_OPTION_B_CAPTURE_END", "M08_OPTION_B_GUARDED_CAPTURE_END"),
        ])
    linux["Kbuild.option_b"] = pinned("kernel/Kbuild.option_b")
    linux["m08_option_b_review.dtso"] = pinned("kernel/m08_option_b_review.dtso")
    return files, tcl, linux

def parse_route(path, hidden):
    rows = path.read_text().splitlines()
    result = dict(x.split("=",1) for x in rows)
    expected = dict(status="OFFLINE_NBO1_OPTION_B_GUARDED_ROUTE_ONLY",
                    profile=f"NBO1_{hidden}_16_TRACE_GUARDED", geometry=f"{hidden},16,1",
                    window_bytes="1048576", pool_base="0x7fe00000", physical_release="NO",
                    bitstream="NOT_CREATED", fan_request="ACTIVE_LOW_CONSTANT_ZERO", abi="0x00020000")
    if len(rows)!=len(result) or any(result.get(k)!=v for k,v in expected.items()):
        raise ValueError("guarded route identity")
    return result

def input_paths():
    return set(PINS) | set(owner.PINS) | {
        "scripts/m08_option_b_guarded_native.py",
        *("rtl/m08/"+n for n in rtl.PINS),
        *("rtl/m08/"+n for n in rtl.p.PINS),
        "rtl/m08/"+rtl.p.MON, "rtl/m08/"+rtl.p.UNIT,
    }

def stage(out, hidden):
    if not out.is_absolute() or out.resolve().is_relative_to(ROOT.parents[1]):
        raise ValueError("external directory required")
    files,tcl,linux = sources(hidden)
    rev = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    originals = {}
    for name in sorted(input_paths()):
        raw=(ROOT/name).read_bytes()
        committed=subprocess.check_output(["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT)
        if raw != committed:
            raise ValueError("uncommitted input "+name)
        originals[name]=raw
    out.mkdir(exist_ok=False)
    for prefix,data in (("originals",originals),("rtl_snapshot",files),
                        ("owner_source",linux),("route",{"guarded_route.tcl":tcl})):
        for name,raw in data.items():
            path=out/prefix/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
    manifest=dict(schema="m08-option-b-guarded-native-input-v1", revision=rev, hidden=hidden,
                  abi=owner.ABI, frame_bytes=owner.FRAME_BYTES, capture_bytes=1024*owner.FRAME_BYTES,
                  trace_cap=1,trace_mode=0, owner_enabled=False,physical_authorized=False,
                  bitstream_created=False,original_sha256={n:sha(v) for n,v in originals.items()},
                  rtl_sha256={n:sha(v) for n,v in files.items()},
                  owner_sha256={n:sha(v) for n,v in linux.items()},route_tcl_sha256=sha(tcl))
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return manifest

def route(out,hidden):
    receipt=out/"receipt"
    result=dict(status="INCOMPLETE",hidden=hidden,abi=owner.ABI,physical_authorized=False,
                board_access=False,bitstream_created=False,route_observed=False)
    try:
        manifest=stage(receipt,hidden)
        result["revision"]=manifest["revision"]
        vivado=shutil.which("vivado")
        if not vivado:
            raise ValueError("source Vivado 2025.2 settings")
        with (receipt/"vivado_stdout.txt").open("x") as log:
            subprocess.run([vivado,"-mode","batch","-source",str(receipt/"route/guarded_route.tcl"),
                            "-log",str(out/"vivado.log"),"-journal",str(out/"vivado.jou"),
                            "-tclargs",str(out),str(receipt/"rtl_snapshot"),str(hidden)],
                           cwd=out,stdout=log,stderr=subprocess.STDOUT,check=True)
        result.update(status="M08_OPTION_B_GUARDED_NATIVE_ROUTE_REVIEW_ONLY",route_observed=True,
                      native=parse_route(out/"native_route_result.txt",hidden))
    except Exception as exc:
        result["error"]=str(exc)
    finally:
        receipt.mkdir(exist_ok=True)
        for path in sorted(out.iterdir()):
            if path.is_file() and path.suffix in (".txt",".rpt",".log",".jou",".tcl",".v",".xdc"):
                shutil.copyfile(path,receipt/path.name)
        project=out/"project"
        for path in sorted(project.rglob("*")):
            if path.is_file() and (path.suffix in (".bd",".xci",".hwh",".rpt") or
                                   path.name in ("psu_init.c","psu_init.h","psu_init.tcl","runme.log")):
                dest=receipt/path.relative_to(out)
                dest.parent.mkdir(parents=True,exist_ok=True)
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
        with tarfile.open(out/"original_option_b_guarded_native_route.tar.gz","x:gz") as ar:
            ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/"original_option_b_guarded_native_route.tar.gz")
    return 0 if result["status"]=="M08_OPTION_B_GUARDED_NATIVE_ROUTE_REVIEW_ONLY" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hidden",type=int,choices=(32,1000),required=True)
    modes=ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--source-out",type=Path)
    modes.add_argument("--out",type=Path)
    a=ap.parse_args()
    if a.source_out is not None:
        stage(a.source_out,a.hidden)
        print("M08_OPTION_B_GUARDED_NATIVE_SOURCE_PASS hidden="+str(a.hidden))
        return 0
    out=a.out.resolve(strict=True)
    root=(Path.home()/"Thesis_Evidence/M08").resolve()
    if out.parent!=root or not out.name.startswith("m08_option_b_guarded_native_route_") or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh mktemp evidence directory required")
    return route(out,a.hidden)

if __name__=="__main__":
    raise SystemExit(main())
