#!/usr/bin/env python3
"""Offline exact-input staging pack; no FPGA programming, bitstream or XSDB."""
import argparse
import json
from pathlib import Path
import re
import struct
import subprocess
import tarfile

from m08_m085_boot_integration_review import (ROOT,ARCHIVES,sha,read_archive,find_archive,
    exact_member,layout,validate_ranges)
from m08_m085_boot_firmware_patch import config_bytes
from m08_m085_boot_firmware_review import write
from m08_m085_protected_dtb_review import parse,regs,expected_tree
from m08_m085_volatile_fsbl_review import snapshot_inputs,verify_checkpoint,build_success
from m08_m085_volatile_fsbl_patch import patch_volatile
import m08_m085_build_tfa_review as tfa

DT=("original_protected_dtb_review.tar.gz","054a033a20f51754b5ba564a36d4c2dafbd97fa9a2e227aa7f8435bdeb1c42c8")
PMU=("original_boot_firmware_resume.tar.gz","c7ba0aa2ac93ad707fd6e13e97fe8ceeef29a6ad9c4d1926bb7bfcb9b55dd49e")
BOOT=("original_boot_integration_review.tar.gz","61ac9c9b13bb4c5f1c29a06ea9e55714e9f76d281799b5adff19277091ee9627")
DT_SHA="ddd19509a2f3e45d70c2cdefb207998ea6cc943556e5b660fb8a7fb4f8d48dbd"
INPUTS=("scripts/m08_m085_volatile_boot_pack.py","scripts/m08_m085_volatile_fsbl_review.py",
        "scripts/m08_m085_volatile_fsbl_patch.py","scripts/m08_m085_build_tfa_review.py",
        "scripts/m08_m085_boot_integration_review.py","scripts/m08_m085_boot_firmware_patch.py",
        "scripts/m08_m085_boot_firmware_review.py","scripts/m08_m085_protected_dtb_review.py",
        "firmware/boot/m085_volatile_handoff.h","firmware/tfa2025_2/m085_boot_handoff.h",
        "tests/test_m08_m085_volatile_boot.py")

def load_segments(data,entry,lo,hi,allow_vendor_fsbl_wx=False):
    """Materialize AArch64 PT_LOAD memory bytes including zero-fill, not sections."""
    if len(data)<64 or data[:6]!=b"\x7fELF\x02\x01" or struct.unpack_from("<HHI",data,16)!=(2,183,1):
        raise ValueError("not a little-endian AArch64 executable")
    ep,ph=struct.unpack_from("<QQ",data,24)
    stride,count=struct.unpack_from("<HH",data,54)
    if ep!=entry or stride!=56 or not count or ph+stride*count>len(data):
        raise ValueError("unexpected ELF entry/header")
    segments=[]
    for i in range(count):
        typ,flags,off,va,pa,fs,ms,align=struct.unpack_from("<II6Q",data,ph+i*stride)
        if typ!=1:continue
        if (not ms or fs>ms or off+fs>len(data) or va!=pa or
            not lo<=pa<pa+ms<=hi or flags&~7 or not flags&4 or (flags&3==3 and not allow_vendor_fsbl_wx)):
            raise ValueError("invalid or unsafe load segment")
        if align and (align&(align-1) or (pa-off)%align):
            raise ValueError("invalid load alignment")
        if any(pa<q+len(b) and q<pa+ms for q,b,_ in segments):
            raise ValueError("overlapping ELF segments")
        segments.append((pa,data[off:off+fs]+bytes(ms-fs),flags))
    if sum(p<=ep<p+len(b) and bool(f&1) for p,b,f in segments)!=1:
        raise ValueError("entry not in unique executable segment")
    return sorted(segments)

