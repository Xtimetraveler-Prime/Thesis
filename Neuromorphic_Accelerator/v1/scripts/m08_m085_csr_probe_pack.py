#!/usr/bin/env python3
"""Build a read-only probe bundle from the actual accepted physical boot.
Only BL31 and the owner node's status property change. No device access.
"""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile

from m08_m085_boot_integration_review import find_archive, read_archive, sha
from m08_m085_boot_firmware_review import write
from m08_m085_volatile_fsbl_review import snapshot_inputs
from m08_m085_volatile_boot_pack import current_receipt,load_segments
from m08_m085_protected_dtb_review import parse
import m08_m085_build_tfa_review as tfa
from m08_m085_diagnostic_export import EXPECTED, parse_bit

EXPORT=("original_diagnostic_export.tar.gz","6cd25f29d36df3ec19f9829671733db71b87415c8b353790751d4a3a9f269624")
PHYSICAL_SHA="64e1ee56947f34b3daeeafd3f6a83f2dbd0d734926aee11ee91b4a6f65c78db6"
RUNNER_SHA="8a6ee5a7d78cd3dfe6324f44a88046f95590dc87d26c085aea22773606763e8a"
BIT_SHA="74305e6965a49ecfa35b133144290eca570f06ff20d8b5be5a0208f2b22d00d1"
OWNER="/axi/m085@a4000000"
INPUTS=("scripts/m08_m085_csr_probe_pack.py","scripts/m08_m085_build_tfa_review.py",
        "scripts/m08_m085_volatile_boot_pack.py","scripts/m08_m085_volatile_fsbl_review.py",
        "scripts/m08_m085_boot_integration_review.py","scripts/m08_m085_boot_firmware_review.py",
        "scripts/m08_m085_protected_dtb_review.py","scripts/m08_m085_diagnostic_export.py",
        "firmware/tfa2025_2/m085_csr_probe.h","firmware/tfa2025_2/m085_csr_probe_svc.c",
        "tests/test_m08_m085_csr_probe.py")

def physical_runner(path):
    if sha(path.read_bytes())!=PHYSICAL_SHA:raise ValueError("not the accepted physical archive")
    with tarfile.open(path,"r:gz") as ar:
        names=set();runner=None
        for m in ar:
            p=PurePosixPath(m.name)
            if m.name in names or p.is_absolute() or ".." in p.parts or not (m.isfile() or m.isdir()):
                raise ValueError("unsafe physical archive")
            names.add(m.name)
            if m.isfile() and p.name=="m085_physical_boot_v2.tcl":
                if runner is not None:raise ValueError("duplicate runner")
                runner=ar.extractfile(m).read()
    if runner is None or sha(runner)!=RUNNER_SHA:raise ValueError("physical runner mismatch")
    return runner.decode()

def exact(s,a,b):
    if s.count(a)!=1:raise ValueError("unexpected runner anchor "+a)
    return s.replace(a,b,1)

def patch_runner(s,payloads,addresses):
    if sha(s.encode())!=RUNNER_SHA:raise ValueError("wrong original runner")
    for name in ("bl31_load0.bin","bl31_load1.bin","linux.dtb"):
        old_addr,old_size,old_hash=EXPECTED[name]
        data=payloads[name]
        s=exact(s,f"{name} {old_size} {old_hash}",f"{name} {len(data)} {sha(data)}")
        s=exact(s,f"{name} 0x{old_addr:08x}",f"{name} 0x{addresses[name]:08x}")
    s=exact(s,"Linux deny-only idle markers observed; offline transcript review still required",
            "Linux CSR probe and idle markers observed; offline transcript review still required")
    s=exact(s,'if {[string first {M085_INIT_IDLE_NO_COMMANDS} $text] >= 0 && [string first {M085_CAPTURE_UNAVAILABLE} $text] >= 0} {',
            '''if {[string first {M085_INIT_IDLE_NO_COMMANDS} $text] >= 0 && [string first {M085_CAPTURE_UNAVAILABLE} $text] >= 0} {
            foreach marker {{M085_CSR_PROBE EL3_BOOT PASS status=00000040; ARM disabled} {M085_CSR_PROBE LINUX_CLAIM PASS status=00000040; ARM disabled}} {
                if {[string first $marker $text] < 0} {error "Missing physical CSR probe: $marker"}
            }''')
    s=exact(s,"kernel panic|unhandled exception|M085_CAPTURE_BEGIN|M085_SYSFS_MOUNT_FAILED",
            "kernel panic|unhandled exception|M085_CAPTURE_BEGIN|M085_SYSFS_MOUNT_FAILED|M085_CSR_PROBE [A-Z0-9_]+ FAILED|PANIC in EL3|Unhandled SError")
    return s

def probe_dtb(original,path):
    nodes,res,cpu=parse(original)
    if nodes[OWNER].get("status")!=b"disabled\0" or nodes[OWNER].get("compatible")!=b"thesis,m08-m085-powered-owner\0":
        raise ValueError("unexpected accepted owner")
    nodes[OWNER]["status"]=b"okay\0"
    path.write_bytes(original)
    subprocess.run(["fdtput","-t","s",str(path),OWNER,"status","okay"],check=True,capture_output=True)
    data=path.read_bytes()
    if parse(data)!=(nodes,res,cpu) or len(data)>0x200000:
        raise ValueError("DTB changed beyond owner status")
    return data

