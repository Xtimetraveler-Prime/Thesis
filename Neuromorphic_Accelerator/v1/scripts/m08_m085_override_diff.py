#!/usr/bin/env python3
"""Strict offline FDT semantic comparison for the owner KV260 reservation."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

BASE_SHA="878dc8a98cf04ba45449721a7c1f948b0e7d161d535cebf6b11a1ca661cf889b"
FIT_SHA="d4f41de22ea412b6c93dee0de2531c29f7a9157d21d56db8eb738a12ab2ccbcb"
BOOT_SHA="6621ca9ad17539e303d9675e9dba26d9d02c4570bea1a08a900999305926e1be"
POOL="/reserved-memory/m085-ddr-pool"
EXPECTED={"compatible":b"shared-dma-pool\0","size":struct.pack(">II",0,65536),
          "alignment":struct.pack(">II",0,65536),
          "alloc-ranges":struct.pack(">IIII",0,0x01000000,0,0x7ef00000),
          "no-map":b"","status":b"okay\0"}

def need(ok,msg):
    if not ok: raise ValueError(msg)

def read_fdt(path):
    b=path.read_bytes()
    need(40<=len(b)<=2*1024*1024,"FDT size")
    magic,total,st,ss,rs,version,last,boot,szs,szst=struct.unpack_from(">10I",b)
    need(magic==0xd00dfeed and version==17 and last<=17 and total<=len(b)
         and 40<=rs<st<=ss and st+szst<=ss and ss+szs<=total,"FDT header")
    r=rs; reserves=[]
    while True:
        need(r+16<=st,"unterminated memory reserve table")
        addr,size=struct.unpack_from(">QQ",b,r);r+=16
        if addr==size==0: break
        reserves.append((addr,size))
    strings=b[ss:ss+szs]; pos=st; limit=st+szst
    stack=[];nodes={};ended=False
    def string(buf,start,end):
        need(0<=start<end<=len(buf),"string offset")
        stop=buf.find(b"\0",start,end);need(stop>=0,"unterminated string")
        return buf[start:stop].decode("ascii"),stop
    while pos+4<=limit:
        tok=struct.unpack_from(">I",b,pos)[0];pos+=4
        if tok==1:
            name,e=string(b,pos,limit);pos=(e+4)&~3
            need("/" not in name and (bool(stack)==bool(name)),"node name")
            stack.append(name);p="/".join(stack) or "/"
            need(p not in nodes,"duplicate node");nodes[p]={}
        elif tok==2:
            need(bool(stack),"unbalanced END_NODE");stack.pop()
        elif tok==3:
            need(bool(stack) and pos+8<=limit,"bad property")
            n,o=struct.unpack_from(">II",b,pos);pos+=8
            need(pos+n<=limit,"truncated property")
            key,_=string(strings,o,len(strings));p="/".join(stack) or "/"
            need(key not in nodes[p],"duplicate property")
            nodes[p][key]=b[pos:pos+n];pos=(pos+n+3)&~3
        elif tok==4: continue
        elif tok==9:
            need(not stack,"unterminated node");ended=True;break
        else: raise ValueError("bad FDT token")
    need(ended and "/" in nodes,"missing FDT end")
    return nodes,reserves,boot

def compare(base,candidate,owner_pinned=True):
    raw=base.read_bytes()
    if owner_pinned:
        need(hashlib.sha256(raw).hexdigest()==BASE_SHA,"not exact owner revB DTB")
    a,ar,ab=read_fdt(base);b,br,bb=read_fdt(candidate)
    need(ar==br and ab==bb,"changed memreserve or boot CPU")
    need(set(b)==set(a)|{POOL} and POOL not in a,"unexpected added/removed node")
    for path,props in a.items():
        got=dict(b[path])
        if path=="/__symbols__" and "m085_pool" not in props:
            need(got.pop("m085_pool",None)==POOL.encode()+b"\0","unexpected pool symbol")
        need(got==props,"existing DT properties changed: "+path)
    pool=dict(b[POOL])
    ph=pool.pop("phandle",None)
    need(ph is not None and len(ph)==4 and 0<int.from_bytes(ph,"big")<0xffffffff,"invalid pool phandle")
    need(all(ph not in (p.get("phandle"),p.get("linux,phandle")) for p in a.values()),"pool phandle collision")
    need(pool==EXPECTED,"unexpected reservation properties")
    return {"status":"EXACT_OWNER_RESERVATION_ONLY_CANDIDATE_NOT_DEPLOYED",
            "base_sha256":hashlib.sha256(raw).hexdigest(),
            "candidate_sha256":hashlib.sha256(candidate.read_bytes()).hexdigest(),
            "unchanged_existing_nodes":len(a),"new_node":POOL,
            "pool_bytes":65536,"search_start":0x01000000,"search_end_exclusive":0x7ff00000,
            "boot_deployment_authorized":False,"physical_dma_allowed":False}

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("base",type=Path);ap.add_argument("candidate",type=Path)
    args=ap.parse_args()
    try: print(json.dumps(compare(args.base,args.candidate),indent=2,sort_keys=True))
    except (ValueError,OSError,struct.error,UnicodeError) as exc:
        print("RESERVATION_DIFF_REJECTED: "+str(exc),file=sys.stderr);sys.exit(2)
