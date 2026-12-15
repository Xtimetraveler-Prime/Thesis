#!/usr/bin/env python3
"""Exact reviewed diagnostic BL31 and PMU -> distinct board-off preflight.

No build, hardware connection, UART open, or launch mode. Original Test3
pack and attempt receipt remain immutable. This preflight is NOT release.
"""
import argparse
import contextlib
import json
from pathlib import Path
import shutil
import struct

import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
import m08_m085_test3_physical_session as historical
import m08_m085_test3_pack as old
import m08_m085_test3_diagnostic_bl31_native as native
import m08_m085_build_tfa_review as tfa
from m08_m085_boot_integration_review import find_archive
from m08_m085_volatile_boot_pack import load_segments

ROOT=q.ROOT
NATIVE_REV="e3fb12a987e19911e31c4568c35b44b94da4b174"
NATIVE_SHA="3b93c0c6bb1042cac89698f728966c01ae8106ed89ae366cb319bd3546cbe24e"
NATIVE_BYTES=18812605
ELF_SHA="45012f5432c456a6401446888031fef04c0fdfea16ef0b05764d2e71ae932412"
PMU_SHA=native.PMU_SHA
LOADS=((0x1000,57344,57344,5,"3209a5d4adb07fcdefb3bf67bb9e31a585bfa6842d77e52ac61257a578dd2ab0"),
       (0xf000,13635,77824,6,"24b1d10e5a407180a72dbffa30a389febb5eb4b4766ea962e8cf5ffb655f5569"))
RUNNER_SHA="17916fee846501080557ee810c40ec10ab225feace5c3afb66b28f6277e1baaf"
PROFILE="VOLATILE_JTAG_TEST3_FIRST_FAULT_DIAGNOSTIC"
PASS="OFFLINE_TEST3_DIAGNOSTIC_PACK_PREFLIGHT_PASS"
SELF="scripts/m08_m085_test3_diagnostic_pack.py"
TEST="tests/test_m08_m085_test3_diagnostic_pack.py"
INPUTS=tuple(dict.fromkeys((*native.INPUTS,SELF,TEST)))
ARCHIVE="original_test3_diagnostic_pack_preflight.tar.gz"
DIR_PREFIX="m08_m085_test3_diagnostic_pack_preflight_"

def native_records(raw,rev):
    d=q.records(q.exact(raw,NATIVE_SHA,"reviewed diagnostic BL31 native",NATIVE_BYTES))
    expected_layout=[{"name":"bl31_load%d.bin"%i,"address":a,"bytes":n,"flags":f,"sha256":h}
                     for i,(a,fs,n,f,h) in enumerate(LOADS)]
    expected={"status":native.PASS,"profile":native.PROFILE,"arm_enabled":False,
        "physical_release":False,"boot_authorized":False,"pmu_rebuilt":False,
        "bitstream_created":False,"bl31_built":True,"board_access":False,
        "bl31_sha256":ELF_SHA,"bl31_bytes":652848,"pmu_sha256":PMU_SHA,
        "load_layout":expected_layout,"linked_instruction_words":10653}
    if len(d)!=111 or json.loads(d["result.json"])!=expected or \
       d["owner_revision.txt"].decode().strip()!=NATIVE_REV:
        raise ValueError("not independently accepted diagnostic native result")
    names={k.removeprefix("inputs/") for k in d if k.startswith("inputs/")}
    if len(names)!=68 or names!=set(native.INPUTS):raise ValueError("diagnostic native source set")
    for name in names:
        data=d["inputs/"+name]
        if data!=q.git_bytes(NATIVE_REV,name) or data!=q.git_bytes(rev,name) or data!=(ROOT/name).read_bytes():
            raise ValueError("diagnostic native input drift: "+name)
    pins={**tfa.PINS,**native.EXTRA_PINS,native.PLATFORM:"bf6ed58bba5115b3e9544bba90314276c7f6034f"}
    for name,pin in pins.items():
        if tfa.blob(d["upstream/"+name])!=pin:raise ValueError("vendor pin mismatch: "+name)
    qualified=q.records(q.exact(d["accepted_qualified_tfa.tar.gz"],native.native.OLD_TFA,"accepted qualified native TF-A"))
    for name in (tfa.SIP,tfa.STD,tfa.SETUP,native.PLATFORM):
        if d["patched/"+name]!=qualified["patched/"+name]:
            raise ValueError("historical TF-A patch drift: "+name)
    if d["test3_custom_svc.c"]!=native.service_source(qualified["probe_custom_svc.c"]) or \
       d["patched/"+native.IPI]!=native.patch_ipi(d["upstream/"+native.IPI]):
        raise ValueError("diagnostic native patch replay mismatch")
    if not native.build_log_ok(d["build.txt"].decode("ascii")):
        raise ValueError("native compile/link missing")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"diagnostic BL31",652848)
    q.exact(d["bl31_disassembly.txt"],"757ac01a6cf401dc1ccc9f73b936f1199231ff4d6d03d2d0e2f30feeaf3260b4","linked listing")
    q.exact(d["readelf.txt"],"4826edd287663f87c42e689d9a7a15070cd78b1771deba0e03925c0670cbdc49","linked ELF metadata")
    q.exact(d["bl31.map"],"9191f68331d0a0c65e6b439b1a8f591319e88ddc3e85ae8e97cf4840e2378612","linked map")
    if old.code_words(elf,d["bl31_disassembly.txt"])!=10653:raise ValueError("linked opcode count")
    segs=load_segments(elf,0x1000,0,0x200000)
    ph=struct.unpack_from("<Q",elf,32)[0];size,num=struct.unpack_from("<HH",elf,54)
    fields=[struct.unpack_from("<II6Q",elf,ph+i*size) for i in range(num)]
    filesizes=[fs for typ,fl,off,va,pa,fs,ms,al in fields if typ==1]
    if tuple((a,fs,len(data),f,q.sha(data)) for (a,data,f),fs in zip(segs,filesizes))!=LOADS or \
       len(segs)!=2 or len(filesizes)!=2 or json.loads(d["load_layout.json"])!=expected_layout:
        raise ValueError("diagnostic BL31 load geometry")
    pmu=q.exact(d["accepted_diagnostic_pmufw.elf"],PMU_SHA,"accepted diagnostic PMU",882368)
    p=q.records(q.exact(d["accepted_diagnostic_pmu_original.tar.gz"],native.PMU_ARCHIVE,"diagnostic PMU original",native.PMU_BYTES))
    if len(p)!=85 or p["first_fault_pmufw.elf"]!=pmu or p["observed_pmufw.elf"]!=pmu or \
       old.code_words(pmu,p["pmufw.disassembly.txt"])!=17607:
        raise ValueError("accepted PMU provenance mismatch")
    failed=q.records(q.exact(p["original_failed_test3_physical.tar.gz"],native.fault.FAIL_SHA,
                             "failed physical Test3",native.fault.FAIL_BYTES))
    prior_raw=q.exact(failed["accepted_original_test3_pack_preflight.tar.gz"],historical.PACK_SHA,
                      "consumed original Test3 preflight",historical.PACK_BYTES)
    return d,segs,prior_raw

