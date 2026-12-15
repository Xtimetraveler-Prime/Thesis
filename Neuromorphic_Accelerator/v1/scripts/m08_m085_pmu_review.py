#!/usr/bin/env python3
"""Compile explicit PMU firmware from accepted XSA; never deploy or rerun Vivado."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import re

from m08_m085_native_boot_review import collect, run, compile_pmu_if_exact
from m08_m085_pmu_patch import patch_pm_core, PM_CORE_BLOB

ROOT=Path(__file__).resolve().parents[1]
ACCEPTED_XSA="3a89e0a490042b7413d7628b6aa681c94050416c7c208b3524af105bb5ae49bd"
ACCEPTED_REV="153e91694b6c2fcec59a96b6bc62c8073a40c202"
ACCEPTED_RECEIPT="e1f95a5e837e210a02f0602b52131e363ffb8d6761810d2207e2d14767336070"
INPUTS=("scripts/m08_m085_pmu_review.py","scripts/m08_m085_vitis_pmu_app.py",
        "scripts/m08_m085_native_boot_review.py","scripts/m08_m085_pmu_patch.py")
APP="vitis_workspace/m085_pmu_app"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()

def is_microblaze_elf(data):
    # ELF32 little/big endian, e_machine EM_MICROBLAZE=189, executable.
    if len(data)<52 or data[:5]!=b"\x7fELF\x01" or data[5] not in (1,2):
        return False
    return struct.unpack_from(("<" if data[5]==1 else ">")+"HH",data,16)==(2,189)

def identify_app(workspace):
    """Require real compiled PMU source and actual linked app, not QEMU ELF."""
    app=workspace/"m085_pmu_app"
    if not app.is_dir():
        raise RuntimeError("explicit PMU app directory missing")
    candidates=[]
    for db in sorted(app.rglob("compile_commands.json")):
        build=db.parent
        if "qemu" in build.relative_to(app).parts or db.is_symlink() or not (build/"CMakeCache.txt").is_file():
            continue
        for e in json.loads(db.read_text()):
            p=(Path(e["directory"])/e["file"]).resolve()
            if p.name!="pm_core.c" or not p.is_relative_to(app.resolve()) or not p.is_file() or "qemu" in p.relative_to(app.resolve()).parts:
                continue
            elfs=[x for x in build.glob("*.elf") if x.is_file() and
                  not x.is_symlink() and is_microblaze_elf(x.read_bytes())]
            if len(elfs)==1:
                candidates.append((p,elfs[0],db))
    unique={(p.resolve(),e.resolve(),d.resolve()):(p,e,d) for p,e,d in candidates}
    if len(unique)!=1:
        raise RuntimeError("no unique native PMU pm_core.c compile mapping and MicroBlaze application ELF")
    return next(iter(unique.values()))

def pmu_review(out,xsa):
    receipt=out/"receipt"
    receipt.mkdir()
    result={"status":"INCOMPLETE","accepted_xsa_sha256":ACCEPTED_XSA,
            "pmu_native_baseline":False,"pmu_patch_prepared":False,
            "pmu_patch_compiled":False,"physical_release":False,"arm_enabled":False}
    try:
        data=xsa.read_bytes()
        if sha(data)!=ACCEPTED_XSA:
            raise RuntimeError("input XSA differs from accepted native review")
        (out/"accepted_native_review.xsa").write_bytes(data)
        (receipt/"accepted_native_review.xsa").write_bytes(data)
        (receipt/"input_origin.json").write_text(json.dumps({
            "path":str(xsa),"prior_source_revision":ACCEPTED_REV,
            "prior_archive_sha256":ACCEPTED_RECEIPT},indent=2)+"\n")
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        for path in INPUTS:
            content=(ROOT/path).read_bytes()
            tracked=subprocess.check_output(["git","show",f"{rev}:Neuromorphic_Accelerator/v1/{path}"],cwd=ROOT)
            if content!=tracked:
                raise RuntimeError("uncommitted input: "+path)
            dest=receipt/"inputs"/path
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(content)
        vitis=shutil.which("vitis")
        if not vitis:
            raise RuntimeError("source Vitis 2025.2 settings")
        (receipt/"tool_path.txt").write_text(vitis+"\n")
        env=dict(os.environ,M085_PMU_REVIEW_OUT=str(out))
        if run([vitis,"-s",receipt/"inputs/scripts/m08_m085_vitis_pmu_app.py"],
               out,receipt/"vitis_pmu_stdout.txt",env):
            raise RuntimeError("native PMU application build failed")
        log=(receipt/"vitis_pmu_stdout.txt").read_text(errors="replace")
        if "Vitis v2025.2" not in log or "M085_EXPLICIT_PMU_APP_BUILD_RETURNED" not in log:
            raise RuntimeError("unexpected Vitis version or app build did not return")
        if not re.search(r"Building C object[^\n]*pm_core\.c\.(?:obj|o)",log) or not re.search(r"Linking C executable[^\n]*\.elf",log):
            raise RuntimeError("explicit PMU compilation/link log missing")
        workspace=out/"vitis_workspace"
        p,elf,db=identify_app(workspace)
        original=p.read_bytes()
        (receipt/"original_pm_core.c").write_bytes(original)
        (receipt/"native_baseline_pmufw.elf").write_bytes(elf.read_bytes())
        (receipt/"native_compile_mapping.json").write_text(json.dumps({
            "source":str(p.relative_to(out)),"elf":str(elf.relative_to(out)),
            "compile_database":str(db.relative_to(out)),
            "actual_blob":blob(original),"expected_blob":PM_CORE_BLOB},indent=2)+"\n")
        # Snapshot the entire original app source tree before editing.
        for q in sorted((out/APP).rglob("*")):
            if q.is_symlink() or not q.is_file():
                continue
            if q.suffix not in (".c",".h",".S",".ld",".cmake",".json") and q.name not in ("CMakeLists.txt","Makefile","CMakeCache.txt","build.ninja"):
                continue
            target=receipt/"baseline_app_sources"/q.relative_to(out/APP)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(q,target)
        result["pmu_native_baseline"]=True
        patched=patch_pm_core(original)
        (receipt/"patched_pm_core.c").write_bytes(patched)
        result["pmu_patch_prepared"]=True
        # Only the precise generated native build for the app, not another
        # copy of the source or platform, may be rebuilt.
        compile_pmu_if_exact(out,receipt,workspace/"m085_pmu_app",
                             [(p,patched)],[elf],result)
        if not result["pmu_patch_compiled"]:
            raise RuntimeError(result.get("pmu_rebuild_note","native patch compilation incomplete"))
        if not is_microblaze_elf((receipt/"patched_pmufw.elf").read_bytes()):
            result["pmu_patch_compiled"]=False
            raise RuntimeError("patched artifact is not a MicroBlaze executable")
        result["status"]="PMU_NATIVE_BUILD_ONLY_PASS"
    except Exception as exc:
        result["error"]=str(exc)
    finally:
        # Preserve complete generated application source, build metadata and
        # binary objects of interest, even on failure. QEMU resources excluded.
        collect(out,receipt,"vitis_workspace",lambda q:"qemu" not in q.parts and (
            q.suffix in (".elf",".map",".log",".dts",".dtsi",".yaml",".yml",".cmake",".ld") or
            (q.is_relative_to(out/APP) and q.suffix in (".c",".h",".S",".json")) or
            q.name in ("CMakeCache.txt","CMakeLists.txt","compile_commands.json","build.ninja",
                       "vitis-comp.json","Makefile","xparameters.h","xpfw_config.h")))
        # Never silently replace the immutable original source receipt:
        # original_pm_core.c and native_baseline_pmufw.elf are independent.
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        ledger=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix()
                for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(ledger)+"\n")
        with tarfile.open(out/"original_pmu_review.tar.gz","x:gz") as a:
            a.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/"original_pmu_review.tar.gz")
    return 0 if result["status"]=="PMU_NATIVE_BUILD_ONLY_PASS" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",required=True,type=Path)
    ap.add_argument("--xsa",required=True,type=Path)
    a=ap.parse_args()
    out=a.out.resolve(strict=True)
    base=(Path.home()/"Thesis_Evidence/M08").resolve()
    if out.parent!=base or not out.name.startswith("m08_m085_pmu_review_") or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh mktemp directory under ~/Thesis_Evidence/M08 required")
    return pmu_review(out,a.xsa.resolve(strict=True))

if __name__=="__main__":
    sys.exit(main())
