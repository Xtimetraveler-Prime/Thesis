#!/usr/bin/env python3
"""Recover exact reviewed native BL31 and prepare a Test3 offline package.

No Vivado, build, UART open, programming, target connection or launch
mode. XSDB smoke only (puts/flush/exit). Physical launcher not yet bound.
"""
import argparse
import contextlib
import json
from pathlib import Path
import re
import shutil
import struct

import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
import m08_m085_test3_tfa_native as native
import m08_m085_build_tfa_review as tfa
from m08_m085_volatile_boot_pack import load_segments
from m08_m085_boot_integration_review import find_archive

ROOT=q.ROOT
NATIVE_REV="64fb62a4c39c94c4c7bfb840e5005b29392648bd"
NATIVE_SHA="069fa37bd820ae2e46c035210451fecd397872527980dfbe3893740ca5addfbe"
NATIVE_BYTES=4934564
ELF_SHA="9cfba2fbdc215db96bb237192571887a3994ae0447c4862c4aacd99ffb87f700"
PMU_SHA=native.PMU_SHA
LOADS=((0x1000,57344,5,"dbf200996a69134fd38565573b8f085407e1c93d9d2ef4bd4af66a3cff8ae5d4"),
       (0xf000,77824,6,"ca91d9f6544a22ff3da0c82a37db9a286d5e659583a187b06048c0aedad3477e"))
DDR_BYTES=5427964
PROFILE="VOLATILE_JTAG_TEST3_COMMISSION"
PASS="OFFLINE_TEST3_PACK_PREFLIGHT_PASS"
GATE="scripts/m08_m085_test3_uart_gate.tcl"
OLD_GATE="scripts/m08_m085_qualified_uart_gate.tcl"
INPUTS=tuple(dict.fromkeys(native.INPUTS+q.SOURCES+(
    OLD_GATE,GATE,"scripts/m08_m085_test3_pack.py","scripts/m08_m085_test3_uart_review.py",
    "scripts/m08_m085_qualified_probe_pack.py","scripts/m08_m085_deny_uart_review.py",
    "scripts/m08_m085_startup_uart_review.py","scripts/m08_m085_commission_capture.py",
    "scripts/m08_m085_inference_capture.py","scripts/m08_paged_m06_lif_fixture.py",
    "scripts/m08_d3d2c_m06_vectors.py","scripts/m08_d3d2d_event_vectors.py",
    "scripts/m06_g3_3_m02_m03_owner_vectors.py","scripts/m06_generate_paged_lif16_vectors.py",
    "src/neuromorphic_accelerator_v1/m02_types.py",
    "src/neuromorphic_accelerator_v1/m02_dense_reference.py",
    "src/neuromorphic_accelerator_v1/m02_event_reference.py",
    "src/neuromorphic_accelerator_v1/m03_sparse_reference.py",
    "tests/test_m08_m085_test3_pack.py")))

def once(s,a,z):
    if s.count(a)!=1:raise ValueError("runner anchor mismatch: "+repr(a))
    return s.replace(a,z,1)

def code_words(elf,listing):
    """Compare listed machine words to file-backed executable PT_LOADs."""
    if elf[:4]!=b"\x7fELF" or elf[5]!=1:raise ValueError("unexpected ELF encoding")
    if elf[4]==2:
        ph=struct.unpack_from("<Q",elf,32)[0];size,num=struct.unpack_from("<HH",elf,54)
        fields=[struct.unpack_from("<II6Q",elf,ph+i*size) for i in range(num)]
        ranges=[(va,va+fs,off) for typ,fl,off,va,pa,fs,ms,al in fields if typ==1 and fl&1]
    elif elf[4]==1:
        ph=struct.unpack_from("<I",elf,28)[0];size,num=struct.unpack_from("<HH",elf,42)
        fields=[struct.unpack_from("<8I",elf,ph+i*size) for i in range(num)]
        ranges=[(va,va+fs,off) for typ,off,va,pa,fs,ms,fl,al in fields if typ==1 and fl&1]
    else:raise ValueError("unexpected ELF class")
    seen=set()
    for m in re.finditer(r"(?m)^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+",listing.decode("ascii")):
        addr,word=int(m[1],16),int(m[2],16)
        for a,z,off in ranges:
            if a<=addr<=z-4:
                if addr in seen or struct.unpack_from("<I",elf,off+addr-a)[0]!=word:
                    raise ValueError("disassembly word mismatch: "+hex(addr))
                seen.add(addr)
                break
    return len(seen)

