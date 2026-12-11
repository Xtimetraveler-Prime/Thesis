#!/usr/bin/env python3
"""Phase 2B exact-read PMU specialization: native Vitis build only.

Uses the existing exact reviewed native workspace (absolute paths in CMake
database). Only xpfw_mod_pm.c is changed, after preserving baseline bytes.
No coalescing provider, changed checks, platform regeneration, boot image,
loader, physical access or guard consumption.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import struct

import m08_application_control_phase2 as phase2
import m08_m085_test3_tfa_native as prior
import m08_m085_qualified_physical_session as q
from m08_m085_boot_integration_review import ARCHIVES, find_archive
from m08_m085_pmu_review import identify_app, is_microblaze_elf
from m08_m085_pmu_resume import app_sources, check_sources
from m08_m085_native_boot_review import run
from m08_m085_boot_firmware_resume import loaded_config

ROOT=q.ROOT
ORIGINAL="original_test3_pmu_repair.tar.gz"
OLD_SHA="c8571a0a11c0d07c211e37bb9d35cde2dbc76521ffaa13e7cb3124500f49473a"
NEW_SHA="a2ff9c7e75c0b776f6e740b4602d19f5c799f80899da87b4fed21eed2d1a4331"
FAILED_SHA="41d7018cdc7a87400311efe227a3523f9670033d87653ea947409989e738a06c"
PHASE2_REV="a34b49e03e9a939c28e1757aaf7240b56ec6bdab"
PM="src/xpfw_mod_pm.c"
RUNNER="scripts/m08_m085_vitis_pmu_resume.py"
INPUTS=("scripts/m08_application_control_phase2.py",
        "tests/m08_application_control_phase2_test.c",
        "tests/m08_application_control_phase2_pmu_test.c",
        "tests/test_m08_application_control_phase2.py",
        "scripts/m08_application_control_phase2_pmu_native.py",
        "tests/test_m08_application_control_phase2_pmu_native.py")
ARCHIVE="original_control_phase2_pmu_native.tar.gz"
PASS="M08_PHASE2_PMU_NATIVE_REVIEW_ONLY"


def specialize(raw):
    """Apply the exact Phase 2A predicate to the repaired full translation unit."""
    s=q.exact(raw,OLD_SHA,"accepted repaired PMU source").decode("ascii")
    s=phase2.once(s,"static uint32_t M085Test3ReadWord(uint32_t address)\n{\n    return XPfw_Read32(address);\n}\n",
                  phase2.pmu_record().decode("ascii"))
    s=phase2.once(s,"m085_t3_final_record(M085Test3ReadWord)","M085Test3FinalRecordFast()")
    return q.exact(s.encode("ascii"),NEW_SHA,"exact-read PMU candidate")


def build_log_ok(log):
    # Existing successful_build requires all three old repair objects.
    # This increment changes only the PM adapter; Vitis may rebuild other
    # unchanged objects, but it must actually compile this unit and link.
    return ("Vitis v2025.2" in log and
        "M085_EXISTING_PATCHED_PMU_BUILD_RETURNED" in log and
        "Build Finished successfully" in log and log.splitlines()[-1:]==["exit=0"] and
        bool(re.search(r"Building C object[^\n]*xpfw_mod_pm\.c\.(?:obj|o)",log)) and
        bool(re.search(r"Linking C executable[^\n]*m085_pmu_app\.elf",log)) and
        not re.search(r"(?im)^\s*(?:FAILED:|ninja: build stopped|\[ERROR\]:|m085_pmu_app build failed)|\berror:",log))


def loads(elf):
    """Review actual file-backed local RAM and zero-fill, not debug sections."""
    if not is_microblaze_elf(elf) or elf[5]!=1:raise ValueError("MicroBlaze ELF identity")
    entry=struct.unpack_from("<I",elf,24)[0]
    off=struct.unpack_from("<I",elf,28)[0]
    stride,count=struct.unpack_from("<HH",elf,42)
    if stride!=32 or not count or off+stride*count>len(elf):
        raise ValueError("PMU LOAD headers")
    out=[]
    for i in range(count):
        typ,pos,va,pa,fs,ms,flags,align=struct.unpack_from("<8I",elf,off+i*stride)
        if typ!=1:continue
        if (not ms or fs>ms or pos+fs>len(elf) or va!=pa or
            not 0xffdc0000<=pa<pa+ms<=0xffde0000 or not flags&4 or flags&~7 or
            (align and (align&(align-1) or (pa-pos)%align))):
            raise ValueError("PMU LOAD geometry")
        out.append((pa,elf[pos:pos+fs]+bytes(ms-fs),flags,fs))
    out.sort(key=lambda x:x[0])
    if not out or any(a+len(v)>b for (a,v,_,_),(b,*_) in zip(out,out[1:])) or sum(a<=entry<a+len(v) and bool(f&1) for a,v,f,_ in out)!=1:
        raise ValueError("PMU LOAD overlap or entry")
    return entry,out


def inventory(elf):
    entry,segments=loads(elf)
    return {"entry":entry,"segments":[{"address":a,"bytes":len(v),"file_bytes":fs,
        "flags":f,"sha256":q.sha(v)} for a,v,f,fs in segments]}


def admission(old,failed):
    """Cross-check audited source bytes against the accepted full app manifest."""
    expected=json.loads(old["receipt/expected_app_hashes.json"])
    if len(expected)!=155 or expected.get(PM)!=OLD_SHA:
        raise ValueError("accepted application source set")
    audit={n.removeprefix("receipt/audit/"):v for n,v in failed.items() if n.startswith("receipt/audit/")}
    if len(audit)!=19:raise ValueError("PMU audit source count")
    for n,v in audit.items():
        if expected.get("src/"+n)!=q.sha(v):raise ValueError("accepted audit source "+n)
    for n,v in {"xpfw_mod_pm.c":old["receipt/repaired_source/xpfw_mod_pm.c"],
                "xpfw_mod_common.c":old["receipt/repaired_source/xpfw_mod_common.c"],
                "xpfw_core.c":old["receipt/failed_source/xpfw_core.c"],
                "m085_test3_lifetime.h":old["receipt/failed_source/m085_test3_lifetime.h"]}.items():
        if expected.get("src/"+n)!=q.sha(v):raise ValueError("accepted effective source "+n)
    return expected,audit


def build(base,out):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","pmu_built":False,"workspace_modified":False,
            "physical_release":False,"arm_enabled":False,"boot_authorized":False,
            "bitstream_created":False,"loader_created":False,
            "authorization_changed":False,"coalescing_used":False}
    elf=None
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        # Exact old admission also captures its actual disassembly. No build.
        old=prior.accepted_pmu(base,receipt)
        failed_raw=q.exact(old["receipt/original_failed_test3_pmu_native.tar.gz"],FAILED_SHA,"failed provenance",1639989)
        failed={"receipt/"+n:v for n,v in q.records(failed_raw).items()}
        expected,audit=admission(old,failed)
        # Reuse the previously accepted physical timing record; only verify identity.
        phys=find_archive(base,"original_control_snapshot_physical.tar.gz",phase2.PHYSICAL_SHA)
        data=q.records(q.exact(phys.read_bytes(),phase2.PHYSICAL_SHA,"accepted physical diagnostic",18054267))
        if len(data)!=186:raise ValueError("physical diagnostic evidence extent")
        nested=q.records(q.exact(data["accepted_original_control_snapshot_bl31.tar.gz"],phase2.NATIVE_SHA,"diagnostic native original",12760600))
        retained=q.records(nested["accepted_original_track_a_profile_pack.tar.gz"])
        if retained["payloads/pmufw.elf"]!=old["receipt/test3_pmufw.elf"]:
            raise ValueError("physical diagnostic PMU identity")
        q.put_json(receipt,"accepted_inputs.json",{"physical_sha256":phase2.PHYSICAL_SHA,
            "pmu_archive_sha256":prior.PMU_ARCHIVE,"pmu_sha256":prior.PMU_SHA})
        # Pin existing build and source identity before touching the workspace.
        baseline=find_archive(base,*ARCHIVES["pmu_base"])
        workspace=baseline.parent/"vitis_workspace"
        core,elf,db=identify_app(workspace);app=core.parent.parent;src=core.parent
        check_sources(app_sources(app),expected)
        if elf.read_bytes()!=old["receipt/test3_pmufw.elf"]:
            raise ValueError("workspace not at accepted PMU executable")
        for n in ("compile_commands.json","CMakeCache.txt"):
            v=(db.parent/n).read_bytes()
            if v!=old["receipt/build_inputs/"+n]:raise ValueError("native build configuration drift "+n)
            q.write(receipt,"build_inputs/"+n,v)
        for n,v in audit.items():
            if (src/n).read_bytes()!=v:raise ValueError("workspace audit source drift "+n)
            q.write(receipt,"audit/"+n,v)
        for n in (*INPUTS,RUNNER):
            v=(ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n) or (n in INPUTS[:4] and v!=q.git_bytes(PHASE2_REV,n)):
                raise ValueError("uncommitted or changed source "+n)
            q.write(receipt,"inputs/"+n,v)
        for n,v in old.items():
            if n.startswith("receipt/inputs/") and n!="receipt/inputs/"+RUNNER:
                q.write(receipt,n.removeprefix("receipt/"),v)
        before=(app/PM).read_bytes()
        after=specialize(before)
        q.write(receipt,"original_source/xpfw_mod_pm.c",before)
        q.write(receipt,"candidate_source/xpfw_mod_pm.c",after)
        q.write(receipt,"reviewed_config.words",old["receipt/reviewed_config.words"])
        q.put_json(receipt,"original_app_hashes.json",expected)
        revised=dict(expected,**{PM:q.sha(after)})
        q.put_json(receipt,"candidate_app_hashes.json",revised)
        q.write(receipt,"workspace.txt",(str(workspace)+"\n").encode())
        compilers={shlex.split(row["command"])[0] for row in json.loads(db.read_text())}
        if len(compilers)!=1:raise ValueError("native compiler mapping")
        compiler=Path(compilers.pop())
        objdump=compiler.with_name("mb-objdump")
        readelf=compiler.with_name("mb-readelf")
        vitis=shutil.which("vitis")
        if compiler.name!="mb-gcc" or not all(p.is_file() for p in (compiler,objdump,readelf)) or not vitis:
            raise ValueError("source Vitis 2025.2 settings; exact MicroBlaze tools required")
        if run([compiler,"--version"],out,receipt/"compiler.txt"):
            raise ValueError("native compiler version")
        q.put_json(receipt,"original_inventory.json",inventory(old["receipt/test3_pmufw.elf"]))
        # No accepted evidence overwritten. This retained Vitis workspace is
        # intentionally advanced, matching the original native repair workflow.
        result["workspace_modified"]=True
        (app/PM).write_bytes(after)
        check_sources(app_sources(app),revised)
        env=dict(os.environ,M085_PMU_EXISTING_WORKSPACE=str(workspace))
        rc=run([vitis,"-s",receipt/"inputs"/RUNNER],out,receipt/"vitis_stdout.txt",env)
        if rc or not build_log_ok((receipt/"vitis_stdout.txt").read_text(errors="replace")):
            raise ValueError("actual native PMU specialization compile/link not established")
        check_sources(app_sources(app),revised)
        if identify_app(workspace)!=(core,elf,db):
            raise ValueError("native mapping changed")
        for n in ("compile_commands.json","CMakeCache.txt"):
            if (db.parent/n).read_bytes()!=(receipt/"build_inputs"/n).read_bytes():
                raise ValueError("native build configuration changed after compile "+n)
        binary=elf.read_bytes()
        q.write(receipt,"candidate_pmufw.elf",binary)
        result.update(pmu_built=True,pmu_sha256=q.sha(binary),pmu_bytes=len(binary))
        config=loaded_config(binary,old["receipt/reviewed_config.words"])
        inv=inventory(binary)
        old_inv=inventory(old["receipt/test3_pmufw.elf"])
        if inv["entry"]!=old_inv["entry"]:
            raise ValueError("native PMU entry drift")
        q.put_json(receipt,"candidate_inventory.json",inv)
        if run([readelf,"-h","-lW","-sW","-SW",receipt/"candidate_pmufw.elf"],out,receipt/"pmufw.readelf"):
            raise ValueError("native ELF review")
        if run([objdump,"-d",receipt/"candidate_pmufw.elf"],out,receipt/"candidate_disassembly.txt"):
            raise ValueError("native disassembly review")
        symbols=(receipt/"pmufw.readelf").read_text()
        for name in ("M085Test3Lifetime","M085Test3CommonReady","M085EmReady","M085OvertempReady","OverTempHandler","EmEventHandler"):
            if not re.search(r"\b"+name+r"(?:\.[\w.]+)?\s*$",symbols,re.M):
                raise ValueError("retained safety symbol absent "+name)
        result.update(status=PASS,config_load_address=config,
            same_load_bytes=inv==old_inv,identical_elf=binary==old["receipt/test3_pmufw.elf"],
            independent_native_review_required=True)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        if result["workspace_modified"] and elf is not None and elf.is_file():
            q.write(receipt,"observed_pmufw.elf",elf.read_bytes())
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2));print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--use-accepted-workspace",action="store_true")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if not a.use_accepted_workspace or out.parent!=base or not out.name.startswith("m08_control_phase2_pmu_native_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh output and explicit existing-workspace selection required")
    return build(base,out)

if __name__=="__main__":raise SystemExit(main())
