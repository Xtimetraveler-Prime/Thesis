#!/usr/bin/env python3
"""Incremental native FSBL-only JTAG staging candidate and exact DCP audit.
No device connection, bitstream, boot image, flash or physical release.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

from m08_m085_boot_integration_review import ROOT, ARCHIVES, find_archive, read_archive, sha
from m08_m085_boot_firmware_patch import config_bytes
from m08_m085_boot_firmware_review import write
from m08_m085_native_boot_review import run
from m08_m085_volatile_fsbl_patch import patch_volatile

BASE_FW=("original_boot_firmware_review.tar.gz","d81553f34370fa3c077ef5e3668efa60099b6ef111c449c4178a6577e882c06e")
ROUTE=("original_native_route_review.tar.gz","257eefb59e0cdb5f7e5c6430f11af887754ef250aa96f8ecdec6826b8d5b565a")
FSBL_SHA="ac48544bf4af29455aa63bdfd63099b2cdc1ded75c539306731e7575a7a4e934"
DCP_SHA="19870b45a87a4c33783e09566bbfc1465ee6a3bf6a24158d6e77c8854101dad6"
DCP_REL="project/m085_native_route.runs/impl_1/m085_native_route_wrapper_routed.dcp"
INPUTS=("scripts/m08_m085_volatile_fsbl_review.py","scripts/m08_m085_volatile_fsbl_patch.py",
        "scripts/m08_m085_vitis_volatile_fsbl.py","scripts/m08_m085_boot_integration_review.py",
        "scripts/m08_m085_boot_firmware_patch.py","scripts/m08_m085_boot_firmware_review.py",
        "scripts/m08_m085_native_boot_review.py","firmware/boot/m085_volatile_handoff.h",
        "firmware/tfa2025_2/m085_boot_handoff.h","tests/test_m08_m085_volatile_boot.py")

def snapshot_inputs(receipt,inputs):
    rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    write(receipt,"owner_revision.txt",(rev+"\n").encode())
    for name in inputs:
        data=(ROOT/name).read_bytes()
        if data!=subprocess.check_output(["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT):
            raise ValueError("uncommitted source "+name)
        write(receipt,"inputs/"+name,data)
    return rev

def accepted(base,pair):
    p=find_archive(base,*pair)
    return p,read_archive(p,pair[1])

def verify_checkpoint(base):
    p,records=accepted(base,ROUTE)
    checkpoints=json.loads(records["receipt/routed_checkpoints.json"])
    if checkpoints!=[{"path":DCP_REL,"bytes":8724596,"sha256":DCP_SHA}]:
        raise ValueError("unexpected native route checkpoint identity")
    dcp=p.parent/DCP_REL
    if not dcp.is_file() or dcp.is_symlink() or not dcp.resolve().is_relative_to(p.parent.resolve()) or sha(dcp.read_bytes())!=DCP_SHA:
        raise ValueError("accepted routed checkpoint absent or changed")
    return dcp

def build_success(log):
    return ("Vitis v2025.2" in log and "M085_VOLATILE_FSBL_BUILD_RETURNED" in log
            and bool(re.search(r"xfsbl_handoff\.c\.(?:obj|o)",log))
            and bool(re.search(r"(?:-o\s+fsbl\.elf|Linking C executable fsbl\.elf)",log))
            and not re.search(r"(?im)^\s*(?:FAILED:|ninja: build stopped|\[ERROR\]:)|\berror:",log))

def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"arm_enabled":False,"boot_authorized":False,
            "fsbl_built":False,"workspace_modified":False,"bitstream_created":False}
    elf=None
    try:
        snapshot_inputs(receipt,INPUTS)
        dcp=verify_checkpoint(base)
        result["accepted_checkpoint"]={"path":str(dcp),"sha256":DCP_SHA}
        _,prior=accepted(base,BASE_FW)
        before=prior["receipt/fsbl.elf"]
        if sha(before)!=FSBL_SHA:raise ValueError("accepted FSBL ELF mismatch")
        _,config=config_bytes(before)
        write(receipt,"accepted_config.words",config)
        write(receipt,"accepted_fsbl.elf",before)
        console=find_archive(base,*ARCHIVES["console"])
        fsbl=console.parent/"vitis_workspace/m085_review_platform/zynqmp_fsbl"
        elf=fsbl/"build/fsbl.elf"
        if sha(elf.read_bytes())!=FSBL_SHA:raise ValueError("native FSBL workspace not at accepted state")
        for n in ("xfsbl_handoff.c","xfsbl_misc_drivers.c"):
            if (fsbl/n).read_bytes()!=prior["receipt/patched/fsbl/"+n]:
                raise ValueError("native FSBL source changed: "+n)
        for n in ("compile_commands.json","CMakeCache.txt"):
            data=(fsbl/"build"/n).read_bytes()
            if data!=prior["receipt/build_inputs/fsbl/"+n]:
                raise ValueError("native FSBL build mapping changed: "+n)
            write(receipt,"build_inputs/"+n,data)
        source=fsbl/"xfsbl_handoff.c"
        changed=patch_volatile(source.read_bytes())
        write(receipt,"before_handoff.c",source.read_bytes())
        write(receipt,"volatile_handoff.c",changed)
        headers=[(fsbl/Path(n).name,(ROOT/n).read_bytes()) for n in
                 ("firmware/boot/m085_volatile_handoff.h","firmware/tfa2025_2/m085_boot_handoff.h")]
        if any(p.exists() for p,b in headers):raise ValueError("unexpected existing volatile headers")
        vitis=shutil.which("vitis")
        if not vitis or not shutil.which(cross+"readelf"):raise ValueError("source Vitis and install cross readelf")
        for p,b in headers:p.write_bytes(b)
        source.write_bytes(changed)
        result["workspace_modified"]=True
        rc=run([vitis,"-s",receipt/"inputs/scripts/m08_m085_vitis_volatile_fsbl.py"],
               out,receipt/"native_build.txt",dict(os.environ,M085_FSBL_BUILD=str(fsbl/"build")))
        log=(receipt/"native_build.txt").read_text(errors="replace")
        if rc or not build_success(log):raise RuntimeError("native FSBL compile/link not established")
        if source.read_bytes()!=changed or any(p.read_bytes()!=b for p,b in headers):
            raise ValueError("native patch replaced")
        data=elf.read_bytes()
        addr,words=config_bytes(data)
        if sha(data)==FSBL_SHA or words!=config:raise ValueError("changed ELF / exact config missing")
        write(receipt,"volatile_fsbl.elf",data)
        if run([cross+"readelf","-h","-lW","-sW",receipt/"volatile_fsbl.elf"],out,receipt/"fsbl.readelf"):
            raise RuntimeError("readelf failed")
        syms=(receipt/"fsbl.readelf").read_text()
        if not re.search(r"\b0*fffe9e00\s+136\s+OBJECT\s+\w+\s+\w+\s+\d+\s+ATFHandoffParams\s*$",syms,re.M):
            raise ValueError("fixed OCM handoff symbol not established")
        result.update(status="VOLATILE_FSBL_NATIVE_BUILD_ONLY_PASS",fsbl_built=True,
                      config_address=addr,fsbl_sha256=sha(data))
    except Exception as exc:result["error"]=str(exc)
    finally:
        if elf is not None and elf.is_file():write(receipt,"observed_fsbl.elf",elf.read_bytes())
        write(receipt,"result.json",(json.dumps(result,indent=2)+"\n").encode())
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix() for p in sorted(receipt.rglob("*")) if p.is_file()]
        write(receipt,"SHA256SUMS",("\n".join(rows)+"\n").encode())
        with tarfile.open(out/"original_volatile_fsbl_review.tar.gz","x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    return 0 if result["fsbl_built"] else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",type=Path,required=True);ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    a=ap.parse_args();out=a.out.resolve(strict=True);base=a.evidence_root.resolve(strict=True)
    if out.parent!=base or any(out.iterdir()):ap.error("fresh evidence directory required")
    return build(base,out,a.cross)

if __name__=="__main__":raise SystemExit(main())