def native_records(raw,rev):
    q.exact(raw,NATIVE_SHA,"reviewed original Test3 native archive",NATIVE_BYTES)
    d=q.records(raw)
    expected={"status":"INCOMPLETE","profile":native.PROFILE,"arm_enabled":False,
              "physical_release":False,"boot_authorized":False,"pmu_rebuilt":False,
              "bitstream_created":False,"bl31_built":False,
              "error":"missing linked Test3 symbol: custom_smc_handler"}
    if len(d)!=75 or json.loads(d["result.json"])!=expected or d["owner_revision.txt"].decode().strip()!=NATIVE_REV:
        raise ValueError("not reviewed native post-link false negative")
    names={k.removeprefix("inputs/") for k in d if k.startswith("inputs/")}
    if names!=set(native.INPUTS) or len(names)!=31:raise ValueError("native source set")
    for name in names:
        data=d["inputs/"+name]
        if data!=q.git_bytes(NATIVE_REV,name) or data!=q.git_bytes(rev,name) or data!=(ROOT/name).read_bytes():
            raise ValueError("native source drift: "+name)
    for name,pin in {**tfa.PINS,**native.EXTRA_PINS,
            native.PLATFORM:"bf6ed58bba5115b3e9544bba90314276c7f6034f"}.items():
        if tfa.blob(d["upstream/"+name])!=pin:raise ValueError("vendor pin mismatch: "+name)
    old=q.records(q.exact(d["accepted_qualified_tfa.tar.gz"],native.OLD_TFA,"prior qualified TF-A"))
    for name in (tfa.SIP,tfa.STD,tfa.SETUP,native.PLATFORM):
        if d["patched/"+name]!=old["patched/"+name]:
            raise ValueError("prior TF-A patch changed: "+name)
    if d["test3_custom_svc.c"]!=native.service_source(old["probe_custom_svc.c"]) or \
       d["patched/"+native.IPI]!=native.patch_ipi(d["upstream/"+native.IPI]):
        raise ValueError("native service or IPI patch drift")
    log=d["build.txt"].decode()
    if (not log.endswith("exit=0\n") or "bl31.bin successfully" not in log or
        not re.search(r"(?m)^\s*LD\s+.*bl31/bl31\.elf$",log) or
        "CC      plat/xilinx/zynqmp/m085_research/m085_custom_svc.c" not in log or
        "CC      plat/xilinx/common/pm_service/pm_ipi.c" not in log):
        raise ValueError("native build did not link reviewed sources")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"reviewed BL31",649088)
    pmu=q.exact(d["accepted_test3_pmufw.elf"],PMU_SHA,"reviewed PMU",876036)
    prior=q.records(q.exact(d["accepted_pmu_original.tar.gz"],native.PMU_ARCHIVE,"reviewed PMU archive",native.PMU_BYTES))
    if prior["test3_pmufw.elf"]!=pmu:raise ValueError("embedded PMU differs")
    q.exact(d["bl31_disassembly.txt"],"e5861b20f455bbfe8c851b69f968d50e16274a037055633e2bf27fe2e8ae72a7","linked AArch64 disassembly")
    q.exact(d["pmu_disassembly.txt"],"e96b7203e9206e78afa5001937aa5719696ef7ef79427966bd45949dcbf99c09","linked MicroBlaze disassembly")
    if code_words(elf,d["bl31_disassembly.txt"])!=10416 or code_words(pmu,d["pmu_disassembly.txt"])!=17306:
        raise ValueError("linked opcode count mismatch")
    symbols=d["readelf.txt"].decode()
    for n in ("sip_svc_smc_handler","bl31_main","m085_test3_exchange_fixed","t3_command","m085_provider_lock"):
        if not re.search(r"(?m)\b"+n+r"\s*$",symbols):raise ValueError("reviewed linked function missing: "+n)
    segs=load_segments(elf,0x1000,0,0x200000)
    if tuple((a,len(data),f,q.sha(data)) for a,data,f in segs)!=LOADS:
        raise ValueError("reviewed BL31 LOAD layout mismatch")
    expected_layout=[{"name":"bl31_load%d.bin"%i,"address":a,"bytes":n,"flags":f,"sha256":d}
                     for i,(a,n,f,d) in enumerate(LOADS)]
    if json.loads(d["load_layout.json"])!=expected_layout:raise ValueError("native layout receipt drift")
    return d,segs