def pack(base,out,tfa_path,physical_path):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","arm_enabled":False,"physical_release":False}
    try:
        rev=snapshot_inputs(receipt,INPUTS)
        old=read_archive(find_archive(base,*EXPORT),EXPORT[1])
        bit=old["receipt/m085_deny_diagnostic.bit"]
        # This accepted historical bit predates STARTUP_DIAG. Never
        # pair the new probe firmware with it or repeat the failed test.
        # A reviewed new route/export must replace the old artifact binding.
        if BIT_SHA=="74305e6965a49ecfa35b133144290eca570f06ff20d8b5be5a0208f2b22d00d1":
            raise ValueError("historical bit lacks startup diagnostic; new reviewed route/export required")
        if sha(bit)!=BIT_SHA or len(bit)!=7797837:raise ValueError("bitstream identity")
        parse_bit(bit)
        payloads={}
        addresses={}
        for name,(addr,size,digest) in EXPECTED.items():
            b=old["receipt/payloads/"+name]
            if len(b)!=size or sha(b)!=digest:raise ValueError("accepted payload mismatch "+name)
            payloads[name]=b
            addresses[name]=addr
        tf,tf_digest=current_receipt(base,tfa_path,rev,tfa.INPUTS)
        r=json.loads(tf["receipt/result.json"])
        if r.get("status")!="BUILD_ONLY_PASS" or r.get("profile")!="VOLATILE_JTAG_CSR_PROBE" or not tf["receipt/build.txt"].endswith(b"exit=0\n"):
            raise ValueError("probe native build incomplete")
        for path,digest in tfa.PINS.items():
            if tfa.blob(tf["receipt/upstream/"+path])!=digest:raise ValueError("upstream pin "+path)
        platform="plat/xilinx/zynqmp/include/platform_def.h"
        if tfa.blob(tf["receipt/upstream/"+platform])!="bf6ed58bba5115b3e9544bba90314276c7f6034f":
            raise ValueError("platform pin")
        expected=b"#define M085_CSR_PROBE 1\n"+tf["receipt/inputs/firmware/tfa2025_2/m085_csr_probe_svc.c"]
        if tf["receipt/probe_custom_svc.c"]!=expected:raise ValueError("probe source mismatch")
        elf=tf["receipt/bl31.elf"]
        for token in (b"M085_CSR_PROBE %s PASS",b"EL3_BOOT",b"LINUX_CLAIM"):
            if token not in elf:raise ValueError("linked probe marker absent")
        segments=load_segments(elf,0x1000,0x1000,0x200000)
        if len(segments)!=2 or [x[2] for x in segments]!=[5,6]:raise ValueError("unexpected BL31 segment layout")
        for i,(addr,b,flags) in enumerate(segments):
            name=f"bl31_load{i}.bin";payloads[name]=b;addresses[name]=addr
        write(receipt,"original_linux.dtb",payloads["linux.dtb"])
        payloads["linux.dtb"]=probe_dtb(payloads["linux.dtb"],receipt/"probe_linux.dtb")
        runner=patch_runner(physical_runner(physical_path),payloads,addresses)
        write(receipt,"m085_physical_csr_probe.tcl",runner.encode())
        write(receipt,"m085_deny_diagnostic.bit",bit)
        write(receipt,"bl31.elf",elf)
        rows=[]
        for name,b in payloads.items():
            write(receipt,"payloads/"+name,b)
            row={"name":name,"bytes":len(b),"sha256":sha(b)}
            if addresses[name] is not None:row["address"]=addresses[name]
            rows.append(row)
        manifest={"profile":"VOLATILE_JTAG_CSR_PROBE","owner_revision":rev,"physical_boot_sha256":PHYSICAL_SHA,
                  "accepted_export_sha256":EXPORT[1],"tfa_receipt_sha256":tf_digest,
                  "bitstream_sha256":BIT_SHA,"payloads":rows,"runner_sha256":sha(runner.encode()),
                  "arm_enabled":False,"physical_release":False}
        write(receipt,"manifest.json",(json.dumps(manifest,indent=2)+"\n").encode())
        result.update(status="PHYSICAL_CSR_PROBE_PACK_PASS",payloads=len(rows))
    except Exception as exc:result["error"]=str(exc)
    finally:
        write(receipt,"result.json",(json.dumps(result,indent=2)+"\n").encode())
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix() for p in sorted(receipt.rglob("*")) if p.is_file()]
        write(receipt,"SHA256SUMS",("\n".join(rows)+"\n").encode())
        with tarfile.open(out/"original_csr_probe_pack.tar.gz","x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    return 0 if result["status"]=="PHYSICAL_CSR_PROBE_PACK_PASS" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("evidence-root","out","tfa-receipt","physical-receipt"):
        ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args()
    base=a.evidence_root.resolve(strict=True);out=a.out.resolve(strict=True)
    if out.parent!=base or any(out.iterdir()):ap.error("fresh evidence directory required")
    return pack(base,out,a.tfa_receipt,a.physical_receipt)

if __name__=="__main__":raise SystemExit(main())
