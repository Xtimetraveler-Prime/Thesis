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
import m08_m085_test3_first_fault_native as ff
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
FF_ARCHIVE="original_test3_first_fault_pmu_native.tar.gz"
FF_SHA="f8446829550b2941efa90d79d25166ba2d1a828ea39624cd27a7ce9d1207243b"
FF_BYTES=17631553
FF_OWNER="9b4c238e5a65ced711e3bd586f51b60c1e405c76"
FF_ELF="a375af1a00b7df200492ff831d7c54db05d347eac39885c6512da1923ef2534e"
FF_HEADER="src/m085_test3_first_fault.h"
FF_CHANGED={"src/xpfw_error_manager.c":"76cf9a0d7e7c7850e17a80e3290c2dd0cc0445fdace63ba28012e44788899cbf",
    PM:"d23e0072844173ce4f9bd59b30a5d92bb5952f55c7b772d61d1e4b54e28dc3d9",
    "src/xpfw_xpu.c":"3223756b383fa20b467ce4e2ffaad976415b33c68a226316b581bbf5482d0b25",
    FF_HEADER:"84ef1263a3378ded46375bab45572b00199888ce7d229a5e9f9fbd5023ec09a4"}
FAILED_BUILD_SHA="66675d470d35dddf902b623a7b85f3cf93a026530a50ea0d1075b40e0fe8216f"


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


def first_fault_sources(raw,old,expected):
    """Recover only the accepted baseline bytes from exact historical evidence."""
    data=q.records(q.exact(raw,FF_SHA,"accepted first-fault original",FF_BYTES))
    r=json.loads(data["result.json"])
    if (len(data)!=85 or data["owner_revision.txt"].decode().strip()!=FF_OWNER or
        r["status"]!="TEST3_FIRST_FAULT_PMU_NATIVE_BUILD_ONLY_PASS" or
        r["pmu_built"] is not True or r["pmu_sha256"]!=FF_ELF or
        any(r.get(k) is not False for k in ("arm_enabled","physical_release","boot_authorized","board_access"))):
        raise ValueError("first-fault native identity")
    elf=q.exact(data["first_fault_pmufw.elf"],FF_ELF,"first-fault ELF",882368)
    if elf!=data["observed_pmufw.elf"] or data["accepted_test3_pmufw.elf"]!=old["receipt/test3_pmufw.elf"]:
        raise ValueError("first-fault executable provenance")
    if not ff.build_log_ok(data["vitis_stdout.txt"].decode(errors="replace")):
        raise ValueError("first-fault build log")
    for n in ("build_inputs/compile_commands.json","build_inputs/CMakeCache.txt","reviewed_config.words"):
        if data[n]!=old["receipt/"+n]:raise ValueError("first-fault configuration "+n)
    if loaded_config(elf,data["reviewed_config.words"])!=0xffdd2154:
        raise ValueError("first-fault linked config")
    restored={}
    for name,transform in ff.PATCHES.items():
        key="src/"+name
        before=data["original/"+name]
        after=data["patched/"+name]
        if q.sha(before)!=expected[key] or transform(before)!=after or q.sha(after)!=FF_CHANGED[key]:
            raise ValueError("first-fault source replay "+name)
        restored[key]=before
    if restored[PM]!=old["receipt/repaired_source/xpfw_mod_pm.c"]:
        raise ValueError("PM baseline mismatch")
    header=data["patched/"+Path(FF_HEADER).name]
    if q.sha(header)!=FF_CHANGED[FF_HEADER] or header!=data["inputs/"+ff.HEADER] or FF_HEADER in expected:
        raise ValueError("first-fault header identity")
    manifest=dict(expected,**FF_CHANGED)
    if len(manifest)!=156 or json.loads(data["expected_app_hashes.json"])!=manifest:
        raise ValueError("first-fault whole application manifest")
    return manifest,restored,elf


def workspace_admission(base,old,expected,app,elf,allow_first_fault):
    actual=app_sources(app)
    binary=elf.read_bytes()
    if actual==expected and binary==old["receipt/test3_pmufw.elf"]:
        return "accepted_test3",{},None,actual
    if not allow_first_fault:
        check_sources(actual,expected)
        raise ValueError("workspace not at accepted PMU executable")
    # Only the exact independently accepted first-fault variant is allowed.
    raw=find_archive(base,FF_ARCHIVE,FF_SHA).read_bytes()
    manifest,restored,expected_elf=first_fault_sources(raw,old,expected)
    check_sources(actual,manifest)
    if binary!=expected_elf:raise ValueError("workspace first-fault executable drift")
    for key in FF_CHANGED:
        path=app/key
        if path.is_symlink() or not path.is_file() or q.sha(path.read_bytes())!=FF_CHANGED[key]:
            raise ValueError("workspace first-fault source drift "+key)
    return "accepted_first_fault",restored,raw,manifest


