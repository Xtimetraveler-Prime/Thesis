#!/usr/bin/env python3
"""Repair exact failed Test3 PMU build; board off, no physical authority.

Preserve native boot-time FSBL backup and all watchdog/error actions.
Permit the backup only in the reviewed PMU reservation, before the seal.
Never change recovery, security, thermal, scheduler or BSP flags.
"""
import argparse
import json
import re
import os
from pathlib import Path
import shutil
import subprocess
import tarfile

from m08_m085_test3_pmu_native import (
    ROOT, HEADER, VITIS_RUNNER, PMU_SHA, CONFIG_SHA, PMU_ARCHIVE,
    verify_prior, successful_build, INPUTS as OLD_INPUTS)
from m08_m085_boot_integration_review import ARCHIVES, find_archive, read_archive, sha, git_blob
from m08_m085_boot_firmware_review import write
from m08_m085_boot_firmware_resume import loaded_config
from m08_m085_pmu_review import identify_app, is_microblaze_elf
from m08_m085_pmu_resume import app_sources, check_sources
from m08_m085_native_boot_review import run
from m08_m085_test3_pmu_patch import PATCHES, AUDIT_PINS, PREVIOUS_PATCHES, once

FAILED_SHA="41d7018cdc7a87400311efe227a3523f9670033d87653ea947409989e738a06c"
FAILED_REV="1493e7686150c9bf06b92c808cc738c9db7f199d"
FAILED_BYTES=1639989
RESTART_HEADER_BLOB="eb87a2140155d330892d182f7a621f43274ffe2f"
INPUTS=OLD_INPUTS+("scripts/m08_m085_test3_pmu_repair.py",
                   "tests/test_m08_m085_test3_pmu_repair.py")
PM_GUARD='#if defined(USE_DDR_FOR_APU_RESTART) && defined(ENABLE_SECURE)\n#error Test3 profile does not support DDR-backed FSBL restart\n#endif\n'
PM_REPLACEMENT=r"""/* DDR backup alone is not autonomous recovery. The common boot task
 * must complete before the seal and the copy must be within the fixed
 * PMU reservation. ENABLE_RECOVERY/POS still rejected above. */
"""
COMMON_GUARD=r"""/* Preserve the existing FSBL backup and its error handling. Check
 * the real BSP-derived address, not a synthetic substitute. */
#if defined(USE_DDR_FOR_APU_RESTART) && defined(ENABLE_SECURE)
#if !defined(XPAR_MICROBLAZE_DDR_RESERVE_SA)
#error Test3 requires the native PMU DDR reserve base
#endif
#if FSBL_IMAGE_SIZE != (170U*1024U) || FSBL_STORE_ADDR < 0x7ff00000U || FSBL_STORE_ADDR > (0x80000000U - FSBL_IMAGE_SIZE)
#error Test3 FSBL backup outside the reviewed PMU DDR reservation
#endif
#endif
"""

def repair_sources(pm,common):
    pm=once(pm.decode("ascii"),PM_GUARD,PM_REPLACEMENT)
    common=once(common.decode("ascii"),'#include "xpfw_mod_wdt.h"\n',
                '#include "xpfw_mod_wdt.h"\n\n'+COMMON_GUARD)
    common=once(common,"\t\tStatus = XPfw_StoreFsblToDDR();\n\t\tif (XST_SUCCESS != Status) {",
                "\t\tStatus = XPfw_StoreFsblToDDR();\n\t\tif (XST_SUCCESS != Status) {\n"
                "\t\t\tM085Test3CommonFailed = 1U;")
    # Keep the vendor call and reporting, including failed backup. Never
    # turn that failure into a lifetime readiness signal.
    return {"xpfw_mod_pm.c":pm.encode("ascii"),"xpfw_mod_common.c":common.encode("ascii")}