def current_receipt(base,path,rev,required):
    path=path.resolve(strict=True)
    if path.parent.parent!=base or not path.is_file():raise ValueError("receipt must be under evidence root")
    digest=sha(path.read_bytes());records=read_archive(path,digest)
    if records["receipt/owner_revision.txt"].decode().strip()!=rev:
        raise ValueError("current build revision mismatch")
    actual={k[15:] for k in records if k.startswith("receipt/inputs/")}
    if actual!=set(required):raise ValueError("current receipt input set mismatch")
    for name in required:
        if records["receipt/inputs/"+name]!=subprocess.check_output(
            ["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT):
            raise ValueError("current receipt source mismatch "+name)
    return records,digest

def pack(base,out,fsbl_path,tfa_path):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","boot_authorized":False,"arm_enabled":False,
            "physical_release":False,"bitstream_created":False}
    try:
        rev=snapshot_inputs(receipt,INPUTS)
        from m08_m085_volatile_fsbl_review import INPUTS as FS_INPUTS
        fs,fs_digest=current_receipt(base,fsbl_path,rev,FS_INPUTS)
        tf,tf_digest=current_receipt(base,tfa_path,rev,tfa.INPUTS)
        fresult=json.loads(fs["receipt/result.json"]);tresult=json.loads(tf["receipt/result.json"])
        if (fresult.get("status")!="VOLATILE_FSBL_NATIVE_BUILD_ONLY_PASS" or
            tresult.get("status")!="BUILD_ONLY_PASS" or tresult.get("profile")!="VOLATILE_JTAG_DENY_ONLY" or
            not build_success(fs["receipt/native_build.txt"].decode(errors="replace")) or
            not tf["receipt/build.txt"].endswith(b"exit=0\n")):
            raise ValueError("changed native builds incomplete")
        if patch_volatile(fs["receipt/before_handoff.c"])!=fs["receipt/volatile_handoff.c"]:
            raise ValueError("FSBL source patch mismatch")
        for path,digest in tfa.PINS.items():
            if tfa.blob(tf["receipt/upstream/"+path])!=digest:
                raise ValueError("pinned upstream mismatch "+path)
        if tfa.patch_setup(tf["receipt/upstream/"+tfa.SETUP].decode(),True).encode()!=tf["receipt/patched/"+tfa.SETUP]:
            raise ValueError("volatile BL31 source patch mismatch")
        felf=fs["receipt/volatile_fsbl.elf"]
        if sha(felf)!=fresult["fsbl_sha256"] or config_bytes(felf)[1]!=fs["receipt/accepted_config.words"]:
            raise ValueError("changed FSBL config/ELF mismatch")
        # The accepted vendor FSBL has one combined RWE LOAD in OCM.
        # Do not silently apply that exception to BL31 or BL33.
        load_segments(felf,0xfffc0000,0xfffc0000,0x100000000,allow_vendor_fsbl_wx=True)
        dcp=verify_checkpoint(base)
        def accepted(pair):return read_archive(find_archive(base,*pair),pair[1])
        dt_records=accepted(DT);pmu_records=accepted(PMU);boot=accepted(BOOT)
        dt=dt_records["receipt/protected_linux.dtb"]
        if sha(dt)!=DT_SHA or parse(dt)!=expected_tree(dt_records["receipt/original_linux.dtb"]):
            raise ValueError("protected DT differs")
        pmu=exact_member(pmu_records,"patched_pmufw.elf","8956dc3f65799d1a3c43e6cca1dc14e1e6aa704a268b2b50d03d1827d255d697")
        bl33=exact_member(boot,"candidate_bl33.elf","8d95d7daf923fd70f3a1bdf3f67fe774b8f8247fe53ca881fa58cc809d4169b2")
        console=accepted(ARCHIVES["console"])
        image=exact_member(console,"Image","7f2fd022e7f0df4132f40cabfb1ae9041ff4b59d512d40f42a41ae1a06bb78a4")
        initrd=exact_member(console,"initramfs.cpio","e0fa7e34b89279a61083b576284461fb71738372f404ab7d72db27963f92af25")
        nodes,res,cpu=parse(dt)
        memory=[r for k,v in nodes.items() if k.startswith("/memory@") for r in regs(v)]
        reserved=[r for k,v in nodes.items() if k.startswith("/reserved-memory/") for r in regs(v)]
        reserved.extend((a,a+n) for a,n in res)
        plan=layout(image,dt,initrd)
        used={"kernel":(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
              "dt":plan["dt"],"initrd":plan["initrd"],"bl33":plan["bl33"]}
        validate_ranges(used,memory,reserved)
        if plan["kernel_entry"]!=0x02000000:raise ValueError("unexpected kernel entry")
        rows=[]
        def put(name,b,addr=None,flags=None):
            write(receipt,"payloads/"+name,b)
            row={"name":name,"bytes":len(b),"sha256":sha(b)}
            if addr is not None:row.update(address=addr,end=addr+len(b))
            if flags is not None:row["elf_flags"]=flags
            rows.append(row)
        put("pmufw.elf",pmu)
        put("fsbl.elf",felf)
        for name,data,entry,lo,hi in (("bl31",tf["receipt/bl31.elf"],0x1000,0x1000,0x200000),
                                       ("bl33",bl33,0x08000000,0x08000000,0x08001000)):
            for i,(addr,b,flags) in enumerate(load_segments(data,entry,lo,hi)):
                put(f"{name}_load{i}.bin",b,addr,flags)
        put("linux_Image.bin",image+bytes(plan["image_size"]-len(image)),plan["kernel_entry"])
        put("linux.dtb",dt,plan["dt"][0]);put("initramfs.cpio",initrd,plan["initrd"][0])
        manifest={"status":"OFFLINE_STAGING_INPUTS_ONLY","owner_revision":rev,
                  "source_archives":{"fsbl":fs_digest,"bl31":tf_digest,"dt":DT[1],"pmu":PMU[1],"boot":BOOT[1]},
                  "checkpoint":{"path":str(dcp),"sha256":sha(dcp.read_bytes())},
                  "layout":plan,"payloads":rows,"boot_authorized":False,"arm_enabled":False,
                  "release_requires_independent_physical_review":True}
        write(receipt,"manifest.json",(json.dumps(manifest,indent=2)+"\n").encode())
        result.update(status="OFFLINE_VOLATILE_STAGING_PACK_PASS",payloads=len(rows))
    except Exception as exc:result["error"]=str(exc)
    finally:
        write(receipt,"result.json",(json.dumps(result,indent=2)+"\n").encode())
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix() for p in sorted(receipt.rglob("*")) if p.is_file()]
        write(receipt,"SHA256SUMS",("\n".join(rows)+"\n").encode())
        with tarfile.open(out/"original_volatile_boot_pack.tar.gz","x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    return 0 if result["status"]=="OFFLINE_VOLATILE_STAGING_PACK_PASS" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("evidence-root","out","fsbl-receipt","tfa-receipt"):
        ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args();base=a.evidence_root.resolve(strict=True);out=a.out.resolve(strict=True)
    if out.parent!=base or any(out.iterdir()):ap.error("fresh evidence directory required")
    return pack(base,out,a.fsbl_receipt,a.tfa_receipt)

if __name__=="__main__":raise SystemExit(main())
