#!/usr/bin/env python3
"""Build-only first-error evidence recorder from exact failed physical Test3.

Keep the original one-attempt guard and all vendor protection actions.
No ARM authorization, physical run or BL31/FPGA rebuild.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil

import m08_m085_qualified_physical_session as q
import m08_m085_test3_physical_session as physical
import m08_m085_test3_pack as pack
from m08_m085_boot_integration_review import ARCHIVES,find_archive,sha,git_blob
from m08_m085_boot_firmware_resume import loaded_config
from m08_m085_native_boot_review import run
from m08_m085_pmu_review import identify_app,is_microblaze_elf
from m08_m085_pmu_resume import app_sources,check_sources
from m08_m085_test3_pmu_native import VITIS_RUNNER
from m08_m085_test3_tfa_native import PMU_ARCHIVE,PMU_BYTES,PMU_SHA

ROOT=q.ROOT
FAIL_SHA="c4c514db25788c7185383f10f484916997a5144d01c3c77981970d6757559cfe"
FAIL_BYTES=16385686
FAIL_REV="5d8c274795ad0d4087b93f408aacfbf38e7ed7a0"
HEADER="firmware/boot/m085_test3_first_fault.h"
SELF="scripts/m08_m085_test3_first_fault_native.py"
TEST="tests/test_m08_m085_test3_first_fault.py"
CTEST="tests/m08_m085_test3_first_fault_test.c"
INPUTS=tuple(dict.fromkeys((*pack.INPUTS,*physical.EXTRA,VITIS_RUNNER,HEADER,SELF,TEST,CTEST)))
PINS={"xpfw_error_manager.c":"4c55fa5a9827369483dab1971d1b3e58243b9142",
      "xpfw_xpu.c":"a2c7a92c0f5bcefd094fbcabda61fa10c573aaa1"}
AUDIT_PINS={"xpfw_error_manager.h":"1d7a83dac7351708e66ffd6dd77c5de88ee8c276",
            "xpfw_events.h":"4d969f6e7968e2dcefea837587cf2dc36028c4b2"}
PM="xpfw_mod_pm.c"
PM_SHA="c8571a0a11c0d07c211e37bb9d35cde2dbc76521ffaa13e7cb3124500f49473a"

def once(s,a,z):
    if s.count(a)!=1:raise ValueError("first fault patch anchor: "+repr(a))
    return s.replace(a,z,1)

PM_HOOKS=r"""
/* These hooks receive the original EM status and XPU ISR before W1C.
 * No additional MMIO unless the first error has a nonzero XPU ISR. */
