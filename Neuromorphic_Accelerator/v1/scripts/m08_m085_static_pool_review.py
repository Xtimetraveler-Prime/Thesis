#!/usr/bin/env python3
"""Compare exact stock and static candidate; also validate live FDT properties."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import struct
import sys
from m08_m085_override_diff import read_fdt, need, BASE_SHA

BASE=0x7fef0000
SIZE=0x10000
POOL="/reserved-memory/m085-ddr-pool@7fef0000"
DEV="/axi/m085@a4000000"
DYNAMIC_SHA="6726c34d89d8da4466c0216644c4e2919db2ac3dd0c5219af1d87fb62d263da0"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def u32(n):return struct.pack(">I",n)
def reg(a,n):return struct.pack(">QQ",a,n)

def verify_nodes(nodes):
    need(nodes["/"]["model"]==b"ZynqMP KV260 revB\0","wrong model")
    need(nodes["/memory@0"]["reg"]==reg(0,0x80000000)+reg(0x800000000,0x80000000),"wrong memory geometry")
    for p in ("/","/axi","/reserved-memory"):
        need(nodes[p]["#address-cells"]==u32(2) and nodes[p]["#size-cells"]==u32(2),"wrong cells "+p)
    need(nodes["/axi"]["ranges"]==nodes["/reserved-memory"]["ranges"]==b"","nonidentity CPU resource ranges")
    need("dma-ranges" not in nodes["/axi"] and "dma-ranges" not in nodes["/"],"unexpected DMA translation property")
    need(nodes["/axi/iommu@fd800000"]["status"]==b"disabled\0","SMMU status changed")
    need(nodes["/reserved-memory/pmu@7ff00000"]["reg"]==reg(0x7ff00000,0x100000),"PMU changed")
    p=dict(nodes[POOL]);ph=p.pop("phandle",None)
    need(ph is not None and len(ph)==4 and 0<int.from_bytes(ph,"big")<0xffffffff,"invalid pool phandle")
    need(p=={"compatible":b"shared-dma-pool\0","reg":reg(BASE,SIZE),"no-map":b"","status":b"okay\0"},"wrong static pool")
    need(nodes[DEV]=={"compatible":b"thesis,m08-m085-pool-check\0","reg":reg(0xa4000000,0x1000),"memory-region":ph,"status":b"okay\0"},"wrong allocation-only device")
    need([n for n in nodes if n.startswith("/reserved-memory/")]==[n for n in nodes if n in (POOL,"/reserved-memory/pmu@7ff00000")],"unexpected reserved-memory node")
    for n,props in nodes.items():
        if n!=POOL:need(ph not in (props.get("phandle"),props.get("linux,phandle")),"duplicate phandle")
        if n!=DEV and "memory-region" in props:
            data=props["memory-region"]
            need(all(data[i:i+4]!=ph for i in range(0,len(data),4)),"second pool consumer")
        if n.startswith("/axi/") and n.count("/")==2 and n!=DEV and "reg" in props:
            data=props["reg"]
            need(len(data)%16==0,"unexpected AXI reg geometry")
            for i in range(0,len(data),16):
                a,z=struct.unpack_from(">QQ",data,i)
                need(not (z and a<0xa4001000 and a+z>0xa4000000),"AXI resource overlap")
    return ph

def compare(stock,candidate,pinned=True):
    if pinned:need(sha(stock)==BASE_SHA,"not owner stock")
    a,ar,ab=read_fdt(stock);b,br,bb=read_fdt(candidate)
    need(ar==br and ab==bb,"changed memreserve or CPU")
    need(set(b)==set(a)|{POOL,DEV} and POOL not in a and DEV not in a,"unexpected node delta")
    verify_nodes(b)
    for n,props in a.items():
        got=dict(b[n])
        if n=="/__symbols__":
            need(got.pop("m085_pool",None)==POOL.encode()+b"\0","wrong symbol")
        need(got==props,"existing property changed: "+n)
    return {"status":"STATIC_POOL_CANDIDATE_NOT_DEPLOYED","candidate_sha256":sha(candidate),
            "stock_sha256":sha(stock),"unchanged_nodes":len(a),"physical_base":BASE,
            "pool_bytes":SIZE,"expected_dma_bus_base_unverified":BASE,"physical_dma_allowed":False}

def reservation_iomem(text):
    """Accept exact adjacent reserved spans or their merged resource.
    The named kernel initialization and live FDT are separate requirements.
    Never accept a reservation nested under overlapping System RAM."""
    begin, end, pmu_end = BASE, BASE+SIZE, 0x80000000
    spans=[]
    for line in text.splitlines():
        m=re.fullmatch(r"\s*([0-9a-fA-F]+)-([0-9a-fA-F]+)\s*:\s*(.+?)\s*",line)
        if not m:continue
        lo,hi=int(m[1],16),int(m[2],16)+1
        need(lo<hi,"invalid iomem range")
        label=m[3]
        if lo<pmu_end and hi>begin:
            need(label=="reserved","non-reserved resource overlaps pool/PMU: "+line)
            need(begin<=lo<hi<=pmu_end,"reservation extends outside expected pool/PMU")
            spans.append((lo,hi))
    cursor=begin
    for lo,hi in sorted(spans):
        need(lo<=cursor,"hole in reserved pool/PMU coverage")
        cursor=max(cursor,hi)
    need(cursor==pmu_end,"incomplete reserved pool/PMU coverage")
    return {"physical_base":begin,"pool_end_exclusive":end,"reserved_end_exclusive":pmu_end,
            "covering_reserved_intervals":[[lo,hi] for lo,hi in sorted(spans)],
            "status":"STATIC_IOMEM_COVERAGE_VERIFIED_NOT_DMA_READY"}

def live(fdt):
    nodes,_,_=read_fdt(fdt);verify_nodes(nodes)
    return {"status":"STATIC_LIVE_FDT_OBSERVED_NOT_DMA_READY","physical_base":BASE,"pool_bytes":SIZE,"physical_dma_allowed":False}

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stock",type=Path,nargs="?");ap.add_argument("candidate",type=Path)
    ap.add_argument("--live",action="store_true")
    ap.add_argument("--iomem",action="store_true")
    a=ap.parse_args()
    try:
        print(json.dumps(reservation_iomem(a.candidate.read_text()) if a.iomem else live(a.candidate) if a.live else compare(a.stock,a.candidate),indent=2,sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError,struct.error) as exc:
        print("STATIC_POOL_REJECTED: "+str(exc),file=sys.stderr);sys.exit(2)
