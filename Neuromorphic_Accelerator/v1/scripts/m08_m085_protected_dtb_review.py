#!/usr/bin/env python3
"""Derive a deny-only DTB with the whole HP0 XMPU granule reserved.
No kernel rebuild, no board, no programming image. Preserve exact input.
"""
import argparse
import json
from pathlib import Path
import struct
import subprocess
import tarfile
from m08_m085_boot_integration_review import ROOT, find_archive, read_archive, sha

BOOT=("original_boot_integration_review.tar.gz","61ac9c9b13bb4c5f1c29a06ea9e55714e9f76d281799b5adff19277091ee9627")
PMU=("original_boot_firmware_resume.tar.gz","c7ba0aa2ac93ad707fd6e13e97fe8ceeef29a6ad9c4d1926bb7bfcb9b55dd49e")
TFA=("original_tfa_build_receipt.tar.gz","17a7b0b34561c6cd0048bd96cf2d7d91cbaac7551d3c6bc9176911efda827832")
DT_SHA="af038a22ca22bc22ba8e617fbab8a04a76c09d31806cf1a7ddbfc6e22b56943b"
GUARD="/reserved-memory/m085-hp0-guard@7fe00000"
POOL="/reserved-memory/m085-ddr-pool@7fef0000"
FAN="/pwm-fan"
DENY=("/axi/m085@a4000000","/cpus/cpu@1","/cpus/cpu@2","/cpus/cpu@3","/firmware/zynqmp-firmware")
INPUTS=("scripts/m08_m085_protected_dtb_review.py","scripts/m08_m085_boot_integration_review.py",
        "firmware/tfa2025_2/m085_hp0_xmpu.h","tests/test_m08_m085_protected_dtb_review.py")

def parse(d):
    """Read actual FDT structure/property bytes, not a DTS textual heuristic."""
    if len(d)<40:raise ValueError("short FDT")
    magic,total,st,ss,mem,ver,last,cpu,szstr,szst=struct.unpack_from(">10I",d)
    if (magic!=0xd00dfeed or total!=len(d) or ver!=17 or last>17 or
        min(st,ss,mem)<40 or st%4 or mem%8 or st+szst>ss or ss+szstr>total or mem>=st):
        raise ValueError("unexpected FDT header")
    p=mem;reserved=[]
    while True:
        if p+16>st:raise ValueError("bad memreserve")
        a,n=struct.unpack_from(">QQ",d,p);p+=16
        if a==0 and n==0:break
        if not n or a+n>1<<64:raise ValueError("bad reservation")
        reserved.append((a,n))
    p=st;stack=[];nodes={};end=st+szst
    while p+4<=end:
        tok=struct.unpack_from(">I",d,p)[0];p+=4
        if tok==1:
            z=d.index(b"\0",p,end);name=d[p:z].decode();p=(z+4)&~3
            if "/" in name or (not stack and name!="") or (stack and not name):
                raise ValueError("bad FDT node")
            stack.append(name);path="/".join(stack) or "/"
            if path in nodes:raise ValueError("duplicate FDT node")
            nodes[path]={}
        elif tok==2:
            if not stack:raise ValueError("unbalanced FDT node")
            stack.pop()
        elif tok==3:
            if not stack or p+8>end:raise ValueError("bad property")
            n,o=struct.unpack_from(">II",d,p);p+=8
            if o>=szstr or p+n>end:raise ValueError("bad property bounds")
            z=d.index(b"\0",ss+o,ss+szstr);name=d[ss+o:z].decode()
            props=nodes["/".join(stack) or "/"]
            if name in props:raise ValueError("duplicate property")
            props[name]=d[p:p+n];p=(p+n+3)&~3
        elif tok==4:pass
        elif tok==9:
            if stack or "/" not in nodes:raise ValueError("bad FDT end")
            return nodes,reserved,cpu
        else:raise ValueError("unknown FDT token")
    raise ValueError("missing FDT end")

def regs(props):
    b=props["reg"]
    if not b or len(b)%16:raise ValueError("not 2+2 memory cells")
    return [(a,a+n) for a,n in struct.iter_unpack(">QQ",b) if n and a+n<=1<<64]