def validate_failed(old):
    if len(old)!=48 or old["receipt/owner_revision.txt"].decode().strip()!=FAILED_REV:
        raise ValueError("unexpected original failed receipt revision or ledger")
    result=json.loads(old["receipt/result.json"])
    expected={"status":"INCOMPLETE","profile":"TEST3_PMU_LIFETIME_BUILD_ONLY",
              "workspace_modified":True,"pmu_built":False,"physical_release":False,
              "arm_enabled":False,"boot_authorized":False,"bitstream_created":False,
              "error":"actual Test3 PMU compile/link success not established"}
    if result!=expected:raise ValueError("not the reviewed native failure")
    log=old["receipt/vitis_stdout.txt"].decode()
    if (log.count("error: #error Test3 profile does not support DDR-backed FSBL restart")!=1 or
        log.splitlines()[-1:]!=["exit=0"] or
        "ninja: build stopped: subcommand failed." not in log or
        len(re.findall(r"\berror:",log))!=1 or "Linking C executable" in log):
        raise ValueError("native failure signature changed")
    if (len(old["receipt/observed_pmufw.elf"])!=867904 or
        sha(old["receipt/observed_pmufw.elf"])!=PMU_SHA or
        old["receipt/observed_pmufw.elf"]!=old["receipt/accepted_pmufw.elf"] or
        sha(old["receipt/accepted_original_pmu.tar.gz"])!=PMU_ARCHIVE):
        raise ValueError("prior PMU identity changed")
    for name,fn in PATCHES.items():
        if fn(old["receipt/original/"+name])!=old["receipt/patched/"+name]:
            raise ValueError("failed source transform mismatch: "+name)
    for name,pin in AUDIT_PINS.items():
        if git_blob(old["receipt/audit/"+name])!=pin:
            raise ValueError("failed audit pin changed: "+name)
    if old["receipt/patched/"+Path(HEADER).name]!=old["receipt/inputs/"+HEADER]:
        raise ValueError("failed header changed")
    return json.loads(old["receipt/expected_app_hashes.json"])

