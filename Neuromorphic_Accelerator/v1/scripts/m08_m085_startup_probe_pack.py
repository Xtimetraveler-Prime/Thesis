#!/usr/bin/env python3
"""Exact accepted startup route -> offline diagnostic bit + new BL31 pack.
No board, reset, ARM, synthesis, route or flash operations.
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile

from m08_m085_boot_integration_review import ROOT, find_archive, read_archive, sha
from m08_m085_boot_firmware_review import write
from m08_m085_volatile_fsbl_review import snapshot_inputs
from m08_m085_volatile_boot_pack import current_receipt, load_segments
from m08_m085_diagnostic_export import EXPECTED, parse_bit
from m08_m085_csr_probe_pack import exact
from m08_m085_native_route_review import SOURCES
import m08_m085_build_tfa_review as tfa

ROUTE=("original_native_route_review.tar.gz","aa23ad3a5da9a9457fde0c7192616c5a47dbe1701357f5e6d09ae056a045b89f")
ROUTE_REV="13862f7120f8e9174966183b998a9401bb8bf89d"
DCP_REL="project/m085_native_route.runs/impl_1/m085_native_route_wrapper_routed.dcp"
DCP_SHA="e53d2d15ae1649f147c0acf70fbc5fc05921e240ca08d8426e13275d63dfb757"
DCP_BYTES=8687628
PS_SHA="81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a"
PRIOR=("original_csr_probe_pack.tar.gz","3409566fa4974415697108c2b3d90cb49880d9bf9860155d108c8811274317ef")
PRIOR_RUNNER="309376e9a7c4051ba7db48e73a8d91ca36f6cb1aedf371491ccf5e117b25d7aa"
PRIOR_BIT="74305e6965a49ecfa35b133144290eca570f06ff20d8b5be5a0208f2b22d00d1"
PRIOR_BL31="67b9b7fb313f667b5451965c40b1ff5538935182b2325704d6abf2d8ffa717ff"
DT_SHA="30f10b361fc5c5dba435fdeccad55e62f41cead38ea6ce2ce4c1fbfe97280fc3"
TCL="scripts/m08_m085_export_diagnostic_bitstream.tcl"
INPUTS=("scripts/m08_m085_startup_probe_pack.py",TCL,
        "scripts/m08_m085_boot_integration_review.py","scripts/m08_m085_boot_firmware_review.py",
        "scripts/m08_m085_volatile_fsbl_review.py","scripts/m08_m085_volatile_boot_pack.py",
        "scripts/m08_m085_diagnostic_export.py","scripts/m08_m085_csr_probe_pack.py",
        "scripts/m08_m085_native_route_review.py","scripts/m08_m085_native_boot_review.py",
        "scripts/m08_m085_build_tfa_review.py","scripts/m08_m085_startup_uart_review.py",
        "scripts/m08_m085_deny_uart_review.py","tests/test_m08_m085_startup_probe_pack.py",
        "firmware/tfa2025_2/m085_csr_probe.h","firmware/tfa2025_2/m085_csr_probe_svc.c")

def check_bytes(data,size,digest,label):
    if len(data)!=size or sha(data)!=digest:raise ValueError("identity mismatch: "+label)

def route_checkpoint(base,rev):
    path=find_archive(base,*ROUTE)
    records=read_archive(path,ROUTE[1])
    if records["receipt/owner_revision.txt"].decode().strip()!=ROUTE_REV:
        raise ValueError("route revision mismatch")
    result=json.loads(records["receipt/result.json"])
    if (result.get("status")!="DIRECT_ROUTE_DIAGNOSTIC_COMPLETE" or
        result.get("profile")!="CONSOLE_FIXED_FAN" or
        any(result.get(k) is not False for k in ("physical_release","arm_authorized","bitstream_created"))):
        raise ValueError("route not accepted diagnostic profile")
    if json.loads(records["receipt/routed_checkpoints.json"])!=[
        {"path":DCP_REL,"bytes":DCP_BYTES,"sha256":DCP_SHA}]:
        raise ValueError("checkpoint ledger mismatch")
    ps=[v for k,v in records.items() if k.endswith("/psu_init.c")]
    if len(ps)!=1 or sha(ps[0])!=PS_SHA:raise ValueError("PS init changed")
    for name in SOURCES:
        data=records["receipt/inputs/"+name]
        for revision in (ROUTE_REV,rev):
            if data!=subprocess.check_output(["git","show",revision+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT):
                raise ValueError("routed RTL differs: "+name)
    dcp=path.parent/DCP_REL
    if dcp.is_symlink() or not dcp.is_file() or not dcp.resolve().is_relative_to(path.parent.resolve()):
        raise ValueError("retained DCP absent or unsafe")
    check_bytes(dcp.read_bytes(),DCP_BYTES,DCP_SHA,"retained DCP")
    return dcp

def export_tcl(source):
    return exact(source,
        "{# of routable nets} 19583 {# of fully routed nets} 19583",
        "{# of routable nets} 19625 {# of fully routed nets} 19625")

def export_bit(out,receipt,dcp):
    copy=out/"accepted_routed.dcp"
    shutil.copyfile(dcp,copy)
    check_bytes(copy.read_bytes(),DCP_BYTES,DCP_SHA,"checkpoint copy")
    source=export_tcl((receipt/"inputs"/TCL).read_text())
    write(receipt,"startup_export.tcl",source.encode())
    vivado=shutil.which("vivado")
    if not vivado:raise ValueError("source Vivado 2025.2 settings")
    cmd=[vivado,"-mode","batch","-source",str(receipt/"startup_export.tcl"),
         "-log",str(out/"vivado.log"),"-journal",str(out/"vivado.jou"),
         "-tclargs",str(copy),str(receipt)]
    with (receipt/"vivado_stdout.txt").open("xb") as log:
        log.write((json.dumps(cmd)+"\n").encode());log.flush()
        rc=subprocess.run(cmd,cwd=out,stdout=log,stderr=subprocess.STDOUT,check=False).returncode
        log.write(f"\nexit={rc}\n".encode())
    if rc or "M085_OFFLINE_DIAGNOSTIC_BITSTREAM_EXPORTED" not in (receipt/"vivado_stdout.txt").read_text(errors="replace"):
        raise ValueError("native export incomplete")
    for p in (copy,dcp):check_bytes(p.read_bytes(),DCP_BYTES,DCP_SHA,"checkpoint after export")
    checks=dict(l.split("=",1) for l in (receipt/"export_checks.txt").read_text().splitlines())
    if (checks.get("fan")!="GND_OBUF_A12" or checks.get("physical_release")!="NO" or
        checks.get("arm_enabled")!="NO" or checks.get("part","").lower()!="xck26-sfvc784-2lv-c" or
        float(checks["pl0_period_ns"])!=10 or float(checks["max_slack_ns"])<0 or float(checks["min_slack_ns"])<0):
        raise ValueError("native export checks mismatch")
    for name in ("export_drc.rpt","export_methodology.rpt"):
        if not re.search(r"Checks found:\s*0\s*$",(receipt/name).read_text(),re.M):
            raise ValueError("native report not clean")
    bit=(receipt/"m085_deny_diagnostic.bit").read_bytes()
    parse_bit(bit)
    if sha(bit)==PRIOR_BIT:raise ValueError("historical bit cannot supply startup CSR")
    return bit

def prior_payloads(records):
    m=json.loads(records["receipt/manifest.json"])
    result=json.loads(records["receipt/result.json"])
    if (result.get("status")!="PHYSICAL_CSR_PROBE_PACK_PASS" or
        m.get("profile")!="VOLATILE_JTAG_CSR_PROBE" or
        m.get("arm_enabled") is not False or m.get("physical_release") is not False or
        m.get("bitstream_sha256")!=PRIOR_BIT or m.get("runner_sha256")!=PRIOR_RUNNER):
        raise ValueError("historical pack identity/profile mismatch")
    rows=m["payloads"]
    if len(rows)!=8 or {r["name"] for r in rows}!=set(EXPECTED):
        raise ValueError("historical payload set mismatch")
    payloads={};addresses={}
    for row in rows:
        name=row["name"];data=records["receipt/payloads/"+name]
        check_bytes(data,row["bytes"],row["sha256"],name)
        addr,size,digest=EXPECTED[name]
        if row.get("address")!=addr:raise ValueError("historical address changed")
        if name=="linux.dtb":check_bytes(data,46472,DT_SHA,name)
        elif not name.startswith("bl31_"):check_bytes(data,size,digest,name)
        payloads[name]=data;addresses[name]=addr
    if sha(records["receipt/bl31.elf"])!=PRIOR_BL31:raise ValueError("historical ELF mismatch")
    for i,(addr,data,flags) in enumerate(load_segments(records["receipt/bl31.elf"],0x1000,0x1000,0x200000)):
        if payloads[f"bl31_load{i}.bin"]!=data or addresses[f"bl31_load{i}.bin"]!=addr:
            raise ValueError("historical LOAD mismatch")
    return payloads,addresses

def update_runner(source,old_payloads,new_payloads,old_addresses,new_addresses,bit):
    if sha(source.encode())!=PRIOR_RUNNER:raise ValueError("wrong historical runner")
    if sha(bit)==PRIOR_BIT:raise ValueError("historical bit refused")
    source=exact(source,f"m085_check_file $bit 7797837 {PRIOR_BIT}",
                 f"m085_check_file $bit {len(bit)} {sha(bit)}")
    for name in ("bl31_load0.bin","bl31_load1.bin"):
        old=old_payloads[name];new=new_payloads[name]
        source=exact(source,f"{name} {len(old)} {sha(old)}",f"{name} {len(new)} {sha(new)}")
        source=exact(source,f"{name} 0x{old_addresses[name]:08x}",f"{name} 0x{new_addresses[name]:08x}")
    source=exact(source,"M085_CSR_PROBE [A-Z_]+ FAILED",
                 "M085_CSR_PROBE [A-Z0-9_]+ FAILED|PANIC in EL3|Unhandled SError")
    # Require two exact read-only readiness values, in addition to the
    # existing explicit phase PASS markers. Full ordering is offline checked.
    anchor='            foreach marker {{M085_CSR_PROBE EL3_BOOT PASS'
    source=exact(source,anchor,
        '            if {[regexp -all {M085_CSR_READ_VALUE a40010f0 4d08c000} $text] != 2} {error "Missing or repeated startup readiness values"}\n'+anchor)
    return source

def new_bl31(base,path,rev):
    tf,digest=current_receipt(base,path,rev,tfa.INPUTS)
    r=json.loads(tf["receipt/result.json"])
    if (r.get("status")!="BUILD_ONLY_PASS" or r.get("profile")!="VOLATILE_JTAG_CSR_PROBE" or
        r.get("arm_enabled") is not False or r.get("physical_release") is not False or
        not tf["receipt/build.txt"].endswith(b"exit=0\n")):
        raise ValueError("new probe build incomplete")
    for name,pin in tfa.PINS.items():
        if tfa.blob(tf["receipt/upstream/"+name])!=pin:raise ValueError("upstream pin "+name)
    platform="plat/xilinx/zynqmp/include/platform_def.h"
    if tfa.blob(tf["receipt/upstream/"+platform])!="bf6ed58bba5115b3e9544bba90314276c7f6034f":
        raise ValueError("platform pin")
    expected=b"#define M085_CSR_PROBE 1\n"+tf["receipt/inputs/firmware/tfa2025_2/m085_csr_probe_svc.c"]
    if tf["receipt/probe_custom_svc.c"]!=expected:raise ValueError("probe source mismatch")
    elf=tf["receipt/bl31.elf"]
    if sha(elf)==PRIOR_BL31:raise ValueError("historical probe firmware refused")
    for token in (b"M085_CSR_PROBE %s PASS",b"EL3_BOOT",b"LINUX_CLAIM"):
        if token not in elf:raise ValueError("linked marker absent")
    segments=load_segments(elf,0x1000,0x1000,0x200000)
    if len(segments)!=2 or [x[2] for x in segments]!=[5,6]:
        raise ValueError("unexpected BL31 segment layout")
    return elf,segments,digest

def pack(base,out,tfa_path):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","arm_enabled":False,"physical_release":False,
            "boot_authorized":False,"bitstream_created":False}
    try:
        rev=snapshot_inputs(receipt,INPUTS)
        dcp=route_checkpoint(base,rev)
        prior=read_archive(find_archive(base,*PRIOR),PRIOR[1])
        old,old_addresses=prior_payloads(prior)
        elf,segments,tf_digest=new_bl31(base,tfa_path,rev)
        bit=export_bit(out,receipt,dcp)
        payloads=dict(old);addresses=dict(old_addresses)
        for i,(addr,data,flags) in enumerate(segments):
            name=f"bl31_load{i}.bin";payloads[name]=data;addresses[name]=addr
        runner=update_runner(prior["receipt/m085_physical_csr_probe.tcl"].decode(),
                            old,payloads,old_addresses,addresses,bit)
        write(receipt,"m085_physical_csr_probe.tcl",runner.encode())
        write(receipt,"bl31.elf",elf)
        rows=[]
        for name,data in payloads.items():
            write(receipt,"payloads/"+name,data)
            row={"name":name,"bytes":len(data),"sha256":sha(data)}
            if addresses[name] is not None:row["address"]=addresses[name]
            rows.append(row)
        manifest={"profile":"VOLATILE_JTAG_STARTUP_DIAGNOSTIC","owner_revision":rev,
                  "route_receipt_sha256":ROUTE[1],"checkpoint_sha256":DCP_SHA,
                  "prior_probe_pack_sha256":PRIOR[1],"tfa_receipt_sha256":tf_digest,
                  "bitstream_sha256":sha(bit),"bitstream_bytes":len(bit),"bitstream_header":parse_bit(bit),
                  "payloads":rows,"runner_sha256":sha(runner.encode()),
                  "arm_enabled":False,"physical_release":False,"boot_authorized":False}
        write(receipt,"manifest.json",(json.dumps(manifest,indent=2)+"\n").encode())
        result.update(status="OFFLINE_STARTUP_PROBE_PACK_PASS",payloads=len(rows),
                      bitstream_sha256=sha(bit),bl31_sha256=sha(elf))
    except Exception as exc:result["error"]=str(exc)
    finally:
        for name in ("vivado.log","vivado.jou"):
            p=out/name
            if p.is_file():shutil.copyfile(p,receipt/name)
        result["bitstream_created"]=(receipt/"m085_deny_diagnostic.bit").is_file()
        write(receipt,"result.json",(json.dumps(result,indent=2)+"\n").encode())
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix() for p in sorted(receipt.rglob("*")) if p.is_file()]
        write(receipt,"SHA256SUMS",("\n".join(rows)+"\n").encode())
        with tarfile.open(out/"original_startup_probe_pack.tar.gz","x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    return 0 if result["status"]=="OFFLINE_STARTUP_PROBE_PACK_PASS" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("evidence-root","out","tfa-receipt"):ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args();base=a.evidence_root.resolve(strict=True);out=a.out.resolve(strict=True)
    if out.parent!=base or any(out.iterdir()):ap.error("fresh evidence directory required")
    return pack(base,out,a.tfa_receipt)

if __name__=="__main__":raise SystemExit(main())