def previous_records(raw,rev):
    prior=q.records(q.exact(raw,historical.PACK_SHA,"consumed original Test3 preflight",historical.PACK_BYTES))
    if len(prior)!=76 or prior["owner_revision.txt"].decode().strip()!=historical.PACK_REV:
        raise ValueError("original Test3 receipt mismatch")
    historical.verify_sources(prior,rev)
    q.exact(prior["manifest.json"],historical.MANIFEST_SHA,"original Test3 manifest")
    q.exact(prior[q.RUNNER],historical.RUNNER_SHA,"original Test3 runner")
    return prior

def payloads(prior,d,segs):
    old_rows={row["name"]:dict(row) for row in json.loads(prior["manifest.json"])["payloads"]}
    rows={name:dict(row) for name,row in old_rows.items()}
    if len(rows)!=8 or set(rows)!=set(q.PAYLOAD_ADDRESSES):raise ValueError("payload set")
    data={name:q.exact(prior["payloads/"+name],row["sha256"],name,row["bytes"])
          for name,row in rows.items()}
    data["pmufw.elf"]=q.exact(d["accepted_diagnostic_pmufw.elf"],PMU_SHA,"diagnostic PMU",882368)
    rows["pmufw.elf"].update(bytes=len(data["pmufw.elf"]),sha256=PMU_SHA)
    for i,(a,v,f) in enumerate(segs):
        n="bl31_load%d.bin"%i
        data[n]=v;rows[n].update(address=a,bytes=len(v),sha256=q.sha(v))
    ranges=sorted((row["address"],row["address"]+row["bytes"]) for row in rows.values() if "address" in row)
    total=sum(z-a for a,z in ranges)
    if len(ranges)!=6 or any(z>a2 for (_,z),(a2,_) in zip(ranges,ranges[1:])):
        raise ValueError("diagnostic payload overlap")
    return old_rows,rows,data,total

