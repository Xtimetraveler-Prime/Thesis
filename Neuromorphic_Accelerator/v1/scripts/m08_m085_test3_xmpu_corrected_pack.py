#!/usr/bin/env python3
"""One offline native BL31 correction + distinct exact package preflight.

Reuse accepted diagnostic PMU/bit/FSBL/Linux; no board operations or launch
mode. Final independent linked/pack acceptance precedes physical launch.
"""
import argparse
import contextlib
import json
import os
from pathlib import Path
import shutil
import subprocess

import m08_m085_test3_diagnostic_physical as previous
import m08_m085_test3_diagnostic_pack as pack
import m08_m085_test3_diagnostic_bl31_native as native
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
import m08_m085_build_tfa_review as tfa
import m08_m085_test3_pack as old
import m08_m085_test3_xmpu_review as review
from m08_m085_boot_integration_review import find_archive
from m08_m085_volatile_boot_pack import load_segments

ROOT=q.ROOT
FAIL_REV="eb0d9289d67e410f0b34313290b404c3466f00cf"
FAIL_SHA="9d8ff1d8386f72ba6f88cd39538de8df09d36818091529009776883630230922"
FAIL_BYTES=38321828
PROFILE=review.PROFILE
PASS="OFFLINE_TEST3_XMPU_CORRECTED_NATIVE_PACK_PASS"
ARCHIVE="original_test3_xmpu_corrected_native_pack.tar.gz"
DIR_PREFIX="m08_m085_test3_xmpu_corrected_native_pack_"
SELF="scripts/m08_m085_test3_xmpu_corrected_pack.py"
REVIEW="scripts/m08_m085_test3_xmpu_review.py"
HEADER="firmware/tfa2025_2/m085_hp0_xmpu_addr_fix.h"
OLD_HEADER="firmware/tfa2025_2/m085_hp0_xmpu.h"
TEST="tests/test_m08_m085_test3_xmpu_corrected_pack.py"
CTEST="tests/m08_m085_test3_xmpu_addr_fix_test.c"
INPUTS=tuple(dict.fromkeys((*previous.INPUTS,SELF,REVIEW,HEADER,TEST,CTEST)))

def original_records(raw,rev):
    failed=q.records(q.exact(raw,FAIL_SHA,"consumed diagnostic physical original",FAIL_BYTES))
    if len(failed)!=105 or failed["owner_revision.txt"].decode().strip()!=FAIL_REV:
        raise ValueError("physical evidence ledger/revision mismatch")
    names={k.removeprefix("inputs/") for k in failed if k.startswith("inputs/")}
    if names!=set(previous.INPUTS) or len(names)!=72:
        raise ValueError("physical original input set")
    # The historical launcher had a mandatory cooling note. Its old bytes
    # must match the original Git revision, not the later CLI cleanup.
    for name in names:
        v=failed["inputs/"+name]
        if v!=q.git_bytes(FAIL_REV,name):
            raise ValueError("original diagnostic source mismatch: "+name)
        if name not in (previous.SELF,previous.TEST) and v!=(ROOT/name).read_bytes():
            raise ValueError("historical unchanged source mismatch: "+name)
    expected={"status":"DIAGNOSTIC_EVIDENCE_COMPLETE_WORKLOAD_FAILED",
            "profile":pack.PROFILE,"host_complete":False,"arm_observed":True,
            "physical_ddr_verified":False,"allocation_release_authorized":False,
            "physical_release":False,"workload_failed":True}
    if json.loads(failed["test3_session_result.json"])!=expected:
        raise ValueError("not the consumed complete diagnostic failure")
    fault=previous.review_fault(failed["uart.log"])
    if fault!=json.loads(failed["uart_fault_review.json"]) or \
       tuple(fault[k] for k in ("failed_sequence","event","bank","bank_status","xpu_base","isr","raw1","raw2","xppu_offset"))!=\
       (1434,5,1,"02000000","fd030000","00000002","0007fef0","00000280","00000000"):
        raise ValueError("not the observed XMPU3 fault")
    h=json.loads(failed["host_session_result.json"])
    if (h.get("xsdb_exit_code")!=1 or not h.get("xsdb_started") or not h.get("exclusive_uart") or
        h.get("pack_sha256")!=previous.PACK_SHA or h.get("runner_sha256")!=pack.RUNNER_SHA):
        raise ValueError("physical host result mismatch")
    prior_raw=failed["accepted_original_diagnostic_pack_preflight.tar.gz"]
    prior=previous.validate(prior_raw,rev)
    for k in ("manifest.json",q.RUNNER,"original_"+q.RUNNER):
        if failed[k]!=prior[k]:raise ValueError("physical package identity mismatch: "+k)
    if failed["verified_bundle/"+q.BIT]!=prior[q.BIT]:raise ValueError("physical bit mismatch")
    for row in json.loads(prior["manifest.json"])["payloads"]:
        name=row["name"];v=prior["payloads/"+name]
        if failed["verified_bundle/payloads/"+name]!=v or \
           ("address" in row and failed["ddr_readbacks/"+name]!=v):
            raise ValueError("physical staged/readback mismatch: "+name)
    stages=[failed["stage_"+n+".bin"] for n in ("before","observed","after")]
    if len(stages[0])!=136 or len(set(stages))!=1:raise ValueError("physical stage snapshots")
    return prior