static uint32_t M085Test3FaultRead(uint32_t address)
{
    return XPfw_Read32(address);
}
void M085Test3FaultStatus(u8 type,u32 status)
{
    m085_t3_fault_status(&M085Test3Fault,type,status);
}
void M085Test3FaultClose(u8 type)
{
    m085_t3_fault_close(&M085Test3Fault,type);
}
void M085Test3FaultXpu(u32 base,u32 isr)
{
    m085_t3_fault_xpu(&M085Test3Fault,base,isr,M085Test3FaultRead);
}
"""

def patch_pm(raw):
    if sha(raw)!=PM_SHA:raise ValueError("accepted Test3 PM module changed")
    s=raw.decode("ascii")
    s=once(s,'#include "m085_test3_lifetime.h"','#include "m085_test3_lifetime.h"\n#include "m085_test3_first_fault.h"')
    s=once(s,"static struct m085_t3_lifetime M085Test3Lifetime;",
        "static struct m085_t3_lifetime M085Test3Lifetime;\n"
        "static struct m085_t3_fault M085Test3Fault;\n"+PM_HOOKS)
    s=once(s,"    m085_t3_observe(&M085Test3Lifetime,M085_T3_EVENT,event);",
        "    m085_t3_fault_begin(&M085Test3Fault,&M085Test3Lifetime,event);\n"
        "    m085_t3_observe(&M085Test3Lifetime,M085_T3_EVENT,event);")
    s=once(s,"m085_t3_request_shape(payload,len))",
        "(m085_t3_request_shape(payload,len) || m085_t3_diag_shape(payload,len)))")
    s=once(s,"    m085_t3_request(&M085Test3Lifetime,1U,M085Test3Ready(),payload,len,response);\n"
        "    if(XST_SUCCESS!=XPfw_IpiWriteResponse(module,src,response,M085_T3_WORDS))\n"
        "        m085_t3_fail(&M085Test3Lifetime,M085_T3_RESPONSE,0U);",
        "    if(m085_t3_diag_shape(payload,len)){\n"
        "        m085_t3_fault_page(&M085Test3Fault,&M085Test3Lifetime,payload,len,response);\n"
        "        if(XST_SUCCESS!=XPfw_IpiWriteResponse(module,src,response,M085_T3_WORDS))\n"
        "            M085Test3Fault.next_page=0U;\n"
        "        return 1;\n"
        "    }\n"
        "    m085_t3_request(&M085Test3Lifetime,1U,M085Test3Ready(),payload,len,response);\n"
        "    if(XST_SUCCESS!=XPfw_IpiWriteResponse(module,src,response,M085_T3_WORDS))\n"
        "        m085_t3_fail(&M085Test3Lifetime,M085_T3_RESPONSE,0U);\n"
        "    else m085_t3_fault_note_failure(&M085Test3Fault,&M085Test3Lifetime,payload,len,response);")
    return s.encode("ascii")

def patch_em(raw):
    if git_blob(raw)!=PINS["xpfw_error_manager.c"]:raise ValueError("vendor EM source changed")
    s=raw.decode("ascii")
    start=s.index("s32 XPfw_EmProcessError(u8 ErrorType)")
    end=s.index("s32 XPfw_EmEnablePSError",start)
    part=s[start:end]
    part=once(part,"XPfw_Write32(RegAddress, ErrRegVal);",
        "M085Test3FaultStatus(ErrorType,ErrRegVal);\n\tXPfw_Write32(RegAddress, ErrRegVal);")
    part=once(part,"Done:\n\treturn Status;","Done:\n\tM085Test3FaultClose(ErrorType);\n\treturn Status;")
    return (s[:start]+"extern void M085Test3FaultStatus(u8,u32);\n"
        "extern void M085Test3FaultClose(u8);\n\n"+part+s[end:]).encode("ascii")

def patch_xpu(raw):
    if git_blob(raw)!=PINS["xpfw_xpu.c"]:raise ValueError("vendor XPU source changed")
    s=raw.decode("ascii")
    s=once(s,"void XPfw_XpuIntrAck(void)","extern void M085Test3FaultXpu(u32,u32);\n\nvoid XPfw_XpuIntrAck(void)")
    anchor="XpuIntSts = XPfw_Read32(XpuRegList[Idx].BaseAddress + XPU_ISR_OFFSET);"
    s=once(s,anchor,anchor+"\n\t\tM085Test3FaultXpu(XpuRegList[Idx].BaseAddress,XpuIntSts);")
    return s.encode("ascii")

PATCHES={PM:patch_pm,"xpfw_error_manager.c":patch_em,"xpfw_xpu.c":patch_xpu}

def original_failure(raw):
    q.exact(raw,FAIL_SHA,"original failed physical Test3",FAIL_BYTES)
    d=q.records(raw)
    if len(d)!=90 or d["owner_revision.txt"].decode().strip()!=FAIL_REV:
        raise ValueError("wrong physical receipt revision or count")
    result=json.loads(d["test3_session_result.json"])
    host=json.loads(d["host_session_result.json"])
    if (result["status"]!="INCOMPLETE_OR_FAILED" or result["arm_observed"] is not None or
        result["physical_ddr_verified"] is not False or host["xsdb_exit_code"]!=1 or
        host["pack_sha256"]!=physical.PACK_SHA):
        raise ValueError("not the exact reviewed Test3 failure")
    lines=d["uart.log"].decode("ascii").splitlines()
    markers=("M085_TEST3 PMU_SEAL seq=1 state=1","M085_TEST3 OP 1 rc=0 state=1 seq=18",
        "M085_TEST3 ARM_WRITE a4001000 00000001 seq=310","M085_TEST3 STATUS 0000004b seq=314",
        "M085_TEST3 OP 3 rc=0 state=2 seq=328","M085_TEST3 STATUS 0000006b seq=765",
        "M085_TEST3 STATUS 00000073 seq=1025",
        "M085_TEST3 PMU_FAILED seq=1434 rc=0 status=00000001 state=2 reason=3 event=5",
        "M085_TEST3 LIVE_FAILED state=5 seq=1434","M085 owner terminal rc=-1 state=6 capture_valid=0",
        "M085_CAPTURE_UNAVAILABLE","M085_INIT_IDLE_NO_COMMANDS")
    text="\n".join(lines)
    if any(text.count(m)!=1 for m in markers) or \
        [text.index(m) for m in markers]!=sorted(text.index(m) for m in markers) or "M085_CAPTURE_BEGIN" in text:
        raise ValueError("reviewed physical fault sequence changed")
    pre=q.records(q.exact(d["accepted_original_test3_pack_preflight.tar.gz"],physical.PACK_SHA,
                         "accepted Test3 preflight",physical.PACK_BYTES))
    if any(d[n]!=pre[n] for n in ("manifest.json",q.RUNNER,"original_"+q.RUNNER)):
        raise ValueError("original run differs from preflight")
    for row in json.loads(d["manifest.json"])["payloads"]:
        name=row["name"];data=pre["payloads/"+name]
        if data!=d["verified_bundle/payloads/"+name]:raise ValueError("physical payload mismatch")
        if row.get("address") is not None and data!=d["ddr_readbacks/"+name]:
            raise ValueError("physical debugger readback mismatch")
    if d["verified_bundle/"+q.BIT]!=pre[q.BIT] or not (
        d["stage_before.bin"]==d["stage_observed.bin"]==d["stage_after.bin"]):
        raise ValueError("physical bit or stage mismatch")
    native=q.records(q.exact(pre["reviewed_original_test3_tfa_native.tar.gz"],
                              pack.NATIVE_SHA,"reviewed native receipt",pack.NATIVE_BYTES))
    pmu=q.records(q.exact(native["accepted_pmu_original.tar.gz"],PMU_ARCHIVE,
                           "accepted native PMU",PMU_BYTES))
    if q.sha(pmu["test3_pmufw.elf"])!=PMU_SHA or pmu["test3_pmufw.elf"]!=native["accepted_test3_pmufw.elf"]:
        raise ValueError("accepted PMU identity")
    return d,pmu

def build_log_ok(log):
    return ("Vitis v2025.2" in log and "M085_EXISTING_PATCHED_PMU_BUILD_RETURNED" in log and
        "Build Finished successfully" in log and log.splitlines()[-1:]==["exit=0"] and
        all(re.search(r"Building C object[^\n]*"+re.escape(n)+r"\.(?:obj|o)",log) for n in PATCHES) and
        re.search(r"Linking C executable[^\n]*m085_pmu_app\.elf",log) is not None and
        not re.search(r"(?im)^\s*(?:FAILED:|ninja: build stopped|\[ERROR\]:)|\berror:",log))

def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":"TEST3_FIRST_FAULT_PMU_BUILD_ONLY",
            "workspace_modified":False,"pmu_built":False,"arm_enabled":False,
            "physical_release":False,"boot_authorized":False,"board_access":False}
    elf=None
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            if data!=q.git_bytes(rev,name):raise ValueError("uncommitted input: "+name)
            q.write(receipt,"inputs/"+name,data)
        path=find_archive(base,"original_test3_physical.tar.gz",FAIL_SHA)
        raw=path.read_bytes()
        failed,prior=original_failure(raw)
        q.write(receipt,"original_failed_test3_physical.tar.gz",raw)
        for name in (*pack.INPUTS,*physical.EXTRA):
            if failed["inputs/"+name]!=q.git_bytes(FAIL_REV,name) or failed["inputs/"+name]!=(ROOT/name).read_bytes():
                raise ValueError("original Test3 source drift: "+name)
        baseline=find_archive(base,*ARCHIVES["pmu_base"])
        workspace=baseline.parent/"vitis_workspace"
        core,elf,db=identify_app(workspace)
        src=core.parent;app=src.parent
        expected=json.loads(prior["expected_app_hashes.json"])
        check_sources(app_sources(app),expected)
        if elf.read_bytes()!=prior["test3_pmufw.elf"] or \
           (src/PM).read_bytes()!=prior["repaired_source/"+PM]:
            raise ValueError("workspace differs from accepted native Test3")
        q.write(receipt,"accepted_test3_pmufw.elf",elf.read_bytes())
        cfg=prior["reviewed_config.words"]
        q.write(receipt,"reviewed_config.words",cfg)
        for name in ("compile_commands.json","CMakeCache.txt"):
            data=(db.parent/name).read_bytes()
            if data!=prior["build_inputs/"+name]:raise ValueError("native build configuration drift")
            q.write(receipt,"build_inputs/"+name,data)
        for name,pin in AUDIT_PINS.items():
            data=(src/name).read_bytes()
            if git_blob(data)!=pin:raise ValueError("vendor diagnostic header changed: "+name)
            q.write(receipt,"audit/"+name,data)
        changed={}
        for name,fn in PATCHES.items():
            data=(src/name).read_bytes()
            q.write(receipt,"original/"+name,data)
            changed[name]=fn(data)
            q.write(receipt,"patched/"+name,changed[name])
        header=Path(HEADER).name
        if (src/header).exists():raise ValueError("unexpected prior diagnostic source")
        changed[header]=(ROOT/HEADER).read_bytes()
        q.write(receipt,"patched/"+header,changed[header])
        vitis=shutil.which("vitis");readelf=shutil.which(cross+"readelf")
        compilers={shlex.split(row["command"])[0] for row in json.loads(db.read_text())}
        if len(compilers)!=1:raise ValueError("not unique native PMU compiler")
        compiler=Path(compilers.pop());objdump=compiler.with_name("mb-objdump")
        if not vitis or not readelf or compiler.name!="mb-gcc" or not objdump.is_file():
            raise ValueError("source Vitis settings and install native ELF tools")
        result["workspace_modified"]=True
        for name,data in changed.items():
            (src/name).write_bytes(data);expected["src/"+name]=sha(data)
        check_sources(app_sources(app),expected)
        q.put_json(receipt,"expected_app_hashes.json",expected)
        rc=run([vitis,"-s",receipt/"inputs"/VITIS_RUNNER],out,
               receipt/"vitis_stdout.txt",dict(os.environ,M085_PMU_EXISTING_WORKSPACE=str(workspace)))
        if rc or not build_log_ok((receipt/"vitis_stdout.txt").read_text(errors="replace")):
            raise RuntimeError("actual first-fault PMU compile/link success not established")
        check_sources(app_sources(app),expected)
        if identify_app(workspace)!=(core,elf,db):raise ValueError("native PMU mapping changed")
        candidate=elf.read_bytes()
        if sha(candidate)==PMU_SHA or not is_microblaze_elf(candidate):raise ValueError("unchanged or invalid candidate")
        result["config_load_address"]=loaded_config(candidate,cfg)
        q.write(receipt,"first_fault_pmufw.elf",candidate)
        for cmd,name in (([readelf,"-h","-lW","-sW",receipt/"first_fault_pmufw.elf"],"pmufw.readelf"),
                         ([objdump,"-d",receipt/"first_fault_pmufw.elf"],"pmufw.disassembly.txt")):
            if run(cmd,out,receipt/name):raise RuntimeError("native linked review command failed")
        result.update(status="TEST3_FIRST_FAULT_PMU_NATIVE_BUILD_ONLY_PASS",pmu_built=True,
                      pmu_sha256=sha(candidate),pmu_bytes=len(candidate))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        if elf is not None and elf.is_file():q.write(receipt,"observed_pmufw.elf",elf.read_bytes())
        q.put_json(receipt,"result.json",result)
        q.seal(out,"original_test3_first_fault_pmu_native.tar.gz")
    print(json.dumps(result,indent=2))
    print(out/"original_test3_first_fault_pmu_native.tar.gz")
    return 0 if result["pmu_built"] else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    a=ap.parse_args()
    base,out=a.evidence_root.resolve(strict=True),a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_m085_test3_first_fault_pmu_native_") or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh empty evidence directory under M08 required")
    return build(base,out,a.cross)

if __name__=="__main__":raise SystemExit(main())
