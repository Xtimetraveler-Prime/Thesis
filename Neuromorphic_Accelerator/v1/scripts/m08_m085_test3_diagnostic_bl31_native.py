#!/usr/bin/env python3
"""Distinct diagnostic BL31-only build, from the accepted PMU original.

No PMU build, board operation, pack, or physical authorization. Reuse old
reviewed TF-A checkout only as a clone source. Independent linked review
is mandatory even when this offline build receipt passes.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

import m08_m085_test3_tfa_native as native
import m08_m085_test3_first_fault_native as fault
import m08_m085_test3_pack as pack
import m08_m085_build_tfa_review as tfa
import m08_m085_qualified_physical_session as q
from m08_m085_boot_integration_review import ROOT,sha,find_archive,read_archive
from m08_m085_boot_firmware_review import write
from m08_m085_boot_firmware_resume import loaded_config
from m08_m085_pmu_review import is_microblaze_elf
from m08_m085_volatile_boot_pack import load_segments

PMU_ARCHIVE="f8446829550b2941efa90d79d25166ba2d1a828ea39624cd27a7ce9d1207243b"
PMU_BYTES=17631553
PMU_SHA="a375af1a00b7df200492ff831d7c54db05d347eac39885c6512da1923ef2534e"
PMU_REV="9b4c238e5a65ced711e3bd586f51b60c1e405c76"
PROFILE="TEST3_FIRST_FAULT_BL31_BUILD_ONLY"
PASS="TEST3_FIRST_FAULT_BL31_NATIVE_BUILD_ONLY_PASS"
PLATFORM=native.PLATFORM
IPI=native.IPI
EXTRA_PINS=native.EXTRA_PINS
HEADER="firmware/tfa2025_2/m085_test3_diagnostic_platform.h"
GATE="scripts/m08_m085_test3_diagnostic_uart_gate.tcl"
SELF="scripts/m08_m085_test3_diagnostic_bl31_native.py"
TEST="tests/test_m08_m085_test3_diagnostic_bl31.py"
CTEST="tests/m08_m085_test3_diagnostic_platform_test.c"
INPUTS=tuple(dict.fromkeys((*native.INPUTS,*fault.INPUTS,HEADER,GATE,SELF,TEST,CTEST)))
git_bytes=native.git_bytes

# Same lock, fixed APU0/PMU0, seven non-CRC words and terminal timeout.
# Vendor pm_ipi_buff_read copies six full words and returns raw word0.
# Unlike general PM API status, the private diagnostic status is exact;
# do not mask upper bits with ERROR_CODE_MASK (0xffff).
IPI_HELPER=tfa.once(native.IPI_HELPER,'#include "m085_test3_lifetime.h"',
                    '#include "m085_test3_first_fault.h"')
IPI_HELPER=IPI_HELPER.replace("m085_test3_exchange_fixed","m085_test3_diagnostic_exchange_fixed")
IPI_HELPER=tfa.once(IPI_HELPER,"!m085_t3_request_shape(req,7)",
                    "!(m085_t3_request_shape(req,7) || m085_t3_diag_shape(req,7))")
IPI_HELPER=tfa.once(IPI_HELPER,"ERROR_CODE_MASK & (uint32_t)pm_ipi_buff_read",
                    "(uint32_t)pm_ipi_buff_read")

def patch_ipi(raw):
    if tfa.blob(raw)!=EXTRA_PINS[IPI]:raise ValueError("unexpected vendor IPI source")
    return raw+("\n"+IPI_HELPER).encode()

def service_source(old):
    s=native.service_source(old).decode("ascii")
    s=tfa.once(s,'#include "m085_test3_platform.h"','#include "m085_test3_diagnostic_platform.h"')
    s=tfa.once(s,'NOTICE("M085_TEST3 PROFILE_READY; supervised cold session only\\n");',
                 'NOTICE("M085_TEST3 PROFILE_READY; supervised cold session only\\n");\n'
                 '    NOTICE("M085_DIAG PROFILE_READY\\n");')
    return s.encode("ascii")

def accepted_pmu(base,receipt,rev):
    path=find_archive(base,"original_test3_first_fault_pmu_native.tar.gz",PMU_ARCHIVE)
    raw=q.exact(path.read_bytes(),PMU_ARCHIVE,"diagnostic PMU original",PMU_BYTES)
    d=q.records(raw)
    result=json.loads(d["result.json"])
    expected={"status":"TEST3_FIRST_FAULT_PMU_NATIVE_BUILD_ONLY_PASS",
        "profile":"TEST3_FIRST_FAULT_PMU_BUILD_ONLY","workspace_modified":True,
        "pmu_built":True,"arm_enabled":False,"physical_release":False,
        "boot_authorized":False,"board_access":False,"config_load_address":0xffdd2154,
        "pmu_sha256":PMU_SHA,"pmu_bytes":882368}
    if len(d)!=85 or d["owner_revision.txt"].decode().strip()!=PMU_REV or result!=expected:
        raise ValueError("not accepted diagnostic PMU native result")
    names={k.removeprefix("inputs/") for k in d if k.startswith("inputs/")}
    if len(names)!=63 or names!=set(fault.INPUTS):raise ValueError("diagnostic PMU source set")
    for name in names:
        data=d["inputs/"+name]
        if data!=git_bytes(PMU_REV,name) or data!=git_bytes(rev,name) or data!=(ROOT/name).read_bytes():
            raise ValueError("diagnostic PMU source drift: "+name)
    failed,prior=fault.original_failure(d["original_failed_test3_physical.tar.gz"])
    if d["accepted_test3_pmufw.elf"]!=prior["test3_pmufw.elf"]:raise ValueError("prior PMU mismatch")
    for name,pin in fault.AUDIT_PINS.items():
        if tfa.blob(d["audit/"+name])!=pin:raise ValueError("vendor header mismatch")
    for name in ("compile_commands.json","CMakeCache.txt"):
        if d["build_inputs/"+name]!=prior["build_inputs/"+name]:raise ValueError("native flags changed")
    hashes=json.loads(prior["expected_app_hashes.json"])
    for name,fn in fault.PATCHES.items():
        if fn(d["original/"+name])!=d["patched/"+name] or hashes["src/"+name]!=sha(d["original/"+name]):
            raise ValueError("diagnostic patch replay mismatch: "+name)
        hashes["src/"+name]=sha(d["patched/"+name])
    header=Path(fault.HEADER).name
    if d["patched/"+header]!=d["inputs/"+fault.HEADER]:raise ValueError("diagnostic header mismatch")
    hashes["src/"+header]=sha(d["patched/"+header])
    if hashes!=json.loads(d["expected_app_hashes.json"]):raise ValueError("diagnostic app manifest mismatch")
    elf=q.exact(d["first_fault_pmufw.elf"],PMU_SHA,"diagnostic PMU executable",882368)
    cfg=d["reviewed_config.words"]
    if (elf!=d["observed_pmufw.elf"] or not is_microblaze_elf(elf) or
        cfg!=prior["reviewed_config.words"] or len(cfg)!=1772 or
        loaded_config(elf,cfg)!=0xffdd2154 or
        not fault.build_log_ok(d["vitis_stdout.txt"].decode()) or
        pack.code_words(elf,d["pmufw.disassembly.txt"])!=17607):
        raise ValueError("diagnostic PMU executable/config/link mismatch")
    write(receipt,"accepted_diagnostic_pmu_original.tar.gz",raw)
    write(receipt,"accepted_diagnostic_pmufw.elf",elf)
    return d

def derive_diagnostic_runner(raw,stage,old_gate,test3_gate,diag_gate,old_rows,new_rows):
    """Source-only transform for a future independently accepted package.

    No launcher or board operations. Keep all target accesses and the
    original one release verbatim; replace only the post-release UART tail.
    """
    s=pack.derive_runner(raw,stage,old_gate,test3_gate,old_rows,new_rows).decode("ascii")
    s=tfa.once(s,"proc m085_run {} {",diag_gate.decode("ascii").rstrip()+"\n\nproc m085_run {} {")
    s=tfa.once(s,pack.TAIL,"    m085_diag_wait $uart\n    return\n")
    s=tfa.once(s,"# M08.5 bounded Test3 commissioning candidate, XSDB 2025.2.",
                 "# M08.5 distinct Test3 diagnostic candidate, XSDB 2025.2.")
    if s.count("mwr -bypass-cache-sync 0xfffe9e80 0x4d303835")!=1:
        raise ValueError("single FSBL release changed")
    return s.encode("ascii")

def build_log_ok(log):
    return (log.endswith("exit=0\n") and "bl31.bin successfully" in log and
        re.search(r"(?m)^\s*LD\s+.*bl31/bl31\.elf$",log) is not None and
        "CC      plat/xilinx/zynqmp/m085_research/m085_custom_svc.c" in log and
        "CC      plat/xilinx/common/pm_service/pm_ipi.c" in log)

def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":PROFILE,"arm_enabled":False,
            "physical_release":False,"boot_authorized":False,"pmu_rebuilt":False,
            "bitstream_created":False,"bl31_built":False,"board_access":False}
    try:
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            if data!=git_bytes(rev,name):raise ValueError("uncommitted source: "+name)
            write(receipt,"inputs/"+name,data)
        accepted_pmu(base,receipt,rev)
        previous,old=native.accepted_tfa(base,receipt)
        if subprocess.check_output(["git","rev-parse","HEAD"],cwd=previous,text=True).strip()!=tfa.REV:
            raise ValueError("accepted TF-A workspace revision changed")
        for tool in ("gcc","readelf","objdump"):
            if not shutil.which(cross+tool):raise ValueError("missing AArch64 "+tool)
        src=out/"tfa"
        tfa.command(["git","clone","--no-hardlinks","--no-checkout",previous,src],out,receipt/"clone.txt")
        tfa.command(["git","checkout","--detach",tfa.REV],src,receipt/"checkout.txt")
        if subprocess.check_output(["git","rev-parse","HEAD"],cwd=src,text=True).strip()!=tfa.REV:
            raise ValueError("unexpected vendor checkout")
        pins={**tfa.PINS,PLATFORM:"bf6ed58bba5115b3e9544bba90314276c7f6034f",**EXTRA_PINS}
        for name,pin in pins.items():
            data=(src/name).read_bytes()
            if tfa.blob(data)!=pin:raise ValueError("vendor pin mismatch: "+name)
            write(receipt,"upstream/"+name,data)
        for name in (tfa.SIP,tfa.STD,tfa.SETUP,PLATFORM):
            data=old["receipt/patched/"+name]
            (src/name).write_bytes(data)
            write(receipt,"patched/"+name,data)
        ipi=patch_ipi((src/IPI).read_bytes())
        (src/IPI).write_bytes(ipi)
        write(receipt,"patched/"+IPI,ipi)
        pkg=src/tfa.PKG;pkg.mkdir()
        for name in INPUTS:
            if name.startswith("firmware/"):
                (pkg/Path(name).name).write_bytes((receipt/"inputs"/name).read_bytes())
        svc=service_source(old["receipt/probe_custom_svc.c"])
        (pkg/"m085_custom_svc.c").write_bytes(svc)
        write(receipt,"test3_custom_svc.c",svc)
        tfa.command(["git","diff","--",tfa.SIP,tfa.STD,tfa.SETUP,PLATFORM,IPI],
                    src,receipt/"dispatcher.diff")
        env=dict(os.environ)
        for key in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES"):env.pop(key,None)
        tfa.command([cross+"gcc","--version"],out,receipt/"compiler.txt")
        tfa.command(["make","-j2","PLAT=zynqmp","DEBUG=1","SPD=none","ZYNQMP_WDT_RESTART=0",
            "ZYNQMP_CONSOLE=cadence1","CONSOLE_RUNTIME=cadence1","CUSTOM_PKG_PATH="+tfa.PKG,
            "CROSS_COMPILE="+cross,"bl31"],src,receipt/"build.txt",env)
        for name in ("bl31.elf","bl31.map"):
            write(receipt,name,(src/"build/zynqmp/debug/bl31"/name).read_bytes())
        elf=(receipt/"bl31.elf").read_bytes()
        result["bl31_built"]=True
        if sha(elf) in (native.OLD_ELF,pack.ELF_SHA):raise ValueError("unchanged historical BL31")
        segs=load_segments(elf,0x1000,0,0x200000)
        if len(segs)!=2 or segs[0][2]!=5 or segs[1][2]!=6:
            raise ValueError("unexpected BL31 load layout")
        layout=[{"name":"bl31_load%d.bin"%i,"address":addr,"bytes":len(data),"flags":flags,"sha256":sha(data)}
                for i,(addr,data,flags) in enumerate(segs)]
        write(receipt,"load_layout.json",(json.dumps(layout,indent=2)+"\n").encode())
        tfa.command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
        tfa.command([cross+"objdump","-d",receipt/"bl31.elf"],out,receipt/"bl31_disassembly.txt")
        log=(receipt/"build.txt").read_text()
        if not build_log_ok(log):raise ValueError("actual diagnostic BL31 compile/link not established")
        count=pack.code_words(elf,(receipt/"bl31_disassembly.txt").read_bytes())
        if not count:raise ValueError("empty linked opcode evidence")
        result.update(status=PASS,bl31_sha256=sha(elf),bl31_bytes=len(elf),
                      pmu_sha256=PMU_SHA,load_layout=layout,linked_instruction_words=count)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        write(receipt,"result.json",(json.dumps(result,indent=2)+"\n").encode())
        ledger=[sha(q.read_bytes())+"  "+q.relative_to(receipt).as_posix()
                for q in sorted(receipt.rglob("*")) if q.is_file()]
        write(receipt,"SHA256SUMS",("\n".join(ledger)+"\n").encode())
        with tarfile.open(out/"original_test3_diagnostic_bl31_native.tar.gz","x:gz") as ar:
            ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/"original_test3_diagnostic_bl31_native.tar.gz")
    return 0 if result["status"]==PASS else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    a=ap.parse_args()
    base,out=a.evidence_root.resolve(strict=True),a.out.resolve(strict=True)
    if (out.parent!=base or not out.name.startswith("m08_m085_test3_diagnostic_bl31_native_") or
        not out.is_dir() or any(out.iterdir())):
        ap.error("use fresh empty output directory under M08")
    return build(base,out,a.cross)

if __name__=="__main__":
    raise SystemExit(main())
