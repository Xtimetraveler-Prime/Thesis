"""Native-only singleton IPI0 specialization of the accepted Phase 2B PMU.

One deliberate advance of the exact idle retained workspace; preserve original
source, executable, configuration and actual logs. No physical release.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil

import m08_application_control_phase2c_irq as irq

ARCHIVE = "original_control_phase2c_irq_native.tar.gz"
PASS = "M08_PHASE2C_IRQ_NATIVE_REVIEW_ONLY"
RUNNER = "scripts/m08_m085_vitis_pmu_resume.py"
SELF = "scripts/m08_application_control_phase2c_irq_native.py"
SOURCE_TOOL = "scripts/m08_application_control_phase2c_irq.py"
TEST = "tests/test_m08_application_control_phase2c_irq.py"


def build_log_ok(log):
    return ("Vitis v2025.2" in log and
            "M085_EXISTING_PATCHED_PMU_BUILD_RETURNED" in log and
            "Build Finished successfully" in log and
            log.splitlines()[-1:] == ["exit=0"] and
            bool(re.search(r"Building C object[^\n]*xpfw_interrupts\.c\.(?:obj|o)", log)) and
            bool(re.search(r"Linking C executable[^\n]*m085_pmu_app\.elf", log)) and
            not re.search(r"(?im)^\s*(?:FAILED:|ninja: build stopped|\[ERROR\]:|m085_pmu_app build failed)|\berror:",log))


def source_admission(capture, native_receipt):
    """Exact byte identities, not mere agreement on recorded status."""
    for name in ("candidate_app_hashes.json","build_inputs/compile_commands.json",
                 "build_inputs/CMakeCache.txt"):
        if capture[name] != native_receipt[name]:
            raise ValueError("capture differs from accepted native " + name)
    expected = json.loads(capture["candidate_app_hashes.json"])
    if len(expected) != 155 or expected.get(irq.SOURCE) != irq.OLD_SHA:
        raise ValueError("original optimized source extent")
    return expected


def build(base, out, capture_path):
    from m08_application_control_phase2_pmu_pack import pmu_original
    from m08_application_control_phase2_pmu_native import inventory
    from m08_m085_boot_integration_review import ARCHIVES, find_archive
    from m08_m085_pmu_review import identify_app
    from m08_m085_pmu_resume import app_sources, check_sources
    from m08_m085_boot_firmware_resume import loaded_config
    from m08_m085_native_boot_review import run
    import m08_m085_qualified_physical_session as q

    receipt = out/"receipt"
    receipt.mkdir()
    result = dict(status="INCOMPLETE", workspace_modified=False, pmu_built=False,
                  physical_release=False, arm_enabled=False, boot_authorized=False,
                  bitstream_created=False, loader_created=False, board_access=False,
                  authorization_changed=False, coalescing_used=False,
                  exchanges_per_live=96)
    elf = None
    try:
        rev = q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        raw = capture_path.read_bytes()
        files, candidate, marker = irq.review(raw)
        q.write(receipt,"accepted_source_capture.tar.gz",raw)
        q.write(receipt,"source_differential.txt",(marker+"\n").encode())
        original = find_archive(base,"original_control_phase2_pmu_native.tar.gz",irq.NATIVE_SHA)
        original_raw = original.read_bytes()
        accepted, old_elf = pmu_original(original_raw)
        expected = source_admission(files,accepted)
        q.write(receipt,"accepted_optimized_pmu_original.tar.gz",original_raw)
        workspace = find_archive(base,*ARCHIVES["pmu_base"]).parent/"vitis_workspace"
        core,elf,db = identify_app(workspace)
        app = core.parent.parent
        check_sources(app_sources(app),expected)
        if elf.read_bytes()!=old_elf or (app/irq.SOURCE).read_bytes()!=files[irq.SOURCE]:
            raise ValueError("exact retained workspace mismatch")
        for name in ("compile_commands.json","CMakeCache.txt"):
            raw = (db.parent/name).read_bytes()
            if raw!=files["build_inputs/"+name]:
                raise ValueError("retained build configuration drift "+name)
            q.write(receipt,"build_inputs/"+name,raw)
        for name in (SELF,SOURCE_TOOL,TEST,RUNNER):
            raw = (q.ROOT/name).read_bytes()
            if raw!=q.git_bytes(rev,name):
                raise ValueError("uncommitted source "+name)
            if name==RUNNER and raw!=accepted["inputs/"+name]:
                raise ValueError("accepted native wrapper drift")
            q.write(receipt,"inputs/"+name,raw)
        q.write(receipt,"original_source/xpfw_interrupts.c",files[irq.SOURCE])
        q.write(receipt,"candidate_source/xpfw_interrupts.c",candidate)
        q.write(receipt,"original_pmufw.elf",old_elf)
        q.write(receipt,"reviewed_config.words",accepted["reviewed_config.words"])
        q.put_json(receipt,"original_app_hashes.json",expected)
        revised = dict(expected,**{irq.SOURCE:irq.NEW_SHA})
        q.put_json(receipt,"candidate_app_hashes.json",revised)
        q.write(receipt,"workspace.txt",(str(workspace)+"\n").encode())
        compilers = {shlex.split(row["command"])[0] for row in json.loads(db.read_text())}
        if len(compilers)!=1:
            raise ValueError("native compiler mapping")
        compiler = Path(compilers.pop())
        objdump,readelf = compiler.with_name("mb-objdump"),compiler.with_name("mb-readelf")
        vitis = shutil.which("vitis")
        if compiler.name!="mb-gcc" or not all(p.is_file() for p in (compiler,objdump,readelf)) or not vitis:
            raise ValueError("source Vitis 2025.2 settings; exact MicroBlaze tools required")
        if run([compiler,"--version"],out,receipt/"compiler.txt"):
            raise ValueError("native compiler version")
        old_inv = inventory(old_elf)
        q.put_json(receipt,"original_inventory.json",old_inv)
        if run([objdump,"-d",receipt/"original_pmufw.elf"],out,receipt/"original_disassembly.txt"):
            raise ValueError("original native disassembly")
        check_sources(app_sources(app),expected)
        if elf.read_bytes()!=old_elf or (app/irq.SOURCE).is_symlink():
            raise ValueError("pre-write workspace drift")
        result["workspace_modified"]=True
        (app/irq.SOURCE).write_bytes(candidate)
        check_sources(app_sources(app),revised)
        rc = run([vitis,"-s",receipt/"inputs"/RUNNER],out,receipt/"vitis_stdout.txt",
                 dict(os.environ,M085_PMU_EXISTING_WORKSPACE=str(workspace)))
        if rc or not build_log_ok((receipt/"vitis_stdout.txt").read_text(errors="replace")):
            raise ValueError("actual IRQ translation unit compile/link not established")
        check_sources(app_sources(app),revised)
        if identify_app(workspace)!=(core,elf,db):
            raise ValueError("native mapping changed")
        for name in ("compile_commands.json","CMakeCache.txt"):
            if (db.parent/name).read_bytes()!=files["build_inputs/"+name]:
                raise ValueError("native build configuration changed "+name)
        binary = elf.read_bytes()
        q.write(receipt,"candidate_pmufw.elf",binary)
        result.update(pmu_built=True,pmu_sha256=irq.sha(binary),pmu_bytes=len(binary))
        inv = inventory(binary)
        if inv["entry"]!=old_inv["entry"]:
            raise ValueError("native PMU entry drift")
        config = loaded_config(binary,accepted["reviewed_config.words"])
        q.put_json(receipt,"candidate_inventory.json",inv)
        if run([readelf,"-h","-lW","-sW","-SW",receipt/"candidate_pmufw.elf"],out,receipt/"pmufw.readelf"):
            raise ValueError("native ELF review")
        if run([objdump,"-d",receipt/"candidate_pmufw.elf"],out,receipt/"candidate_disassembly.txt"):
            raise ValueError("native disassembly review")
        symbols = (receipt/"pmufw.readelf").read_text()
        for name in ("M085Test3Lifetime","M085Test3CommonReady","M085EmReady","M085OvertempReady",
                     "OverTempHandler","EmEventHandler"):
            if not re.search(r"\b"+name+r"(?:\.[\w.]+)?\s*$",symbols,re.M):
                raise ValueError("retained safety symbol absent "+name)
        result.update(status=PASS,config_load_address=config,
                      same_load_bytes=inv==old_inv,identical_elf=binary==old_elf,
                      independent_native_review_required=True)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        if result["workspace_modified"] and elf is not None and elf.is_file():
            q.write(receipt,"observed_pmufw.elf",elf.read_bytes())
        q.put_json(receipt,"result.json",result)
        q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,default=Path.home()/"Thesis_Evidence/M08")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--capture",type=Path,required=True)
    p.add_argument("--use-accepted-workspace",action="store_true")
    a=p.parse_args()
    base=a.base.resolve()
    if (not a.use_accepted_workspace or a.out.is_symlink() or not a.out.is_dir() or
            a.out.resolve().parent!=base or not a.out.name.startswith("m08_control_phase2c_irq_native_") or
            any(a.out.iterdir())):
        p.error("fresh evidence output and explicit accepted workspace selection required")
    return build(base,a.out.resolve(),a.capture)


if __name__=="__main__":
    raise SystemExit(main())