def derive(prior,old_rows,rows):
    # Re-derive from the exact historical qualified runner; separately compare
    # a minimal direct transform of the accepted Test3 runner, so no unrelated
    # target-access change can enter through this new profile.
    stage=(ROOT/q.STAGE).read_bytes()
    gate=(ROOT/old.OLD_GATE).read_bytes()
    t3gate=(ROOT/old.GATE).read_bytes()
    diag=(ROOT/native.GATE).read_bytes()
    prior_qualified=q.validate_pack(prior["accepted_original_qualified_pack.tar.gz"])
    qualified_rows={row["name"]:row for row in json.loads(prior_qualified["manifest.json"])["payloads"]}
    original=old.derive_runner(prior_qualified[q.RUNNER],stage,gate,t3gate,qualified_rows,old_rows)
    if original!=prior[q.RUNNER]:raise ValueError("original runner reproduction mismatch")
    derived=native.derive_diagnostic_runner(prior_qualified[q.RUNNER],stage,gate,t3gate,diag,qualified_rows,rows)
    s=original.decode("ascii")
    for name in ("pmufw.elf","bl31_load0.bin","bl31_load1.bin"):
        a,z=old_rows[name],rows[name]
        s=old.once(s,"%s %d %s"%(name,a["bytes"],a["sha256"]),"%s %d %s"%(name,z["bytes"],z["sha256"]))
        if a.get("address")!=z.get("address"):
            s=old.once(s,"%s 0x%08x"%(name,a["address"]),"%s 0x%08x"%(name,z["address"]))
    s=old.once(s,"proc m085_run {} {",diag.decode("ascii").rstrip()+"\n\nproc m085_run {} {")
    s=old.once(s,old.TAIL,"    m085_diag_wait $uart\n    return\n")
    s=old.once(s,"# M08.5 bounded Test3 commissioning candidate, XSDB 2025.2.",
               "# M08.5 distinct Test3 diagnostic candidate, XSDB 2025.2.")
    if derived!=s.encode("ascii"):raise ValueError("diagnostic runner not minimal transform")
    return q.exact(derived,RUNNER_SHA,"reviewed diagnostic runner",23583)

def preflight(base,out):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":PROFILE,"stage":"VERIFY_SOURCES",
            "arm_enabled":False,"physical_release":False,"boot_authorized":False,
            "board_access":False,"bitstream_created":False,"xsdb_smoke_pass":False}
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            if data!=q.git_bytes(rev,name):raise ValueError("uncommitted input: "+name)
            q.write(receipt,"inputs/"+name,data)
        result["stage"]="VERIFY_NATIVE"
        raw=find_archive(base,"original_test3_diagnostic_bl31_native.tar.gz",NATIVE_SHA).read_bytes()
        d,segs,prior_raw=native_records(raw,rev)
        q.write(receipt,"reviewed_original_diagnostic_bl31_native.tar.gz",raw)
        q.write(receipt,"bl31.elf",d["bl31.elf"])
        result["stage"]="VERIFY_PRIOR"
        prior=previous_records(prior_raw,rev)
        q.write(receipt,"accepted_original_test3_pack_preflight.tar.gz",prior_raw)
        old_rows,rows,data,total=payloads(prior,d,segs)
        result["stage"]="DERIVE_RUNNER"
        derived=derive(prior,old_rows,rows)
        q.write(receipt,"original_"+q.RUNNER,prior[q.RUNNER])
        q.write(receipt,q.RUNNER,derived)
        q.syntax_check(derived,receipt)
        q.write(receipt,q.BIT,q.exact(prior[q.BIT],q.BIT_SHA,"unchanged bit",7797837))
        for name,v in data.items():q.write(receipt,"payloads/"+name,v)
        manifest={"profile":PROFILE,"owner_revision":rev,"native_owner_revision":NATIVE_REV,
            "native_receipt_sha256":NATIVE_SHA,"prior_test3_pack_sha256":historical.PACK_SHA,
            "bitstream_sha256":q.BIT_SHA,"bl31_sha256":ELF_SHA,"pmu_sha256":PMU_SHA,
            "original_runner_sha256":historical.RUNNER_SHA,"runner_sha256":RUNNER_SHA,
            "payloads":list(rows.values()),"debugger_staging_bytes":total,
            "contains_conditional_arm":True,"arm_enabled":False,"physical_release":False,
            "boot_authorized":False,"expected_axi_read_bytes":1024,"expected_axi_write_bytes":512,
            "expected_capture_bytes":66048}
        q.put_json(receipt,"manifest.json",manifest)
        result["stage"]="OFFLINE_XSDB_SMOKE"
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=historical.XSDB_PATH:
            raise ValueError("source accepted XSDB 2025.2 environment for board-off smoke")
        result["xsdb_path"]=str(Path(xsdb).resolve())
        with (receipt/"xsdb_smoke.log").open("x") as log,contextlib.redirect_stdout(log):
            if host.check_xsdb()!=0:raise ValueError("offline XSDB smoke failed")
        result.update(status=PASS,stage="COMPLETE",xsdb_smoke_pass=True,payloads=8,
                      debugger_staging_bytes=total,bitstream_sha256=q.BIT_SHA,bl31_sha256=ELF_SHA,
                      pmu_sha256=PMU_SHA,runner_sha256=RUNNER_SHA,
                      manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()))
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
    a=ap.parse_args()
    base,out=a.evidence_root.resolve(strict=True),a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith(DIR_PREFIX) or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh empty diagnostic preflight directory required")
    return preflight(base,out)

if __name__=="__main__":raise SystemExit(main())
