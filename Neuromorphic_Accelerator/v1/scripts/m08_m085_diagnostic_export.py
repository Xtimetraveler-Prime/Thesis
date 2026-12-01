#!/usr/bin/env python3
"""Export exact accepted DCP, bind to accepted deny-only pack. PC only."""
import argparse
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tarfile

from m08_m085_boot_integration_review import find_archive, read_archive, sha
from m08_m085_volatile_fsbl_review import verify_checkpoint, snapshot_inputs
from m08_m085_boot_firmware_review import write

PACK=("original_volatile_boot_pack.tar.gz","56b02cf1a4db4712627edb3c456f03ca3442d848519951f9da0c2a4696a8bc3e")
FSBL=("original_volatile_fsbl_review.tar.gz","bb218b3cc037fae498f7a92a01c90e1b75726c32e199733dcdff227d2819c2d0")
TFA=("original_tfa_build_receipt.tar.gz","d2ecc89d876749944c688ebea89eac035d2797b12b2688be2934ead9ca87a8f2")
ACCEPTED_REV="a1dc109948efc09328f43db1c9c3111ee2f87b32"
EXPECTED={
    "pmufw.elf":(None,867904,"8956dc3f65799d1a3c43e6cca1dc14e1e6aa704a268b2b50d03d1827d255d697"),
    "fsbl.elf":(None,416696,"351dc18d8421e053a1ca5672f82d8e8886a4d284a56e4feaf1a03b028124f2ab"),
    "bl31_load0.bin":(0x1000,49152,"5787fc4baff6989a762287eab1590bf07ed1e6e70ec28d9c44a6663053678509"),
    "bl31_load1.bin":(0xd000,61440,"b9b9231c64e6100e417c8b24968ade3b0f407c1738831ae18759319828adc19c"),
    "bl33_load0.bin":(0x08000000,152,"e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb"),
    "linux_Image.bin":(0x02000000,5242880,"35ea781eb9cd2ec673b825e3a230d304b7caaf0ed5ca731eadd04ad8855aa7f3"),
    "linux.dtb":(0x06000000,46476,"ddd19509a2f3e45d70c2cdefb207998ea6cc943556e5b660fb8a7fb4f8d48dbd"),
    "initramfs.cpio":(0x06200000,3292,"e0fa7e34b89279a61083b576284461fb71738372f404ab7d72db27963f92af25"),
}
INPUTS=("scripts/m08_m085_diagnostic_export.py","scripts/m08_m085_export_diagnostic_bitstream.tcl",
        "scripts/m08_m085_volatile_fsbl_review.py","scripts/m08_m085_boot_integration_review.py",
        "scripts/m08_m085_boot_firmware_review.py","scripts/m08_m085_deny_uart_review.py",
        "firmware/tfa2025_2/m085_ps_route_readback.h","tests/test_m08_m085_diagnostic_export.py")

def parse_bit(data):
    """Check standard Xilinx .bit container and payload boundary, not fabric behavior."""
    pos=0
    def take(n):
        nonlocal pos
        if n<0 or pos+n>len(data):raise ValueError("truncated bitstream")
        b=data[pos:pos+n];pos+=n;return b
    def num(n):return int.from_bytes(take(n),"big")
    if num(2)!=9 or take(9)!=bytes.fromhex("0ff00ff00ff00ff000") or num(2)!=1:
        raise ValueError("not a Xilinx bit header")
    fields={}
    for k in "abcd":
        if take(1)!=k.encode():raise ValueError("unexpected bit header field")
        b=take(num(2))
        if not b or b[-1]!=0 or b[:-1].find(b"\0")>=0:raise ValueError("invalid bit header text")
        fields[k]=b[:-1].decode("ascii")
    if not re.fullmatch(r"(?:xc)?k26-?sfvc784(?:-2lv-c)?",fields["b"],re.I):
        raise ValueError("wrong bitstream device")
    if take(1)!=b"e":raise ValueError("missing configuration payload")
    size=num(4);offset=pos;payload=take(size)
    if pos!=len(data) or size<1024 or size%4 or bytes.fromhex("aa995566") not in payload[:4096]:
        raise ValueError("invalid configuration payload length/sync")
    return {"design":fields["a"],"device":fields["b"],"date":fields["c"],"time":fields["d"],
            "payload_offset":offset,"payload_bytes":size,"payload_sha256":sha(payload)}

def verify_pack(records):
    result=json.loads(records["receipt/result.json"])
    m=json.loads(records["receipt/manifest.json"])
    if (result.get("status")!="OFFLINE_VOLATILE_STAGING_PACK_PASS" or
        m.get("status")!="OFFLINE_STAGING_INPUTS_ONLY" or m.get("owner_revision")!=ACCEPTED_REV or
        any(result.get(k) is not False for k in ("physical_release","boot_authorized","arm_enabled","bitstream_created")) or
        m.get("boot_authorized") is not False or m.get("arm_enabled") is not False):
        raise ValueError("not accepted deny-only pack")
    if len(m["payloads"])!=len(EXPECTED) or {r["name"] for r in m["payloads"]}!=set(EXPECTED):
        raise ValueError("payload set changed")
    for r in m["payloads"]:
        name=r["name"];addr,size,digest=EXPECTED[name];b=records["receipt/payloads/"+name]
        if len(b)!=size or sha(b)!=digest or r["sha256"]!=digest or r["bytes"]!=size or r.get("address")!=addr:
            raise ValueError("payload identity mismatch: "+name)
        if addr is not None and r.get("end")!=addr+size:
            raise ValueError("payload end mismatch: "+name)
    return m