def verify_overlay(old_header,new_header):
    """Require only exact address-field changes; the old sources stay intact."""
    s=old_header.decode("ascii")
    s=tfa.once(s," * BUILD REVIEW ONLY; no physical release or authorization from this lock.",
        " * DISTINCT Test3 DDR address-field correction. UG1087 ADDR[27:8]\n"
        " * maps to PA[39:20]; the low eight bits of the register are zero.\n"
        " * Keep the original exact secure MID, default deny and one-time lock.\n"
        " * Installed as m085_hp0_xmpu.h only in the new native build overlay.")
    s=tfa.once(s,"#define M085_XMPU_CTRL 0x00U",
        "#define M085_HP0_GRANULE UINT32_C(0x100000)\n"
        "#define M085_XMPU_START_WORD (M085_HP0_LO >> 12)\n"
        "#define M085_XMPU_END_WORD ((M085_HP0_END-M085_HP0_GRANULE) >> 12)\n"
        "_Static_assert((M085_HP0_LO & (M085_HP0_GRANULE-1U))==0 &&\n"
        "               (M085_HP0_END & (M085_HP0_GRANULE-1U))==0 &&\n"
        "               M085_HP0_END-M085_HP0_LO==M085_HP0_GRANULE,\n"
        "               \"exact one aligned DDR granule\");\n"
        "_Static_assert(M085_XMPU_START_WORD==UINT32_C(0x0007fe00) &&\n"
        "               M085_XMPU_END_WORD==UINT32_C(0x0007fe00),\n"
        "               \"UG1087 DDR region address encoding\");\n"
        "#define M085_XMPU_CTRL 0x00U")
    for a,z in (("M085_HP0_LO>>20","M085_XMPU_START_WORD"),
                ("(M085_HP0_END-1U)>>20","M085_XMPU_END_WORD")):
        if s.count(a)!=2:raise ValueError("old address encoding anchors")
        s=s.replace(a,z)
    if s.encode("ascii")!=new_header:raise ValueError("nonminimal firmware overlay")
    return new_header

def corrected_gate(s):
    for addr in ("fd030100","fd030104"):
        s=tfa.once(s,addr+" 0xffffffff 0x7fe",addr+" 0xffffffff 0x7fe00")
    return s

def derive_runner(raw,a,z):
    s=raw.decode("ascii")
    for name in ("bl31_load0.bin","bl31_load1.bin"):
        before,after=a[name],z[name]
        s=old.once(s,"%s %d %s"%(name,before["bytes"],before["sha256"]),
                    "%s %d %s"%(name,after["bytes"],after["sha256"]))
        if before["address"]!=after["address"]:
            s=old.once(s,"%s 0x%08x"%(name,before["address"]),"%s 0x%08x"%(name,after["address"]))
    s=corrected_gate(s)
    s=old.once(s,"# M08.5 distinct Test3 diagnostic candidate, XSDB 2025.2.",
              "# M08.5 distinct Test3 XMPU address correction candidate, XSDB 2025.2.")
    if s.count("mwr -bypass-cache-sync 0xfffe9e80 0x4d303835")!=1 or \
       s.count("    m085_diag_wait $uart\n    return\n")!=1:
        raise ValueError("single release/terminal UART policy changed")
    return s.encode("ascii")