def repair(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":"TEST3_PMU_LIFETIME_REPAIR_BUILD_ONLY",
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
        fail_path=find_archive(base,"original_test3_pmu_native.tar.gz",FAILED_SHA)
        original=fail_path.read_bytes()
        if len(original)!=FAILED_BYTES or sha(original)!=FAILED_SHA:
            raise ValueError("original failed archive changed")
        failed=read_archive(fail_path,FAILED_SHA)
        manifest=validate_failed(failed)
        write(receipt,"original_failed_test3_pmu_native.tar.gz",original)
        for name in OLD_INPUTS:
            if (ROOT/name).read_bytes()!=failed["receipt/inputs/"+name]:
                raise ValueError("original build input drift: "+name)
        accepted,cfg=verify_prior(base,receipt)
        if cfg!=failed["receipt/reviewed_config.words"] or sha(cfg)!=CONFIG_SHA:
            raise ValueError("accepted PMU config changed")
        expected=json.loads(accepted["receipt/expected_app_hashes.json"])
        for name in (*PATCHES,Path(HEADER).name):
            expected["src/"+name]=sha(failed["receipt/patched/"+name])
        check_sources(manifest,expected)
        baseline=find_archive(base,*ARCHIVES["pmu_base"])
        workspace=baseline.parent/"vitis_workspace"
        core,elf,db=identify_app(workspace)
        src=core.parent;app=src.parent
        check_sources(app_sources(app),expected)
        if elf.read_bytes()!=failed["receipt/observed_pmufw.elf"]:
            raise ValueError("workspace ELF differs from exact failed state")
        for name in ("compile_commands.json","CMakeCache.txt"):
            data=(db.parent/name).read_bytes()
            if data!=failed["receipt/build_inputs/"+name]:
                raise ValueError("native build configuration changed: "+name)
            write(receipt,"build_inputs/"+name,data)
        restart=(src/"xpfw_restart.h").read_bytes()
        if git_blob(restart)!=RESTART_HEADER_BLOB:
            raise ValueError("unexpected vendor FSBL backup geometry source")
        write(receipt,"audit/xpfw_restart.h",restart)
        for name in (*PATCHES,Path(HEADER).name):
            data=(src/name).read_bytes()
            if data!=failed["receipt/patched/"+name]:
                raise ValueError("workspace differs from exact failed source: "+name)
            write(receipt,"failed_source/"+name,data)
        changed=repair_sources((src/"xpfw_mod_pm.c").read_bytes(),
                               (src/"xpfw_mod_common.c").read_bytes())
        for name,data in changed.items():
            write(receipt,"repaired_source/"+name,data)
        vitis=shutil.which("vitis")
        if not vitis or not shutil.which(cross+"readelf"):
            raise ValueError("source Vitis 2025.2 settings; readelf required")
        # Capture the actual compiler's active backup/feature definitions
        # from the existing common translation unit before changing it.
        # Use the native compile DB, not caller-provided flags.
        import shlex
        rows=[x for x in json.loads(db.read_text())
              if Path(x["file"]).resolve()==(src/"xpfw_mod_common.c").resolve()]
        if len(rows)!=1:raise ValueError("no unique native common compile command")
        argv=shlex.split(rows[0]["command"])
        if len(argv)<4 or argv.count("-o")!=1 or argv.count("-c")!=1:
            raise ValueError("unexpected native command shape")
        idx=argv.index("-o");del argv[idx:idx+2];argv.remove("-c")
        if run(argv+["-E","-dM"],Path(rows[0]["directory"]),
               receipt/"native_common_macros.txt"):
            raise RuntimeError("native common preprocessor review failed")
        macros=(receipt/"native_common_macros.txt").read_text(errors="replace")
        for key in ("ENABLE_EM","ENABLE_MOD_OVERTEMP","ENABLE_SCHEDULER",
                    "ENABLE_SECURE","USE_DDR_FOR_APU_RESTART","XPAR_MICROBLAZE_DDR_RESERVE_SA"):
            if not re.search(r"(?m)^#define "+key+r"(?:\s|$)",macros):
                raise ValueError("expected native feature absent: "+key)
        for key in ("ENABLE_RECOVERY","ENABLE_POS","ENABLE_CUSTOM_MOD",
                    "ENABLE_RUNTIME_OVERTEMP","ENABLE_CSU_MULTIBOOT"):
            if re.search(r"(?m)^#define "+key+r"(?:\s|$)",macros):
                raise ValueError("unsupported actual native feature: "+key)
        # Compile-time bounds in repaired common enforce real expansion
        # of FSBL_STORE_ADDR and FSBL_IMAGE_SIZE without guessing.
        result["workspace_modified"]=True
        for name,data in changed.items():
            (src/name).write_bytes(data)
            expected["src/"+name]=sha(data)
        # Force a new compile of the unchanged exact core observer, too,
        # so the next receipt proves all three objects linked together.
        (src/"xpfw_core.c").touch()
        check_sources(app_sources(app),expected)
        write(receipt,"expected_app_hashes.json",(json.dumps(expected,indent=2)+"\n").encode())
        rc=run([vitis,"-s",receipt/"inputs"/VITIS_RUNNER],out,
               receipt/"vitis_stdout.txt",dict(os.environ,M085_PMU_EXISTING_WORKSPACE=str(workspace)))
        log=(receipt/"vitis_stdout.txt").read_text(errors="replace")
        if rc or not successful_build(log):
            raise RuntimeError("actual repaired Test3 PMU compile/link success not established")
        check_sources(app_sources(app),expected)
        if identify_app(workspace)!=(core,elf,db):
            raise ValueError("native PMU mapping changed")
        candidate=elf.read_bytes()
        if sha(candidate)==PMU_SHA or not is_microblaze_elf(candidate):
            raise ValueError("unchanged or invalid repaired ELF")
        result["config_load_address"]=loaded_config(candidate,cfg)
        write(receipt,"test3_pmufw.elf",candidate)
        if run([cross+"readelf","-h","-lW","-sW",receipt/"test3_pmufw.elf"],
               out,receipt/"pmufw.readelf"):
            raise RuntimeError("native ELF review failed")
        symbols=(receipt/"pmufw.readelf").read_text()
        result["observed_symbols"]={n:bool(re.search(r"\b"+n+r"(?:\.\w+)*\s*$",symbols,re.M))
            for n in ("M085Test3Lifetime","M085Test3CommonReady","M085Test3ObserveEvent",
                      "M085Test3ObserveIpi","M085EmReady","M085OvertempReady","OverTempHandler",
                      "EmEventHandler","XPfw_StoreFsblToDDR","XPfw_RecoveryHandler")}
        result.update(status="TEST3_PMU_REPAIR_NATIVE_BUILD_ONLY_PASS",pmu_built=True,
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
        with tarfile.open(out/"original_test3_pmu_repair.tar.gz","x:gz") as ar:
            ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/"original_test3_pmu_repair.tar.gz")
    return 0 if result["pmu_built"] else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    a=ap.parse_args()
    base,out=a.evidence_root.resolve(strict=True),a.out.resolve(strict=True)
    if (out.parent!=base or not out.name.startswith("m08_m085_test3_pmu_repair_") or
        not out.is_dir() or any(out.iterdir())):
        ap.error("use fresh empty output directory under M08")
    return repair(base,out,a.cross)

if __name__=="__main__":
    raise SystemExit(main())
