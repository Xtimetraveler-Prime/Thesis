#!/usr/bin/env python3
"""New native direct PS/PL topology and Vitis boot-component REVIEW ONLY.
No synth/implementation, bitstream, BOOT.BIN, board/flash/SSH, or physical release.
Preserves exact committed first-party inputs and original receipts on failure.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import zipfile
from m08_m085_pmu_patch import patch_pm_core, PM_CORE_BLOB

ROOT=Path(__file__).resolve().parents[1]
RTL=[
    "m08_host_staged_page_bank.sv","m08_paged_m06_lif_engine.v",
    "m08_m085_staged_page_admission.v","m08_m085_axi128_local_capture_engine.v",
    "m08_m085_axi_retained_observer.v","m08_m085_staged_admission_page_candidate.v",
    "m08_m085_staged_admission_bank_bridge.v","m08_m085_staged_admission_neural_shell.v",
    "m08_m085_kernel_dma_lease_fence.v","m08_m085_trusted_control_abi.v",
    "m08_m085_work_command_sequencer.v","m08_m085_protected_axil_control.v",
    "m08_m085_protected_managed_candidate.v","m08_m085_secure_authority.v",
    "m08_m085_normal_control_bridge.v","m08_m085_hpm_control_candidate.v",
    "m08_m085_direct_pspl_candidate.v","m08_m085_native_pspl_review_top.v",
    "m08_m085_ps_reset_observe.v",
]
INPUTS=["rtl/m08/"+s for s in RTL]+["rtl/m08_d3c_fabric_por.v",
    "scripts/m08_m085_native_pspl_review.tcl","scripts/m08_m085_vitis_boot_review.py",
    "scripts/m08_m085_pmu_patch.py","scripts/m08_m085_native_boot_review.py"]

def run(args,cwd,log,env=None):
    with log.open("xb") as f:
        f.write((json.dumps([str(a) for a in args])+"\n").encode())
        f.flush()
        rc=subprocess.run([str(x) for x in args],cwd=cwd,stdout=f,
                          stderr=subprocess.STDOUT,env=env,check=False).returncode
        f.write(("\nexit="+str(rc)+"\n").encode())
    return rc

def collect(out,receipt,subdir,predicate):
    folder=out/subdir
    copied=[]
    if not folder.is_dir():
        return copied
    for p in sorted(folder.rglob("*")):
        if p.is_symlink() or not p.is_file() or not predicate(p):
            continue
        if not p.resolve().is_relative_to(folder.resolve()):
            raise RuntimeError("artifact outside workspace")
        target=receipt/subdir/p.relative_to(folder)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,target)
        copied.append(p)
    return copied

def compile_pmu_if_exact(out,receipt,workspace,exact,pmu,result):
    """Use only a unique generated CMake build that names the exact source."""
    matches=[]
    for db in workspace.rglob("compile_commands.json"):
        if db.is_symlink() or not (db.parent/"CMakeCache.txt").is_file():
            continue
        try:
            entries=json.loads(db.read_text())
            for entry in entries:
                source=(Path(entry["directory"])/entry["file"]).resolve()
                for p,patch in exact:
                    if source==p.resolve():
                        matches.append((db.parent,p,patch))
        except (ValueError, KeyError, TypeError):
            continue
    unique={(str(q.resolve()),str(p.resolve())):(q,p,patch)
            for q,p,patch in matches}
    if len(unique)!=1:
        result["pmu_rebuild_note"]="No unique exact generated CMake compile mapping; source patch prepared only."
        return
    build,p,patch=next(iter(unique.values()))
    if not build.resolve().is_relative_to(workspace.resolve()):
        raise RuntimeError("PMU build escapes workspace")
    # Use the exact CMake executable that generated this build. Vitis
    # may bundle CMake without exposing it on the invoking shell PATH.
    cache=(build/"CMakeCache.txt").read_text(errors="replace")
    cmake_entries=[l.split("=",1)[1] for l in cache.splitlines()
                   if l.startswith("CMAKE_COMMAND:INTERNAL=")]
    cmake=cmake_entries[0] if len(cmake_entries)==1 else None
    if not cmake or not Path(cmake).is_absolute() or not os.access(cmake,os.X_OK):
        result["pmu_rebuild_note"]="No executable CMAKE_COMMAND in exact generated cache."
        return
    # Only the ELF produced inside this exact build, never an export copy.
    linked=[q for q in pmu if q.resolve().is_relative_to(build.resolve())]
    if len(linked)!=1:
        result["pmu_rebuild_note"]="No unique PMU ELF in the exact build directory."
        return
    elf=linked[0]
    baseline=elf.read_bytes()
    (receipt/"baseline_pmufw.elf").write_bytes(baseline)
    (receipt/"pmu_rebuild_mapping.json").write_text(json.dumps({
        "build":str(build.relative_to(out)), "source":str(p.relative_to(out)),
        "elf":str(elf.relative_to(out)), "cmake":cmake},indent=2)+"\n")
    p.write_bytes(patch)
    rc=run([cmake,"--build",build,"--parallel","2","--verbose"],out,receipt/"pmu_rebuild.txt")
    if rc:
        result["pmu_rebuild_note"]="Native PMU patch compilation failed; see original log."
        return
    if not elf.is_file() or elf.read_bytes()==baseline or "pm_core.c" not in (receipt/"pmu_rebuild.txt").read_text(errors="replace"):
        result["pmu_rebuild_note"]="Rebuild returned but exact changed ELF/compile not established."
        return
    if p.read_bytes()!=patch:
        result["pmu_rebuild_note"]="Generated source was replaced during rebuild."
        return
    (receipt/"patched_pmufw.elf").write_bytes(elf.read_bytes())
    result["pmu_patch_compiled"]=True

def boot_review(out):
    receipt=out/"receipt"
    receipt.mkdir()
    result={"status":"INCOMPLETE","native_bd":False,"vitis_baseline":False,
            "pmu_patch_prepared":False,"pmu_patch_compiled":False,
            "physical_release":False,"arm_enabled":False}
    try:
        tools={n:shutil.which(n) for n in ("vivado","vitis","xsct","bootgen",
                                          "aarch64-linux-gnu-readelf","cmake","git")}
        (receipt/"tool_paths.json").write_text(json.dumps(tools,indent=2)+"\n")
        if not tools["vivado"] or not tools["vitis"]:
            raise RuntimeError("source installed Vivado AND Vitis 2025.2 settings")
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        snap=out/"rtl_snapshot"
        snap.mkdir()
        for p in INPUTS:
            data=(ROOT/p).read_bytes()
            tracked=subprocess.check_output(["git","show",f"{rev}:Neuromorphic_Accelerator/v1/{p}"],cwd=ROOT)
            if data!=tracked:
                raise RuntimeError("uncommitted input: "+p)
            dest=receipt/"inputs"/p
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
            if p.startswith("rtl/"):
                (snap/Path(p).name).write_bytes(data)
        if run([tools["vivado"],"-mode","batch","-source",
                receipt/"inputs/scripts/m08_m085_native_pspl_review.tcl",
                "-log",out/"vivado.log","-journal",out/"vivado.jou",
                "-tclargs",out,snap],out,receipt/"vivado_stdout.txt"):
            raise RuntimeError("native BD/XSA generation failed; review actual reports")
        xsa=out/"native_review.xsa"
        with zipfile.ZipFile(xsa) as z:
            names=z.namelist()
            if any(n.lower().endswith((".bit",".bin",".pdi")) for n in names):
                raise RuntimeError("unexpected programming artifact in review XSA")
            (receipt/"xsa_members.txt").write_text("\n".join(names)+"\n")
        result["native_bd"]=True
        env=dict(os.environ,M085_NATIVE_REVIEW_OUT=str(out))
        if run([tools["vitis"],"-s",receipt/"inputs/scripts/m08_m085_vitis_boot_review.py"],
               out,receipt/"vitis_stdout.txt",env):
            raise RuntimeError("Vitis boot generation failed; inspect partial artifacts")
        workspace=out/"vitis_workspace"
        fsbl=[p for p in workspace.rglob("*.elf") if "fsbl" in p.name.lower()]
        # FSBL compilation succeeded, but A53 platforms can contain only
        # a prepackaged PMU image under qemu/. Never count it as a build.
        fsbl=[p for p in fsbl if "qemu" not in p.relative_to(workspace).parts]
        pmu=[p for p in workspace.rglob("*.elf") if "pmufw" in p.name.lower()
             and "qemu" not in p.relative_to(workspace).parts]
        if not fsbl:
            raise RuntimeError("actual FSBL ELF not found")
        result["fsbl_baseline"]=True
        if not pmu:
            raise RuntimeError("no native PMU application ELF; use explicit PMU review with accepted XSA")
        result["vitis_baseline"]=True
        sources=[p for p in workspace.rglob("pm_core.c") if p.is_file() and not p.is_symlink()]
        originals=receipt/"pmu_originals"
        originals.mkdir()
        exact=[]
        for i,p in enumerate(sorted(sources)):
            data=p.read_bytes()
            (originals/f"{i}_pm_core.c").write_bytes(data)
            try:
                patched=patch_pm_core(data)
            except ValueError:
                continue
            exact.append((p,patched))
        (receipt/"pmu_sources.json").write_text(json.dumps(
            {"expected_blob":PM_CORE_BLOB,"candidates":[str(p.relative_to(out)) for p in sources],
             "exact":[str(p.relative_to(out)) for p,_ in exact]},indent=2)+"\n")
        if not exact:
            raise RuntimeError("no exact pinned PMU source; review vendor copy before patching")
        # Preserve patch; attempt a native rebuild only with an exact,
        # unique generated compilation mapping and linked artifact.
        (receipt/"patched_pm_core.c").write_bytes(exact[0][1])
        result["pmu_patch_prepared"]=True
        compile_pmu_if_exact(out,receipt,workspace,exact,pmu,result)
        result["status"]="NATIVE_TOPOLOGY_AND_BASELINE_BUILD_ONLY"
    except Exception as exc:
        result["error"]=str(exc)
    finally:
        for p in sorted(out.iterdir()):
            if p.is_file() and (p.suffix in (".log",".jou",".txt",".tcl",".v",".xdc",".xsa")):
                shutil.copyfile(p,receipt/p.name)
        collect(out,receipt,"project",lambda p:p.suffix in (".bd",".xci",".hwh") or
                p.name in ("psu_init.c","psu_init.h","psu_init.tcl"))
        collect(out,receipt,"vitis_workspace",lambda p:p.suffix in (".elf",".map",".log",".dts",".dtsi",".yaml",".yml",".cmake") or
                p.name in ("pm_core.c","pm_config.c","pm_binding.c","pm_config.h","pm_defs.h",
                           "xpfw_config.h","xpfw_mod_pm.c","xpfw_mod_em.c","xpfw_mod_wdt.c",
                           "xpfw_main.c","xpfw_core.c","xpfw_config.c","xparameters.h",
                           "pm_cfg_obj.c","pm_cfg_obj.h","psu_init.c","psu_init.h","psu_init.tcl",
                           "CMakeCache.txt","CMakeLists.txt","compile_commands.json","build.ninja",
                           "vitis-comp.json","Makefile","xfsbl_config.h","xfsbl_config.c","xfsbl_main.c",
                           "xfsbl_initialization.c","xfsbl_hooks.c","xfsbl_handoff.c"))
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        lines=[]
        for p in sorted(receipt.rglob("*")):
            if p.is_file():
                lines.append(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.relative_to(receipt).as_posix())
        (receipt/"SHA256SUMS").write_text("\n".join(lines)+"\n")
        with tarfile.open(out/"original_native_boot_review.tar.gz","x:gz") as a:
            a.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/"original_native_boot_review.tar.gz")
    return 0 if result["status"]=="NATIVE_TOPOLOGY_AND_BASELINE_BUILD_ONLY" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",required=True,type=Path)
    args=ap.parse_args()
    out=args.out.resolve(strict=True)
    base=(Path.home()/"Thesis_Evidence/M08").resolve()
    if out.parent!=base or not out.name.startswith("m08_m085_native_boot_review_") or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh mktemp directory under ~/Thesis_Evidence/M08 required")
    return boot_review(out)

if __name__=="__main__":
    sys.exit(main())