def payloads(prior,segs):
    a={r["name"]:dict(r) for r in json.loads(prior["manifest.json"])["payloads"]}
    z={n:dict(r) for n,r in a.items()}
    if len(a)!=8 or set(a)!=set(q.PAYLOAD_ADDRESSES) or len(segs)!=2 or \
       [s[2] for s in segs]!=[5,6]:raise ValueError("payload set or BL31 LOAD flags")
    values={n:q.exact(prior["payloads/"+n],r["sha256"],n,r["bytes"]) for n,r in a.items()}
    for i,(addr,raw,flags) in enumerate(segs):
        n="bl31_load%d.bin"%i
        values[n]=raw;z[n].update(address=addr,bytes=len(raw),sha256=q.sha(raw))
    ranges=sorted((r["address"],r["address"]+r["bytes"]) for r in z.values() if "address" in r)
    if len(ranges)!=6 or any(end>start for (_,end),(start,_) in zip(ranges,ranges[1:])):
        raise ValueError("staging range overlap")
    return a,z,values,sum(end-start for start,end in ranges)

def native_build(base,out,receipt,prior,cross,result):
    # Clone the prior pinned checkout, not the previous patched working tree.
    native_raw=prior["reviewed_original_diagnostic_bl31_native.tar.gz"]
    d=q.records(q.exact(native_raw,pack.NATIVE_SHA,"accepted diagnostic BL31 native",pack.NATIVE_BYTES))
    native_path=find_archive(base,"original_test3_diagnostic_bl31_native.tar.gz",pack.NATIVE_SHA)
    source=native_path.parent/"tfa"
    if subprocess.check_output(["git","rev-parse","HEAD"],cwd=source,text=True).strip()!=tfa.REV:
        raise ValueError("prior native vendor checkout revision")
    for tool in ("gcc","readelf","objdump"):
        if not shutil.which(cross+tool):raise ValueError("missing AArch64 "+tool)
    src=out/"tfa"
    tfa.command(["git","clone","--no-hardlinks","--no-checkout",source,src],out,receipt/"clone.txt")
    tfa.command(["git","checkout","--detach",tfa.REV],src,receipt/"checkout.txt")
    if subprocess.check_output(["git","rev-parse","HEAD"],cwd=src,text=True).strip()!=tfa.REV:
        raise ValueError("new vendor checkout revision")
    pins={**tfa.PINS,**native.EXTRA_PINS,native.PLATFORM:"bf6ed58bba5115b3e9544bba90314276c7f6034f"}
    for name,pin in pins.items():
        data=(src/name).read_bytes()
        if tfa.blob(data)!=pin or data!=d["upstream/"+name]:
            raise ValueError("vendor pin drift: "+name)
        q.write(receipt,"upstream/"+name,data)
    for name in (tfa.SIP,tfa.STD,tfa.SETUP,native.PLATFORM,native.IPI):
        data=d["patched/"+name]
        (src/name).write_bytes(data);q.write(receipt,"patched/"+name,data)
    pkg=src/tfa.PKG;pkg.mkdir()
    for name in native.INPUTS:
        if name.startswith("firmware/"):
            data=d["inputs/"+name]
            if name==OLD_HEADER:
                data=verify_overlay(data,(ROOT/HEADER).read_bytes())
                q.write(receipt,"effective_hp0_xmpu.h",data)
            (pkg/Path(name).name).write_bytes(data)
    svc=d["test3_custom_svc.c"]
    (pkg/"m085_custom_svc.c").write_bytes(svc);q.write(receipt,"test3_custom_svc.c",svc)
    # Capture the actual effective package files, not only their sources.
    for path in sorted(pkg.iterdir()):
        if path.is_file():q.write(receipt,"effective_package/"+path.name,path.read_bytes())
    tfa.command(["git","diff","--",tfa.SIP,tfa.STD,tfa.SETUP,native.PLATFORM,native.IPI],
                src,receipt/"dispatcher.diff")
    env=dict(os.environ)
    for key in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES"):env.pop(key,None)
    tfa.command([cross+"gcc","--version"],out,receipt/"compiler.txt")
    tfa.command(["make","-j2","PLAT=zynqmp","DEBUG=1","SPD=none","ZYNQMP_WDT_RESTART=0",
        "ZYNQMP_CONSOLE=cadence1","CONSOLE_RUNTIME=cadence1","CUSTOM_PKG_PATH="+tfa.PKG,
        "CROSS_COMPILE="+cross,"bl31"],src,receipt/"build.txt",env)
    for name in ("bl31.elf","bl31.map"):
        q.write(receipt,name,(src/"build/zynqmp/debug/bl31"/name).read_bytes())
    result["bl31_built"]=True
    elf=(receipt/"bl31.elf").read_bytes()
    if q.sha(elf) in (pack.ELF_SHA,old.ELF_SHA,native.native.OLD_ELF):
        raise ValueError("unchanged historical BL31")
    segs=load_segments(elf,0x1000,0,0x200000)
    if len(segs)!=2 or [f for a,v,f in segs]!=[5,6]:raise ValueError("new ELF LOAD layout")
    tfa.command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
    tfa.command([cross+"objdump","-d",receipt/"bl31.elf"],out,receipt/"bl31_disassembly.txt")
    log=(receipt/"build.txt").read_text()
    if not native.build_log_ok(log) or "CC      "+tfa.PKG+"/m085_hp0_xmpu.c" not in log:
        raise ValueError("actual corrected XMPU compile/link missing")
    count=old.code_words(elf,(receipt/"bl31_disassembly.txt").read_bytes())
    if not count:raise ValueError("missing linked instructions")
    layout=[{"name":"bl31_load%d.bin"%i,"address":a,"bytes":len(v),"flags":f,"sha256":q.sha(v)}
            for i,(a,v,f) in enumerate(segs)]
    q.put_json(receipt,"load_layout.json",layout)
    result.update(bl31_sha256=q.sha(elf),bl31_bytes=len(elf),linked_instruction_words=count,load_layout=layout)
    return segs

