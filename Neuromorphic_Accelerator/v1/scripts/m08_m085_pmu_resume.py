#!/usr/bin/env python3
"""Resume accepted PMU workspace via Vitis, not a bare CMake subprocess.
Original receipt is immutable. Only the existing native build workspace changes.
No platform generation, board access, boot image, or physical release.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile

from m08_m085_native_boot_review import collect, run
from m08_m085_pmu_patch import patch_pm_core
from m08_m085_pmu_em_patch import patch_em
from m08_m085_pmu_review import identify_app, is_microblaze_elf, ACCEPTED_XSA, sha

ROOT=Path(__file__).resolve().parents[1]
PRIOR_REV="e54c68a1d310805eb469a14f688b2a4ff087e57d"
PRIOR_SHA="412f3888219ba8dddd76227536f82abd34365fc54fa5b5a05872e04306e5b9b1"
BASELINE_SHA="24e86c7ad06bc737714206f265b0e172bafbee2f90670e8632ee3d89bda020d0"
PATCH_SHA="937fe62d632d6f006c42712d41806fa697bc5d7ddaef93a48e8692f618440d7d"
APP="vitis_workspace/m085_pmu_app"
INPUTS=("scripts/m08_m085_pmu_resume.py","scripts/m08_m085_vitis_pmu_resume.py",
        "scripts/m08_m085_pmu_patch.py","scripts/m08_m085_pmu_em_patch.py",
        "scripts/m08_m085_pmu_review.py",
        "scripts/m08_m085_native_boot_review.py")

def verify_build_log(log):
    return ("Vitis v2025.2" in log and
            "M085_EXISTING_PATCHED_PMU_BUILD_RETURNED" in log and
            "Build Finished successfully" in log and
            bool(re.search(r"Building C object[^\n]*pm_core\.c\.(?:obj|o)",log)) and
            bool(re.search(r"Building C object[^\n]*xpfw_mod_em\.c\.(?:obj|o)",log)) and
            bool(re.search(r"Linking C executable[^\n]*m085_pmu_app\.elf",log)))

def app_sources(app):
    return {p.relative_to(app).as_posix():sha(p.read_bytes())
            for p in sorted((app/"src").rglob("*"))
            if p.is_file() and not p.is_symlink() and
            (p.suffix in (".c",".h",".S",".ld",".cmake") or
             p.name in ("CMakeLists.txt","Makefile"))}

def check_sources(actual,expected):
    if actual!=expected:
        changed=sorted(k for k in actual.keys()|expected.keys() if actual.get(k)!=expected.get(k))
        raise RuntimeError("PMU application sources differ: "+", ".join(changed))

def verify_prior(prior,receipt):
    archive=prior/"original_pmu_review.tar.gz"
    if sha(archive.read_bytes())!=PRIOR_SHA:
        raise RuntimeError("prior PMU archive is not the accepted original")
    with tarfile.open(archive,"r:gz") as a:
        def read(name):
            member=a.getmember("receipt/"+name)
            if not member.isfile():
                raise RuntimeError("nonregular prior evidence member "+name)
            return a.extractfile(member).read()
        if read("owner_revision.txt").decode().strip()!=PRIOR_REV:
            raise RuntimeError("prior revision mismatch")
        original=read("original_pm_core.c")
        patch=patch_pm_core(original)
        if patch!=read("patched_pm_core.c") or sha(patch)!=PATCH_SHA:
            raise RuntimeError("prior patch mismatch")
        baseline=read("native_baseline_pmufw.elf")
        if sha(baseline)!=BASELINE_SHA or not is_microblaze_elf(baseline):
            raise RuntimeError("prior ELF mismatch")
        xsa=prior/"accepted_native_review.xsa"
        if sha(xsa.read_bytes())!=ACCEPTED_XSA or xsa.read_bytes()!=read("accepted_native_review.xsa"):
            raise RuntimeError("prior XSA mismatch")
        p,elf,db=identify_app(prior/"vitis_workspace")
        if (p.relative_to(prior).as_posix(),elf.relative_to(prior).as_posix(),
            db.relative_to(prior).as_posix())!=(APP+"/src/pm_core.c",APP+"/build/m085_pmu_app.elf",
                                                APP+"/build/compile_commands.json"):
            raise RuntimeError("native app mapping changed")
        if p.read_bytes()!=patch or elf.read_bytes()!=baseline:
            raise RuntimeError("existing workspace not at accepted patched-source/baseline-ELF state")
        for q in (db,db.parent/"CMakeCache.txt"):
            if q.read_bytes()!=read(q.relative_to(prior).as_posix()):
                raise RuntimeError("existing native build configuration changed: "+q.name)
        prefix="receipt/baseline_app_sources/"
        expected={}
        for member in a.getmembers():
            if not member.isfile() or not member.name.startswith(prefix+"src/"):
                continue
            rel=member.name[len(prefix):]
            f=Path(rel)
            if f.suffix in (".c",".h",".S",".ld",".cmake") or f.name in ("CMakeLists.txt","Makefile"):
                expected[rel]=sha(a.extractfile(member).read())
        expected["src/pm_core.c"]=PATCH_SHA
        check_sources(app_sources(prior/APP),expected)
        # Capture exactly the pre-build input and baseline executable.
        for name,data in (("original_pm_core.c",original),("patched_pm_core.c",patch),
                          ("baseline_pmufw.elf",baseline),
                          ("prior_native_compile_mapping.json",read("native_compile_mapping.json")),
                          ("prior_cmake_failure.txt",read("pmu_rebuild.txt")),
                          ("prebuild_compile_commands.json",db.read_bytes()),
                          ("prebuild_CMakeCache.txt",(db.parent/"CMakeCache.txt").read_bytes())):
            (receipt/name).write_bytes(data)
        (receipt/"prebuild_app_hashes.json").write_text(json.dumps(expected,indent=2)+"\n")
    return p,elf,db,expected

def resume(out,prior):
    receipt=out/"receipt"
    receipt.mkdir()
    result={"status":"INCOMPLETE","prior_archive_sha256":PRIOR_SHA,
            "prior_verified":False,"pmu_patch_compiled":False,
            "physical_release":False,"arm_enabled":False}
    try:
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        for path in INPUTS:
            content=(ROOT/path).read_bytes()
            tracked=subprocess.check_output(["git","show",f"{rev}:Neuromorphic_Accelerator/v1/{path}"],cwd=ROOT)
            if content!=tracked:
                raise RuntimeError("uncommitted input: "+path)
            target=receipt/"inputs"/path
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(content)
        p,elf,db,expected=verify_prior(prior,receipt)
        result["prior_verified"]=True
        (receipt/"prior_workspace.txt").write_text(str(prior)+"\n")
        vitis=shutil.which("vitis")
        if not vitis:
            raise RuntimeError("source Vitis 2025.2 settings")
        (receipt/"tool_path.txt").write_text(vitis+"\n")
        # Prior failed before executing CMake: the patched source is already
        # present. Refresh mtime only after verifying exact bytes to force
        # compilation rather than accepting an unchanged object.
        p.touch()
        # Freeze externally requested changes to error actions too. This
        # leaves all internal safety/error callbacks and hardware events
        # untouched, including watchdog and temperature responses.
        em=prior/APP/"src/xpfw_mod_em.c"
        original_em=em.read_bytes()
        modified_em=patch_em(original_em)
        (receipt/"original_xpfw_mod_em.c").write_bytes(original_em)
        (receipt/"patched_xpfw_mod_em.c").write_bytes(modified_em)
        em.write_bytes(modified_em)
        expected["src/xpfw_mod_em.c"]=sha(modified_em)
        check_sources(app_sources(prior/APP),expected)
        (receipt/"expected_patched_app_hashes.json").write_text(json.dumps(expected,indent=2)+"\n")
        env=dict(os.environ,M085_PMU_EXISTING_WORKSPACE=str(prior/"vitis_workspace"))
        rc=run([vitis,"-s",receipt/"inputs/scripts/m08_m085_vitis_pmu_resume.py"],
               out,receipt/"vitis_resume_stdout.txt",env)
        if rc:
            raise RuntimeError("Vitis native PMU rebuild failed")
        log=(receipt/"vitis_resume_stdout.txt").read_text(errors="replace")
        if not verify_build_log(log):
            raise RuntimeError("native compile/link success not established in Vitis log")
        check_sources(app_sources(prior/APP),expected)
        if identify_app(prior/"vitis_workspace")!=(p,elf,db):
            raise RuntimeError("native build mapping changed")
        data=elf.read_bytes()
        if not is_microblaze_elf(data) or sha(data)==BASELINE_SHA:
            raise RuntimeError("modified MicroBlaze ELF not established")
        (receipt/"patched_pmufw.elf").write_bytes(data)
        result["patched_elf_sha256"]=sha(data)
        result["pmu_patch_compiled"]=True
        result["status"]="PMU_NATIVE_PATCH_BUILD_ONLY_PASS"
    except Exception as exc:
        result["error"]=str(exc)
    finally:
        # Copy generated artifacts even if compilation fails. Never rewrite
        # the original archived receipt or baseline evidence files.
        if result["prior_verified"]:
            collect(prior,receipt,APP,lambda q:q.suffix in (".c",".h",".S",".ld",".cmake",".elf",".map",".log",".obj") or
                    q.name in ("CMakeLists.txt","Makefile","CMakeCache.txt","compile_commands.json","build.ninja","vitis-comp.json"))
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        ledger=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix()
                for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(ledger)+"\n")
        with tarfile.open(out/"original_pmu_resume.tar.gz","x:gz") as a:
            a.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/"original_pmu_resume.tar.gz")
    return 0 if result["pmu_patch_compiled"] else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",required=True,type=Path)
    ap.add_argument("--prior",required=True,type=Path)
    a=ap.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve()
    out=a.out.resolve(strict=True)
    prior=a.prior.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_m085_pmu_resume_") or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh mktemp directory under ~/Thesis_Evidence/M08 required")
    if prior.parent!=base or not prior.name.startswith("m08_m085_pmu_review_") or prior==out:
        ap.error("existing accepted PMU review directory required")
    return resume(out,prior)

if __name__=="__main__":
    sys.exit(main())