def verify_only(base,allow_first_fault):
    """No Vitis invocation or workspace/evidence mutation."""
    archive=find_archive(base,ORIGINAL,prior.PMU_ARCHIVE)
    old=prior.read_archive(archive,prior.PMU_ARCHIVE)
    failed_raw=q.exact(old["receipt/original_failed_test3_pmu_native.tar.gz"],FAILED_SHA,"failed provenance",1639989)
    expected,audit=admission(old,{"receipt/"+n:v for n,v in q.records(failed_raw).items()})
    workspace=find_archive(base,*ARCHIVES["pmu_base"]).parent/"vitis_workspace"
    core,elf,db=identify_app(workspace)
    app=core.parent.parent
    kind,restored,raw,manifest=workspace_admission(base,old,expected,app,elf,allow_first_fault)
    for n in ("compile_commands.json","CMakeCache.txt"):
        if (db.parent/n).read_bytes()!=old["receipt/build_inputs/"+n]:
            raise ValueError("native build configuration drift "+n)
    for n,v in audit.items():
        if (core.parent/n).read_bytes()!=v:raise ValueError("workspace audit source drift "+n)
    print(json.dumps({"status":"M08_PHASE2_PMU_WORKSPACE_OFFLINE_PASS",
        "workspace":str(workspace),"variant":kind,"source_files":len(manifest),
        "restore_files":sorted(restored),"workspace_modified":False},indent=2))
    return 0


def build(base,out,allow_first_fault=False):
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
        kind,restored,ff_raw,workspace_manifest=workspace_admission(base,old,expected,app,elf,allow_first_fault)
        result["workspace_variant"]=kind
        for n in ("compile_commands.json","CMakeCache.txt"):
            v=(db.parent/n).read_bytes()
            if v!=old["receipt/build_inputs/"+n]:raise ValueError("native build configuration drift "+n)
            q.write(receipt,"build_inputs/"+n,v)
        for n,v in audit.items():
            if (src/n).read_bytes()!=v:raise ValueError("workspace audit source drift "+n)
            q.write(receipt,"audit/"+n,v)
        for n in (*INPUTS,RUNNER,ff.SELF,ff.HEADER):
            v=(ROOT/n).read_bytes()
            if (v!=q.git_bytes(rev,n) or (n in INPUTS[:4] and v!=q.git_bytes(PHASE2_REV,n)) or
                (n in (ff.SELF,ff.HEADER) and v!=q.git_bytes(FF_OWNER,n))):
                raise ValueError("uncommitted or changed source "+n)
            q.write(receipt,"inputs/"+n,v)
        for n,v in old.items():
            if n.startswith("receipt/inputs/") and n!="receipt/inputs/"+RUNNER:
                q.write(receipt,n.removeprefix("receipt/"),v)
        before=restored.get(PM,(app/PM).read_bytes())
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
        # Preserve the exact accepted first-fault variant, including its ELF
        # and every changed input, before modifying the retained workspace.
        # Do not restore by guessing or by using an arbitrary vendor tree.
        if ff_raw is not None:
            failed_attempt=find_archive(base,ARCHIVE,FAILED_BUILD_SHA).read_bytes()
            q.write(receipt,"original_failed_phase2_pmu_native.tar.gz",failed_attempt)
            q.write(receipt,"accepted_first_fault_original.tar.gz",ff_raw)
            q.put_json(receipt,"prebuild_workspace_hashes.json",workspace_manifest)
            q.write(receipt,"prebuild_workspace/pmufw.elf",elf.read_bytes())
            for key in FF_CHANGED:q.write(receipt,"prebuild_workspace/"+key,(app/key).read_bytes())
        # Recheck immediately before writing. This is a deliberate workspace
        # advance, not an in-place repair of accepted archived originals.
        check_sources(app_sources(app),workspace_manifest)
        result["workspace_modified"]=True
        if ff_raw is not None:
            for key,v in restored.items():
                if key!=PM:(app/key).write_bytes(v)
            (app/FF_HEADER).unlink()
        (app/PM).write_bytes(after)
        check_sources(app_sources(app),revised)
        env=dict(os.environ,M085_PMU_EXISTING_WORKSPACE=str(workspace))
        rc=run([vitis,"-s",receipt/"inputs"/RUNNER],out,receipt/"vitis_stdout.txt",env)
        if rc or not build_log_ok((receipt/"vitis_stdout.txt").read_text(errors="replace")):
            raise ValueError("actual native PMU specialization compile/link not established")
        if ff_raw is not None and not all(re.search(r"Building C object[^\n]*"+re.escape(Path(key).name)+r"\.(?:obj|o)",(receipt/"vitis_stdout.txt").read_text(errors="replace")) for key in restored):
            raise ValueError("restored first-fault translation units not all rebuilt")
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
    p.add_argument("--out",type=Path)
    p.add_argument("--use-accepted-workspace",action="store_true")
    p.add_argument("--allow-accepted-first-fault-workspace",action="store_true")
    p.add_argument("--verify-only",action="store_true")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    if a.verify_only:
        if a.out is not None or a.use_accepted_workspace:p.error("verify-only cannot build")
        try:return verify_only(base,a.allow_accepted_first_fault_workspace)
        except (Exception,KeyboardInterrupt) as exc:
            print("Workspace verification refused:",exc)
            return 1
    if a.out is None:p.error("fresh output required")
    out=a.out.resolve(strict=True)
    if not a.use_accepted_workspace or out.parent!=base or not out.name.startswith("m08_control_phase2_pmu_native_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh output and explicit existing-workspace selection required")
    return build(base,out,a.allow_accepted_first_fault_workspace)

if __name__=="__main__":raise SystemExit(main())