def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":PROFILE,"stage":"VERIFY_SOURCES",
            "arm_enabled":False,"physical_release":False,"boot_authorized":False,
            "board_access":False,"pmu_rebuilt":False,"bitstream_created":False,
            "bl31_built":False,"xsdb_smoke_pass":False}
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            v=(ROOT/name).read_bytes()
            if v!=q.git_bytes(rev,name):raise ValueError("uncommitted source: "+name)
            q.write(receipt,"inputs/"+name,v)
        result["stage"]="VERIFY_PRIOR"
        raw=find_archive(base,previous.ARCHIVE,FAIL_SHA).read_bytes()
        prior=original_records(raw,rev)
        q.write(receipt,"accepted_original_diagnostic_physical.tar.gz",raw)
        result["stage"]="BUILD_BL31"
        segs=native_build(base,out,receipt,prior,cross,result)
        result["stage"]="DERIVE_PACK"
        a,z,values,total=payloads(prior,segs)
        # The executable LOAD bytes, not just debug metadata, must change.
        if all(a[n]==z[n] for n in ("bl31_load0.bin","bl31_load1.bin")):
            raise ValueError("unchanged executable LOADs")
        runner=derive_runner(prior[q.RUNNER],a,z)
        q.write(receipt,"original_"+q.RUNNER,prior[q.RUNNER])
        q.write(receipt,q.RUNNER,runner)
        q.syntax_check(runner,receipt)
        q.write(receipt,q.BIT,q.exact(prior[q.BIT],q.BIT_SHA,"unchanged bitstream",7797837))
        for name,v in values.items():q.write(receipt,"payloads/"+name,v)
        manifest={"profile":PROFILE,"owner_revision":rev,"prior_physical_sha256":FAIL_SHA,
            "prior_preflight_sha256":previous.PACK_SHA,"prior_bl31_sha256":pack.ELF_SHA,
            "bl31_sha256":result["bl31_sha256"],"pmu_sha256":pack.PMU_SHA,"bitstream_sha256":q.BIT_SHA,
            "original_runner_sha256":pack.RUNNER_SHA,"runner_sha256":q.sha(runner),
            "payloads":list(z.values()),"debugger_staging_bytes":total,"xmpu_region_words":[review.WORD,review.WORD],
            "contains_conditional_arm":True,"arm_enabled":False,"physical_release":False,"boot_authorized":False,
            "expected_axi_read_bytes":1024,"expected_axi_write_bytes":512,"expected_capture_bytes":66048}
        q.put_json(receipt,"manifest.json",manifest)
        result["stage"]="OFFLINE_XSDB_SMOKE"
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=previous.XSDB_PATH:
            raise ValueError("accepted XSDB environment required")
        result["xsdb_path"]=str(Path(xsdb).resolve())
        with (receipt/"xsdb_smoke.log").open("x") as log,contextlib.redirect_stdout(log):
            if host.check_xsdb()!=0:raise ValueError("offline XSDB smoke failed")
        result.update(status=PASS,stage="COMPLETE",xsdb_smoke_pass=True,payloads=8,
                      debugger_staging_bytes=total,runner_sha256=q.sha(runner),pmu_sha256=pack.PMU_SHA,
                      bitstream_sha256=q.BIT_SHA,manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(receipt,"result.json",result)
        q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    a=ap.parse_args()
    base,out=a.evidence_root.resolve(strict=True),a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith(DIR_PREFIX) or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh empty corrected offline evidence directory required")
    return build(base,out,a.cross)

if __name__=="__main__":raise SystemExit(main())
