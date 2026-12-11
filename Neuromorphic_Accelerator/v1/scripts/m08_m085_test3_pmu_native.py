#!/usr/bin/env python3
"""Build-only Test3 PMU lifetime witness; exact accepted workspace, no board."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

from m08_m085_boot_integration_review import ROOT, ARCHIVES, find_archive, read_archive, sha, git_blob
from m08_m085_boot_firmware_review import write
from m08_m085_boot_firmware_resume import loaded_config
from m08_m085_pmu_review import identify_app, is_microblaze_elf
from m08_m085_pmu_resume import app_sources, check_sources
from m08_m085_native_boot_review import run
from m08_m085_test3_pmu_patch import PATCHES, AUDIT_PINS, PREVIOUS_PATCHES

PMU_ARCHIVE="c7ba0aa2ac93ad707fd6e13e97fe8ceeef29a6ad9c4d1926bb7bfcb9b55dd49e"
PMU_REV="2aec6e07075f605d6abefc868835cb2aee5eac01"
PMU_SHA="8956dc3f65799d1a3c43e6cca1dc14e1e6aa704a268b2b50d03d1827d255d697"
CONFIG_SHA="3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4"
HEADER="firmware/boot/m085_test3_lifetime.h"
VITIS_RUNNER="scripts/m08_m085_vitis_pmu_resume.py"
INPUTS=(HEADER,VITIS_RUNNER,"scripts/m08_m085_test3_pmu_patch.py",
        "scripts/m08_m085_test3_pmu_native.py","scripts/m08_m085_boot_integration_review.py",
        "scripts/m08_m085_boot_firmware_review.py","scripts/m08_m085_boot_firmware_resume.py",
        "scripts/m08_m085_pmu_review.py","scripts/m08_m085_pmu_resume.py",
        "scripts/m08_m085_native_boot_review.py","tests/test_m08_m085_test3_lifetime.py",
        "tests/m08_m085_test3_lifetime_test.c")

def successful_build(log):
    return ("Vitis v2025.2" in log and
            "M085_EXISTING_PATCHED_PMU_BUILD_RETURNED" in log and
            "Build Finished successfully" in log and log.splitlines()[-1:]==["exit=0"] and
            all(re.search(r"Building C object[^\n]*"+re.escape(n)+r"\.(?:obj|o)",log)
                for n in PATCHES) and
            re.search(r"Linking C executable[^\n]*m085_pmu_app\.elf",log) is not None and
            not re.search(r"(?im)^\s*(?:FAILED:|ninja: build stopped|\[ERROR\]:|m085_pmu_app build failed)|\berror:",log))

def verify_prior(base,receipt):
    path=find_archive(base,"original_boot_firmware_resume.tar.gz",PMU_ARCHIVE)
    old=read_archive(path,PMU_ARCHIVE)
    result=json.loads(old["receipt/result.json"])
    if (len(old)!=25 or old["receipt/owner_revision.txt"].decode().strip()!=PMU_REV or
        result.get("status")!="PMU_RECOVERY_NATIVE_BUILD_ONLY_PASS" or
        result.get("pmu_built") is not True or result.get("pmu_sha256")!=PMU_SHA or
        any(result.get(k) is not False for k in ("physical_release","arm_enabled","boot_authorized"))):
        raise ValueError("not accepted final native PMU receipt")
    previous=old["receipt/patched_pmufw.elf"]
    cfg=old["receipt/reviewed_config.words"]
    if (len(previous)!=867904 or sha(previous)!=PMU_SHA or not is_microblaze_elf(previous) or
        len(cfg)!=1772 or sha(cfg)!=CONFIG_SHA or loaded_config(previous,cfg)!=0xffdd17f4):
        raise ValueError("accepted native PMU or exact configuration mismatch")
    archive=path.read_bytes()
    if sha(archive)!=PMU_ARCHIVE:raise ValueError("accepted original archive changed")
    write(receipt,"accepted_original_pmu.tar.gz",archive)
    write(receipt,"accepted_pmufw.elf",previous)
    write(receipt,"reviewed_config.words",cfg)
    return old,cfg

def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":"TEST3_PMU_LIFETIME_BUILD_ONLY",
            "physical_release":False,"arm_enabled":False,"boot_authorized":False,
            "workspace_modified":False,"pmu_built":False,"bitstream_created":False}
    elf=None
    try:
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            tracked=subprocess.check_output(["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT)
            if data!=tracked:raise ValueError("uncommitted input: "+name)
            write(receipt,"inputs/"+name,data)
        old,cfg=verify_prior(base,receipt)
        baseline=find_archive(base,*ARCHIVES["pmu_base"])
        workspace=baseline.parent/"vitis_workspace"
        core,elf,db=identify_app(workspace)
        app=core.parent.parent
        expected=json.loads(old["receipt/expected_app_hashes.json"])
        check_sources(app_sources(app),expected)
        if (sha(elf.read_bytes())!=PMU_SHA or core.read_bytes()!=old["receipt/corrected_pm_core.c"]):
            raise ValueError("native workspace is not accepted Test2 PMU state")
        for name in ("compile_commands.json","CMakeCache.txt"):
            actual=(db.parent/name).read_bytes()
            write(receipt,"build_inputs/"+name,actual)
        # Explicitly archive exact active commands; the prior manifest
        # binds all native source files. Do not edit flags or the BSP.
        if db.read_bytes()!=old["receipt/build_inputs/compile_commands.json"]:
            raise ValueError("native compile database differs from accepted receipt")
        src=core.parent
        changed={}
        for name,patch in PATCHES.items():
            original=(src/name).read_bytes()
            changed[name]=patch(original)
            write(receipt,"original/"+name,original)
            write(receipt,"patched/"+name,changed[name])
        for name,pin in AUDIT_PINS.items():
            data=(src/name).read_bytes()
            if git_blob(data)!=pin:raise ValueError("native event audit source pin mismatch: "+name)
            write(receipt,"audit/"+name,data)
        for name in PREVIOUS_PATCHES:
            write(receipt,"audit/"+name,(src/name).read_bytes())
        header=Path(HEADER).name
        if (src/header).exists():raise ValueError("unexpected previous Test3 header")
        changed[header]=(ROOT/HEADER).read_bytes()
        write(receipt,"patched/"+header,changed[header])
        vitis=shutil.which("vitis")
        if not vitis or not shutil.which(cross+"readelf"):
            raise ValueError("source Vitis 2025.2 settings; AArch64 readelf required")
        # No workspace change before all checks and exact patch preparation.
        result["workspace_modified"]=True
        for name,data in changed.items():
            (src/name).write_bytes(data)
            expected["src/"+name]=sha(data)
        check_sources(app_sources(app),expected)
        write(receipt,"expected_app_hashes.json",(json.dumps(expected,indent=2)+"\n").encode())
        rc=run([vitis,"-s",receipt/"inputs"/VITIS_RUNNER],out,
               receipt/"vitis_stdout.txt",dict(os.environ,M085_PMU_EXISTING_WORKSPACE=str(workspace)))
        log=(receipt/"vitis_stdout.txt").read_text(errors="replace")
        if rc or not successful_build(log):
            raise RuntimeError("actual Test3 PMU compile/link success not established")
        check_sources(app_sources(app),expected)
        if identify_app(workspace)!=(core,elf,db):raise ValueError("native PMU mapping changed")
        candidate=elf.read_bytes()
        if sha(candidate)==PMU_SHA or not is_microblaze_elf(candidate):
            raise ValueError("unchanged or invalid candidate ELF")
        result["config_load_address"]=loaded_config(candidate,cfg)
        write(receipt,"test3_pmufw.elf",candidate)
        if run([cross+"readelf","-h","-lW","-sW",receipt/"test3_pmufw.elf"],
               out,receipt/"pmufw.readelf"):
            raise RuntimeError("native ELF review failed")
        # Symbols may be inlined/renamed by LTO; report presence only.
        symbols=(receipt/"pmufw.readelf").read_text()
        result["observed_symbols"]={n:bool(re.search(r"\b"+n+r"(?:\.\w+)*\s*$",symbols,re.M))
            for n in ("M085Test3Lifetime","M085Test3CommonReady","M085Test3ObserveEvent",
                      "M085Test3ObserveIpi","M085EmReady","M085OvertempReady","OverTempHandler","EmEventHandler")}
        result.update(status="TEST3_PMU_NATIVE_BUILD_ONLY_PASS",pmu_built=True,
                      pmu_sha256=sha(candidate),pmu_bytes=len(candidate))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        if elf is not None and elf.is_file():
            write(receipt,"observed_pmufw.elf",elf.read_bytes())
        write(receipt,"result.json",(json.dumps(result,indent=2)+"\n").encode())
        ledger=[sha(q.read_bytes())+"  "+q.relative_to(receipt).as_posix()
                for q in sorted(receipt.rglob("*")) if q.is_file()]
        write(receipt,"SHA256SUMS",("\n".join(ledger)+"\n").encode())
        with tarfile.open(out/"original_test3_pmu_native.tar.gz","x:gz") as ar:
            ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/"original_test3_pmu_native.tar.gz")
    return 0 if result["pmu_built"] else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    a=ap.parse_args()
    base,out=a.evidence_root.resolve(strict=True),a.out.resolve(strict=True)
    if (out.parent!=base or not out.name.startswith("m08_m085_test3_pmu_native_") or
        not out.is_dir() or any(out.iterdir())):
        ap.error("use fresh empty output directory under M08")
    return build(base,out,a.cross)

if __name__=="__main__":
    raise SystemExit(main())