def export(base,out):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"boot_authorized":False,
            "arm_enabled":False,"bitstream_created":False}
    try:
        snapshot_inputs(receipt,INPUTS)
        records=read_archive(find_archive(base,*PACK),PACK[1]);m=verify_pack(records)
        for pair in (FSBL,TFA):
            r=read_archive(find_archive(base,*pair),pair[1])
            if r["receipt/owner_revision.txt"].decode().strip()!=ACCEPTED_REV:
                raise ValueError("native build provenance changed")
        dcp=verify_checkpoint(base)
        if sha(dcp.read_bytes())!=m["checkpoint"]["sha256"]:raise ValueError("pack/DCP disagreement")
        # Work on a copy, never open the original writable workspace.
        copy=out/"accepted_routed.dcp";shutil.copyfile(dcp,copy)
        if sha(copy.read_bytes())!=m["checkpoint"]["sha256"]:raise ValueError("DCP copy mismatch")
        vivado=shutil.which("vivado")
        if not vivado:raise ValueError("source Vivado 2025.2 settings")
        cmd=[vivado,"-mode","batch","-source",str(receipt/"inputs/scripts/m08_m085_export_diagnostic_bitstream.tcl"),
             "-log",str(out/"vivado.log"),"-journal",str(out/"vivado.jou"),"-tclargs",str(copy),str(receipt)]
        with (receipt/"vivado_stdout.txt").open("xb") as log:
            log.write((json.dumps(cmd)+"\n").encode());log.flush()
            rc=subprocess.run(cmd,cwd=out,stdout=log,stderr=subprocess.STDOUT,check=False).returncode
            log.write(f"\nexit={rc}\n".encode())
        bit=receipt/"m085_deny_diagnostic.bit"
        result["bitstream_created"]=bit.is_file()
        if rc or "M085_OFFLINE_DIAGNOSTIC_BITSTREAM_EXPORTED" not in (receipt/"vivado_stdout.txt").read_text(errors="replace"):
            raise RuntimeError("native bitstream export incomplete")
        if sha(copy.read_bytes())!=m["checkpoint"]["sha256"] or sha(dcp.read_bytes())!=m["checkpoint"]["sha256"]:
            raise ValueError("DCP changed")
        checks=dict(l.split("=",1) for l in (receipt/"export_checks.txt").read_text().splitlines())
        if (checks.get("fan")!="GND_OBUF_A12" or checks.get("physical_release")!="NO" or
            checks.get("arm_enabled")!="NO" or float(checks["max_slack_ns"])<0 or float(checks["min_slack_ns"])<0):
            raise ValueError("export checks mismatch")
        for name in ("export_drc.rpt","export_methodology.rpt"):
            if not re.search(r"Checks found:\s*0\s*$",(receipt/name).read_text(),re.M):
                raise ValueError("native report not clean")
        data=bit.read_bytes();header=parse_bit(data)
        # Copy exact eight payloads and immutable accepted manifest for the
        # later operator review; no debugger script is executed here.
        for name in EXPECTED:write(receipt,"payloads/"+name,records["receipt/payloads/"+name])
        write(receipt,"accepted_pack_manifest.json",records["receipt/manifest.json"])
        plan={"profile":"VOLATILE_JTAG_DENY_ONLY","accepted_pack_sha256":PACK[1],
              "accepted_checkpoint_sha256":m["checkpoint"]["sha256"],
              "bitstream":{"name":bit.name,"bytes":len(data),"sha256":sha(data),"header":header},
              "payloads":m["payloads"],"staging_record_address":0xfffe9e00,
              "release_word_address":0xfffe9e80,"release_word_value":0x4d303835,
              "staging_timeout_seconds":300,"boot_authorized":False,
              "arm_enabled":False,"physical_release":False}
        write(receipt,"diagnostic_manifest.json",(json.dumps(plan,indent=2)+"\n").encode())
        result.update(status="OFFLINE_DIAGNOSTIC_BITSTREAM_PASS",bitstream_sha256=sha(data),
                      bitstream_bytes=len(data),payloads=len(EXPECTED))
    except Exception as exc:result["error"]=str(exc)
    finally:
        for name in ("vivado.log","vivado.jou"):
            p=out/name
            if p.is_file():shutil.copyfile(p,receipt/name)
        # Preserve partial artifacts on failure, never infer authorization.
        result["bitstream_created"]=(receipt/"m085_deny_diagnostic.bit").is_file()
        write(receipt,"result.json",(json.dumps(result,indent=2)+"\n").encode())
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix() for p in sorted(receipt.rglob("*")) if p.is_file()]
        write(receipt,"SHA256SUMS",("\n".join(rows)+"\n").encode())
        with tarfile.open(out/"original_diagnostic_export.tar.gz","x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    return 0 if result["status"]=="OFFLINE_DIAGNOSTIC_BITSTREAM_PASS" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args();base=a.evidence_root.resolve(strict=True);out=a.out.resolve(strict=True)
    if out.parent!=base or any(out.iterdir()):ap.error("fresh evidence directory required")
    return export(base,out)

if __name__=="__main__":raise SystemExit(main())