def expected_tree(original):
    nodes,res,cpu=parse(original)
    for n in ("/","/reserved-memory"):
        if any(nodes[n].get(k)!=b"\0\0\0\2" for k in ("#address-cells","#size-cells")):
            raise ValueError("wrong DT cell widths")
    if nodes["/reserved-memory"].get("ranges")!=b"":raise ValueError("wrong reservation translation")
    if any(nodes[n].get("status")!=b"disabled\0" for n in DENY):
        raise ValueError("deny-only DT changed")
    if (regs(nodes[POOL])!=[(0x7fef0000,0x7ff00000)] or nodes[POOL].get("no-map")!=b"" or
        nodes[POOL].get("compatible")!=b"shared-dma-pool\0"):
        raise ValueError("exact DMA allocation changed")
    if nodes[FAN].get("compatible")!=b"pwm-fan\0" or nodes[FAN].get("status")!=b"okay\0":
        raise ValueError("unexpected original fan node")
    if GUARD in nodes:raise ValueError("guard already present")
    guard=(0x7fe00000,0x7fef0000)
    memory=[r for k,v in nodes.items() if k.startswith("/memory@") for r in regs(v)]
    if not any(a<=guard[0] and guard[1]<=b for a,b in memory):raise ValueError("guard outside RAM")
    reservations=[r for k,v in nodes.items() if k.startswith("/reserved-memory/") for r in regs(v)]
    reservations.extend((a,a+n) for a,n in res)
    if any(guard[0]<b and a<guard[1] for a,b in reservations):raise ValueError("guard overlaps reservation")
    nodes[GUARD]={"reg":struct.pack(">QQ",guard[0],guard[1]-guard[0]),"no-map":b""}
    nodes[FAN]["status"]=b"disabled\0"
    return nodes,res,cpu

def edit(original,path):
    expected=expected_tree(original)
    path.write_bytes(original)
    for cmd in (["fdtput","-c",str(path),GUARD],
                ["fdtput","-t","x",str(path),GUARD,"reg","0","7fe00000","0","f0000"],
                ["fdtput",str(path),GUARD,"no-map"],
                ["fdtput","-t","s",str(path),FAN,"status","disabled"]):
        subprocess.run(cmd,check=True,capture_output=True)
    if parse(path.read_bytes())!=expected:raise ValueError("unexpected DT change")
    if len(path.read_bytes())>0x200000:raise ValueError("DTB exceeds fixed boot slot")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    a=ap.parse_args();out=a.out.resolve(strict=True)
    if any(out.iterdir()) or out.parent!=a.evidence_root.resolve():ap.error("fresh evidence directory required")
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"arm_enabled":False,"boot_authorized":False}
    try:
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            if data!=subprocess.check_output(["git","show",rev+":Neuromorphic_Accelerator/v1/"+name],cwd=ROOT):
                raise ValueError("uncommitted source "+name)
            p=receipt/"inputs"/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        origins={}
        for name,digest in (BOOT,PMU,TFA):
            p=find_archive(a.evidence_root.resolve(),name,digest)
            records=read_archive(p,digest);origins[name]={"path":str(p),"sha256":digest}
            if name==BOOT[0]:dt=records["receipt/candidate_linux.dtb"]
            if name==PMU[0] and sha(records["receipt/patched_pmufw.elf"])!="8956dc3f65799d1a3c43e6cca1dc14e1e6aa704a268b2b50d03d1827d255d697":
                raise ValueError("PMU executable mismatch")
            if name==TFA[0] and sha(records["receipt/bl31.elf"])!="3d977dad4bb757c9885a3ec0d23a0874c20e922d2de493b63af575d52a619590":
                raise ValueError("BL31 executable mismatch")
        (receipt/"origins.json").write_text(json.dumps(origins,indent=2)+"\n")
        if sha(dt)!=DT_SHA:raise ValueError("input DTB mismatch")
        (receipt/"original_linux.dtb").write_bytes(dt)
        p=receipt/"protected_linux.dtb";edit(dt,p)
        result.update(status="DENY_ONLY_HP0_GUARD_DTB_PASS",dtb_sha256=sha(p.read_bytes()),
                      dtb_bytes=p.stat().st_size,hp0_window=[0x7fe00000,0x7ff00000],
                      guard=[0x7fe00000,0x7fef0000],dma_pool=[0x7fef0000,0x7ff00000])
    except Exception as exc:result["error"]=str(exc)
    finally:
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix() for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(rows)+"\n")
        with tarfile.open(out/"original_protected_dtb_review.tar.gz","x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    return 0 if result["status"]=="DENY_ONLY_HP0_GUARD_DTB_PASS" else 1

if __name__=="__main__":raise SystemExit(main())