def boot_gate(old):
    s=old.decode("ascii")
    s=once(s,"|M085_CAPTURE_(BEGIN|END)|","|M085_CAPTURE_UNAVAILABLE|")
    s=once(s,"foreach marker {M085_RESEARCH_INIT M085_CAPTURE_UNAVAILABLE M085_INIT_IDLE_NO_COMMANDS}",
             "foreach marker {M085_RESEARCH_INIT M085_INIT_IDLE_NO_COMMANDS}")
    s=once(s,"} M085_RESEARCH_INIT M085_CAPTURE_UNAVAILABLE M085_INIT_IDLE_NO_COMMANDS} {",
             "} M085_RESEARCH_INIT M085_INIT_IDLE_NO_COMMANDS} {")
    return s

TAIL=r"""    set end [expr {[clock milliseconds]+90000}]
    while {[clock milliseconds] < $end} {
        set text [m085_uart $uart]
        if {[regexp -nocase {kernel panic|unhandled exception|M085_CAPTURE_UNAVAILABLE|M085_SYSFS_MOUNT_FAILED|M085_CSR_PROBE [A-Z0-9_]+ FAILED|M085_STARTUP_QUALIFY FAILED|M085_TEST3 .*FAILED|PANIC in EL3|Unhandled SError|M085 capture export failed} $text]} {
            error "Test3 UART fault; power off without retry"
        }
        if {[string first {M085_INIT_IDLE_NO_COMMANDS} $text] >= 0} {
            m085_test3_accept $text
            m085_log "Test3 bounded capture and idle observed; offline numerical and provenance review required"
            return
        }
        after 250
    }
    error "Test3 capture/idle not observed before host timeout"
"""

def derive_runner(raw,stage,old_gate,new_gate,old_rows,new_rows):
    s=q.derive(raw,stage).decode("ascii")
    for name in ("pmufw.elf","bl31_load0.bin","bl31_load1.bin"):
        a,z=old_rows[name],new_rows[name]
        s=once(s,"%s %d %s"%(name,a["bytes"],a["sha256"]),
                 "%s %d %s"%(name,z["bytes"],z["sha256"]))
        if a.get("address")!=z.get("address"):
            s=once(s,"%s 0x%08x"%(name,a["address"]),"%s 0x%08x"%(name,z["address"]))
    s=once(s,old_gate.decode("ascii").rstrip(),boot_gate(old_gate).rstrip())
    s=once(s,"proc m085_run {} {",new_gate.decode("ascii").rstrip()+"\n\nproc m085_run {} {")
    start="    set end [expr {[clock milliseconds]+90000}]\n"
    end='    error "Linux idle markers not observed before host timeout"\n'
    if s.count(start)!=1 or s.count(end)!=1 or s.index(start)>s.index(end):
        raise ValueError("old UART tail anchor mismatch")
    s=s[:s.index(start)]+TAIL+s[s.index(end)+len(end):]
    s=once(s,"# M08.5 first volatile deny-only diagnostic, XSDB 2025.2.",
             "# M08.5 bounded Test3 commissioning candidate, XSDB 2025.2.")
    s=once(s,"# No stock flash writes, no PL CSR access, no inference authorization.",
             "# No stock flash writes, no debugger PL CSR access, no post-release target writes.")
    if any(old_rows[n]["sha256"] in s for n in ("pmufw.elf","bl31_load0.bin","bl31_load1.bin")):
        raise ValueError("stale changed payload hash")
    if s.count("mwr -bypass-cache-sync 0xfffe9e80 0x4d303835")!=1:
        raise ValueError("single FSBL release changed")
    return s.encode("ascii")

def make_payloads(prior,d,segs):
    old=json.loads(prior["manifest.json"])
    rows={x["name"]:dict(x) for x in old["payloads"]}
    payloads={name:prior["payloads/"+name] for name in rows}
    old_rows={n:dict(v) for n,v in rows.items()}
    payloads["pmufw.elf"]=d["accepted_test3_pmufw.elf"]
    rows["pmufw.elf"].update(bytes=len(payloads["pmufw.elf"]),sha256=q.sha(payloads["pmufw.elf"]))
    for i,(addr,data,flags) in enumerate(segs):
        n="bl31_load%d.bin"%i;payloads[n]=data
        rows[n].update(address=addr,bytes=len(data),sha256=q.sha(data))
    ranges=sorted((x["address"],x["address"]+x["bytes"]) for x in rows.values() if "address" in x)
    if len(rows)!=8 or len(ranges)!=6 or sum(z-a for a,z in ranges)!=DDR_BYTES or \
       any(z>a2 for (_,z),(a2,_) in zip(ranges,ranges[1:])):
        raise ValueError("Test3 payload geometry")
    return old_rows,rows,payloads

