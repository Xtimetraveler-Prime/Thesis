#!/usr/bin/env python3
"""Offline U-Boot FIT inventory, no selection, rewriting or boot deployment."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import zlib

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def run(*args):
    return subprocess.run(args,check=True,capture_output=True,text=True).stdout.strip()

def nodes(f,p):
    return run("fdtget","-l",str(f),p).splitlines()

def props(f,p):
    return run("fdtget","-p",str(f),p).splitlines()

def prop(f,p,k,typ="s"):
    return run("fdtget","-t",typ,str(f),p,k)

def digest(f):
    h=hashlib.sha256()
    with f.open("rb") as s:
        for block in iter(lambda:s.read(1048576),b""):
            h.update(block)
    return h.hexdigest()

def safe_name(name):
    require(re.fullmatch(r"[A-Za-z0-9_,.@+-]{1,128}",name),"unsafe FIT node name")
    return name

def verify_hashes(f,node,data):
    result=[]
    for child in nodes(f,node):
        path=node+"/"+safe_name(child)
        ps=props(f,path)
        if child.startswith("signature") or "key-name-hint" in ps:
            result.append({"node":child,"kind":"signature","verified":False})
        elif child.startswith("hash"):
            algo=prop(f,path,"algo")
            expected=bytes(int(x,16) for x in prop(f,path,"value","bx").split())
            if algo=="crc32":
                actual=struct.pack(">I",zlib.crc32(data)&0xffffffff)
            else:
                require(algo in ("sha1","sha256","sha384","sha512","md5"),"unsupported FIT hash: "+algo)
                actual=hashlib.new(algo,data).digest()
            require(actual==expected,"FIT payload hash mismatch: "+path)
            result.append({"node":child,"kind":"hash","algorithm":algo,"verified":True})
    return result

def inspect_fit(f,out,extract_type):
    require(f.is_file() and not f.is_symlink() and 0<f.stat().st_size<=512*1024*1024,"invalid FIT file")
    image_nodes=nodes(f,"/images")
    require(0<len(image_nodes)<=128,"unexpected FIT image count")
    images={}
    signatures=[]
    for i,name in enumerate(image_nodes):
        name=safe_name(name)
        p="/images/"+name
        ps=props(f,p)
        typ=prop(f,p,"type")
        entry={"index":i,"type":typ,"properties":ps}
        for k in ("description","compression","arch","os"):
            if k in ps:
                entry[k]=prop(f,p,k)
        for child in nodes(f,p):
            if child.startswith("signature") or "key-name-hint" in props(f,p+"/"+safe_name(child)):
                signatures.append(p+"/"+child)
        if typ==extract_type:
            require(entry.get("compression","none")=="none","compressed candidate requires separate review")
            dest=out/("%03d_%s.%s"%(i,name,"dtb" if typ=="flat_dt" else "script"))
            require(not dest.exists(),"extraction collision")
            run("dumpimage","-T","flat_dt","-p",str(i),"-o",str(dest),str(f))
            require(0<dest.stat().st_size<=8*1024*1024,"unexpected extracted payload size")
            payload=dest.read_bytes()
            checks=verify_hashes(f,p,payload)
            entry.update(file=dest.name,sha256=digest(dest),hash_checks=checks)
            if typ=="flat_dt":
                entry["model"]=prop(dest,"/","model") if "model" in props(dest,"/") else None
                entry["compatible"]=prop(dest,"/","compatible")
                # Pre-boot DDR geometry may differ from runtime U-Boot fixups.
                entry["root_nodes"]=nodes(dest,"/")
        images[name]=entry
    configurations={}
    default=None
    if "configurations" in nodes(f,"/"):
        if "default" in props(f,"/configurations"):
            default=prop(f,"/configurations","default")
        for name in nodes(f,"/configurations"):
            p="/configurations/"+safe_name(name)
            ps=props(f,p)
            config={}
            for k in ("description","compatible","kernel","ramdisk","fdt","script","firmware","loadables"):
                if k in ps:
                    config[k]=prop(f,p,k)
                    if k not in ("description","compatible"):
                        require(all(v in images for v in config[k].split()),"unknown FIT image reference: "+p+"/"+k)
            for child in nodes(f,p):
                if child.startswith("signature") or "key-name-hint" in props(f,p+"/"+safe_name(child)):
                    signatures.append(p+"/"+child)
            configurations[name]=config
        require(default is None or default in configurations,"unknown default configuration")
    return {"sha256":digest(f),"images":images,"configurations":configurations,
            "default_configuration":default,"signature_nodes":signatures,
            "root_signature_node_present":"signature" in nodes(f,"/"),
            "signature_verification_performed":False}

def inspect_script(f,out):
    raw=f.read_bytes()
    require(0<len(raw)<=1024*1024,"unexpected boot script size")
    if raw[:4]==b"\xd0\x0d\xfe\xed":
        return {"format":"FIT",**inspect_fit(f,out,"script")}
    require(len(raw)>=64 and raw[:4]==b"\x27\x05\x19\x56","unknown boot script format")
    magic,hcrc,ts,size,load,entry,dcrc,os,arch,typ,comp,name=struct.unpack(">7I4B32s",raw[:64])
    require(typ==6 and comp==0,"not an uncompressed legacy U-Boot script")
    header=raw[:4]+b"\0"*4+raw[8:64]
    require(zlib.crc32(header)&0xffffffff==hcrc,"legacy header CRC mismatch")
    data=raw[64:64+size]
    require(len(data)==size and zlib.crc32(data)&0xffffffff==dcrc,"legacy data CRC mismatch")
    require(len(data)>=8,"truncated script size table")
    n,terminator=struct.unpack(">II",data[:8])
    require(terminator==0 and 0<n<=len(data)-8,"unexpected script component layout")
    script=data[8:8+n]
    (out/"legacy_boot_script.txt").write_bytes(script)
    return {"format":"legacy","sha256":digest(f),"payload_file":"legacy_boot_script.txt",
            "header_crc_valid":True,"data_crc_valid":True}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fit",type=Path,required=True)
    ap.add_argument("--boot-script",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    args=ap.parse_args()
    try:
        require(args.output.is_dir() and not args.output.is_symlink() and not any(args.output.iterdir()),"output must be fresh empty directory")
        fitout=args.output/"fit";fitout.mkdir()
        scriptout=args.output/"boot";scriptout.mkdir()
        result={"schema":"m085-fit-inventory-v1","fit":inspect_fit(args.fit,fitout,"flat_dt"),
                "boot_script":inspect_script(args.boot_script,scriptout),
                "selected_configuration":None,"selected_dtb":None,
                "boot_deployment_authorized":False,"physical_dma_allowed":False,
                "status":"OFFLINE_FIT_INVENTORY_NOT_BOOT_RELEASE"}
        (args.output/"inventory.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
        print(json.dumps(result,indent=2,sort_keys=True))
    except (OSError,ValueError,subprocess.CalledProcessError,struct.error) as exc:
        print("FIT_INVENTORY_FAILED: "+str(exc),file=sys.stderr)
        if isinstance(exc,subprocess.CalledProcessError):
            print(exc.stderr,file=sys.stderr)
        return 2
    return 0
if __name__=="__main__":
    sys.exit(main())
