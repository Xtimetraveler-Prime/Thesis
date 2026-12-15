#!/usr/bin/env python3
"""Resume only failed PMU build from exact owner receipt; no board access."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tarfile

from m08_m085_boot_integration_review import ROOT, ARCHIVES, find_archive, read_archive, sha
from m08_m085_boot_firmware_patch import config_bytes, patch_core
from m08_m085_boot_firmware_review import write, PMU_SHA
from m08_m085_native_boot_review import run
from m08_m085_pmu_resume import app_sources, check_sources
from m08_m085_pmu_review import identify_app, is_microblaze_elf

FAILED_SHA = "d81553f34370fa3c077ef5e3668efa60099b6ef111c449c4178a6577e882c06e"
FAILED_REV = "c161f535eb8ebca999fc21f379f78a4019d19cb4"
FSBL_SHA = "ac48544bf4af29455aa63bdfd63099b2cdc1ded75c539306731e7575a7a4e934"
INPUTS = ("scripts/m08_m085_boot_firmware_resume.py",
          "scripts/m08_m085_boot_firmware_patch.py",
          "scripts/m08_m085_vitis_pmu_resume.py",
          "scripts/m08_m085_boot_firmware_review.py",
          "scripts/m08_m085_boot_integration_review.py",
          "scripts/m08_m085_native_boot_review.py",
          "scripts/m08_m085_pmu_resume.py", "scripts/m08_m085_pmu_review.py",
          "scripts/m08_m085_pmu_patch.py", "scripts/m08_m085_pmu_em_patch.py",
          "firmware/boot/m085_pm_config_match.h",
          "tests/test_m08_m085_boot_firmware_resume.py")


def successful_build(log):
    return ("Vitis v2025.2" in log and
            "M085_EXISTING_PATCHED_PMU_BUILD_RETURNED" in log and
            "Build Finished successfully" in log and
            bool(re.search(r"Building C object[^\n]*pm_core\.c\.(?:obj|o)", log)) and
            bool(re.search(r"Linking C executable[^\n]*m085_pmu_app\.elf", log)) and
            not re.search(r"(?im)^\s*(?:FAILED:|ninja: build stopped|\[ERROR\]:|m085_pmu_app build failed)|\berror:", log))


def loaded_config(elf, expected):
    """Actual words in file-backed PMU LOAD, not incidental debug bytes."""
    if not is_microblaze_elf(elf) or elf[5] != 1 or len(expected)!=1772:
        raise ValueError("expected native little-endian MicroBlaze executable and 443 words")
    off = struct.unpack_from("<I", elf, 28)[0]
    stride, count = struct.unpack_from("<HH", elf, 42)
    if stride != 32 or off + count * stride > len(elf):
        raise ValueError("invalid ELF program headers")
    locations = []
    for i in range(count):
        typ, pos, va, pa, fs, ms, flags, align = struct.unpack_from("<8I", elf, off + i * stride)
        if typ != 1:
            continue
        if pos + fs > len(elf) or fs > ms or va != pa or not (0xffdc0000 <= pa <= pa + ms <= 0xffde0000):
            raise ValueError("PMU LOAD outside reviewed local RAM")
        data = elf[pos:pos+fs]
        index = data.find(expected)
        while index >= 0:
            if (pa + index) % 4 == 0:
                locations.append(pa + index)
            index = data.find(expected, index + 1)
    if len(locations) != 1:
        raise ValueError("unique reviewed config in PMU LOAD not established")
    return locations[0]


def resume(base, out, cross):
    receipt = out/"receipt"
    receipt.mkdir()
    result = {"status":"INCOMPLETE", "physical_release":False, "arm_enabled":False,
              "boot_authorized":False, "fsbl_rebuilt":False, "pmu_built":False,
              "workspace_modified":False}
    elf = None
    try:
        rev = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            if data != subprocess.check_output(["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT):
                raise ValueError("uncommitted input: "+name)
            write(receipt,"inputs/"+name,data)
        failed = read_archive(find_archive(base,"original_boot_firmware_review.tar.gz",FAILED_SHA),FAILED_SHA)
        if failed["receipt/owner_revision.txt"].decode().strip()!=FAILED_REV:
            raise ValueError("failed receipt revision")
        fs=failed["receipt/fsbl.elf"]
        if sha(fs)!=FSBL_SHA or sha(failed["receipt/pmufw.elf"])!=PMU_SHA:
            raise ValueError("prior firmware ELF changed")
        address, config=config_bytes(fs)
        if config!=failed["receipt/reviewed_config.words"] or address!=0xfffcc280:
            raise ValueError("accepted FSBL config mismatch")
        write(receipt,"accepted_fsbl.elf",fs)
        write(receipt,"reviewed_config.words",config)
        result["accepted_fsbl_sha256"]=FSBL_SHA
        for key in ("pmu","pmu_base"):
            name,digest=ARCHIVES[key]
            path=find_archive(base,name,digest)
            if key=="pmu":
                prior=read_archive(path,digest)
            else:
                workspace=path.parent/"vitis_workspace"
        p,elf,db=identify_app(workspace)
        app=p.parent.parent
        if sha(elf.read_bytes())!=PMU_SHA:
            raise ValueError("workspace PMU executable is not unchanged accepted baseline")
        expected=json.loads(prior["receipt/expected_patched_app_hashes.json"])
        for name,data in failed.items():
            if name.startswith("receipt/patched/pmu/"):
                expected["src/"+Path(name).name]=sha(data)
        check_sources(app_sources(app),expected)
        if p.read_bytes()!=failed["receipt/patched/pmu/pm_core.c"]:
            raise ValueError("workspace not at failed source state")
        for name in ("compile_commands.json","CMakeCache.txt"):
            write(receipt,"build_inputs/"+name,(db.parent/name).read_bytes())
        corrected=patch_core(failed["receipt/original/pmu/pm_core.c"])
        if corrected==p.read_bytes():
            raise ValueError("no changed core patch")
        write(receipt,"failed_pm_core.c",p.read_bytes())
        write(receipt,"corrected_pm_core.c",corrected)
        vitis=shutil.which("vitis")
        if not vitis or not shutil.which(cross+"readelf"):
            raise ValueError("source Vitis settings; readelf required")
        p.write_bytes(corrected)
        result["workspace_modified"]=True
        expected["src/pm_core.c"]=sha(corrected)
        check_sources(app_sources(app),expected)
        write(receipt,"expected_app_hashes.json",(json.dumps(expected,indent=2)+"\n").encode())
        rc=run([vitis,"-s",receipt/"inputs/scripts/m08_m085_vitis_pmu_resume.py"],
               out,receipt/"vitis_resume_stdout.txt",
               dict(os.environ,M085_PMU_EXISTING_WORKSPACE=str(workspace)))
        log=(receipt/"vitis_resume_stdout.txt").read_text(errors="replace")
        if rc or not successful_build(log):
            raise RuntimeError("actual PMU compile/link success not established")
        check_sources(app_sources(app),expected)
        if identify_app(workspace)!=(p,elf,db):
            raise ValueError("native PMU compile mapping changed")
        data=elf.read_bytes()
        if sha(data)==PMU_SHA:
            raise ValueError("unchanged PMU executable")
        result["config_load_address"]=loaded_config(data,config)
        write(receipt,"patched_pmufw.elf",data)
        if run([cross+"readelf","-h","-lW","-sW",receipt/"patched_pmufw.elf"],out,receipt/"pmufw.readelf"):
            raise RuntimeError("readelf failed")
        symbols=(receipt/"pmufw.readelf").read_text()
        # LTO may rename or inline functions. These address-taken handlers
        # and data are expected; missing symbols require independent review.
        result["safety_symbols"]={name:bool(re.search(r"\b"+name+r"(?:\.\w+)*\s*$",symbols,re.M))
                                  for name in ("m085ReviewedConfig","M085EmReady","m085OtRegistered",
                                               "OverTempHandler","EmEventHandler")}
        result["pmu_sha256"]=sha(data)
        result["pmu_built"]=True
        result["status"]="PMU_RECOVERY_NATIVE_BUILD_ONLY_PASS"
    except Exception as exc:
        result["error"]=str(exc)
    finally:
        if elf is not None and elf.is_file():
            write(receipt,"observed_pmufw.elf",elf.read_bytes())
        write(receipt,"result.json",(json.dumps(result,indent=2)+"\n").encode())
        ledger=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix()
                for p in sorted(receipt.rglob("*")) if p.is_file()]
        write(receipt,"SHA256SUMS",("\n".join(ledger)+"\n").encode())
        with tarfile.open(out/"original_boot_firmware_resume.tar.gz","x:gz") as a:
            a.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    return 0 if result["pmu_built"] else 1


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    a=ap.parse_args()
    if not a.out.is_dir() or any(a.out.iterdir()):
        ap.error("fresh empty --out required")
    return resume(a.evidence_root.resolve(),a.out.resolve(),a.cross)

if __name__=="__main__":
    raise SystemExit(main())