def pack(base,out):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":PROFILE,"stage":"VERIFY_SOURCES",
            "arm_enabled":False,"physical_release":False,"boot_authorized":False,
            "board_access":False,"bitstream_created":False,"xsdb_smoke_pass":False}
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            if data!=q.git_bytes(rev,name):raise ValueError("uncommitted source: "+name)
            q.write(receipt,"inputs/"+name,data)
        result["stage"]="RECOVER_NATIVE"
        raw=find_archive(base,"original_test3_tfa_native.tar.gz",NATIVE_SHA).read_bytes()
        d,segs=native_records(raw,rev)
        q.write(receipt,"reviewed_original_test3_tfa_native.tar.gz",raw)
        q.write(receipt,"bl31.elf",d["bl31.elf"])
        result["stage"]="VERIFY_PRIOR_PACK"
        prior_raw=find_archive(base,"original_qualified_probe_pack.tar.gz",q.PACK_SHA).read_bytes()
        prior=q.validate_pack(prior_raw)
        q.verify_sources(prior,rev)
        q.write(receipt,"accepted_original_qualified_pack.tar.gz",prior_raw)
        old_rows,rows,payloads=make_payloads(prior,d,segs)
        result["stage"]="DERIVE_RUNNER"
        derived=derive_runner(prior[q.RUNNER],(ROOT/q.STAGE).read_bytes(),
                    (ROOT/OLD_GATE).read_bytes(),(ROOT/GATE).read_bytes(),old_rows,rows)
        q.write(receipt,"original_"+q.RUNNER,prior[q.RUNNER])
        q.write(receipt,q.RUNNER,derived)
        q.syntax_check(derived,receipt)
        q.write(receipt,q.BIT,prior[q.BIT])
        for name,data in payloads.items():q.write(receipt,"payloads/"+name,data)
        manifest={"profile":PROFILE,"owner_revision":rev,"native_owner_revision":NATIVE_REV,
            "native_receipt_sha256":NATIVE_SHA,"prior_qualified_pack_sha256":q.PACK_SHA,
            "bitstream_sha256":q.BIT_SHA,"bl31_sha256":ELF_SHA,"pmu_sha256":PMU_SHA,
            "original_runner_sha256":q.RUNNER_SHA,"runner_sha256":q.sha(derived),
            "payloads":list(rows.values()),"debugger_staging_bytes":DDR_BYTES,
            "contains_conditional_arm":True,"arm_enabled":False,"physical_release":False,
            "boot_authorized":False,"expected_axi_read_bytes":1024,"expected_axi_write_bytes":512,
            "expected_capture_bytes":66048}
        q.put_json(receipt,"manifest.json",manifest)
        result["stage"]="OFFLINE_XSDB_SMOKE"
        xsdb=shutil.which("xsdb")
        if not xsdb:raise ValueError("source Vivado settings for offline XSDB smoke")
        result["xsdb_path"]=str(Path(xsdb).resolve())
        with (receipt/"xsdb_smoke.log").open("x") as log,contextlib.redirect_stdout(log):
            if host.check_xsdb()!=0:raise ValueError("offline XSDB smoke failed")
        result.update(status=PASS,stage="COMPLETE",xsdb_smoke_pass=True,
                      recovered_bl31=True,payloads=8,debugger_staging_bytes=DDR_BYTES,
                      bitstream_sha256=q.BIT_SHA,bl31_sha256=ELF_SHA,pmu_sha256=PMU_SHA,
                      runner_sha256=q.sha(derived),manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(receipt,"result.json",result)
        q.seal(out,"original_test3_pack_preflight.tar.gz")
    print(json.dumps(result,indent=2))
    print(out/"original_test3_pack_preflight.tar.gz")
    return 0 if result["status"]==PASS else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    base,out=a.evidence_root.resolve(strict=True),a.out.resolve(strict=True)
    if (out.parent!=base or not out.name.startswith("m08_m085_test3_pack_preflight_") or
        not out.is_dir() or any(out.iterdir())):ap.error("fresh empty Test3 evidence directory required")
    return pack(base,out)

if __name__=="__main__":raise SystemExit(main())
