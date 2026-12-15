#!/usr/bin/env python3
"""Read-only receipt and live DT address-cell decoding. No selected address."""
import argparse
import json
from pathlib import Path
import re
import sys
import m08_m085_retained_native_review as native
ROOT=Path(__file__).resolve().parents[1]
NAMES={"00_probe_source.py","01_runner_source.sh","02_context.txt","03_platform_map.json","04_stderr.txt","05_exit.txt"}
require=native.require

def cells(raw):
    require(isinstance(raw,str),"property inaccessible")
    b=bytes.fromhex(raw)
    require(len(b)%4==0,"invalid DT cell length")
    return [int.from_bytes(b[i:i+4],"big") for i in range(0,len(b),4)]

def number(cs):
    n=0
    for c in cs:
        n=(n<<32)|c
    return n

def decode_reg(nodes,name):
    parent=name.rsplit("/",1)[0] or "/"
    props=nodes[parent]
    # Never assume default counts when the evidence is missing.
    a=cells(props["#address-cells"]); s=cells(props["#size-cells"])
    require(len(a)==len(s)==1 and a[0] in (1,2) and s[0] in (1,2),"unsupported cell geometry")
    a,s=a[0],s[0]
    r=cells(nodes[name]["reg"])
    require(r and len(r)%(a+s)==0,"malformed reg tuple")
    return [[number(r[i:i+a]),number(r[i+a:i+a+s])] for i in range(0,len(r),a+s)]

def summarize(data):
    require(data.get("schema")=="m085-platform-observation-v1" and
            "KV260" in data.get("model","") and data.get("architecture")=="aarch64" and
            data.get("scope")=="READ_ONLY_NO_MMIO_NO_DMA_NO_PLATFORM_RELEASE","wrong observation identity")
    nodes=data["dt_nodes"]
    require("/" in nodes,"missing DT root")
    memory={}; reserved={}; issues=[]
    for name,p in nodes.items():
        if name.startswith("/memory@") or name=="/memory":
            target=memory
        elif name.startswith("/reserved-memory/") and name.count("/")==2:
            target=reserved
        else:
            continue
        try:
            target[name]={"reg":decode_reg(nodes,name),"no_map":p.get("no-map")=="",
                          "reusable":p.get("reusable")=="","status":p.get("status")}
        except (ValueError,KeyError,TypeError) as exc:
            issues.append(name+": "+str(exc))
    # Physical ranges from root and reserved-memory are only observations;
    # do not select a hole, assume free DDR or infer DMA bus translation.
    iomem=data["iomem"].get("text","")
    visible=any(int(m.group(1),16) or int(m.group(2),16)
                for m in re.finditer(r"(?m)^\s*([0-9a-f]+)-([0-9a-f]+)\s*:",iomem))
    return {"model":data["model"],"kernel_release":data["kernel_release"],
            "page_size":data["page_size"],"memory_reg_observed":memory,
            "reserved_memory_reg_observed":reserved,"dt_decode_issues":issues,
            "iomem_addresses_visible":visible,
            "headers":data["headers"],"iommu_groups":data["iommu_groups"],
            "platform_devices_observed":len(data["platform_devices"]),
            "proposed_pool_address":None,"physical_dma_allowed":False,
            "physical_programming_authorized":False,
            "status":"OWNER_PLATFORM_MAP_OBSERVED_NOT_DMA_READY"}

def inspect(run):
    run=run.absolute()
    require(run.parent==Path.home()/"Thesis_Evidence/M08" and run.is_dir() and
            not run.is_symlink() and re.fullmatch(r"m08_m085_platform_map_[A-Za-z0-9_]+",run.name),"bad evidence directory")
    ledger=native.regular_under(run,"99_evidence_sha256.txt")
    seen={}
    for line in ledger.read_text().splitlines():
        m=re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9_.-]+)",line)
        require(m is not None,"malformed ledger")
        sha,name=m.groups()
        require(name in NAMES and name not in seen,"unexpected ledger file")
        require(native.digest(native.regular_under(run,name))==sha,"SHA mismatch: "+name)
        seen[name]=sha
    require(set(seen)==NAMES and set(p.name for p in run.iterdir())==NAMES|{"99_evidence_sha256.txt"},"incomplete receipt")
    for name,source in (("00_probe_source.py","m08_m085_platform_map_probe.py"),
                        ("01_runner_source.sh","run_m08_m085_platform_map_pc.sh")):
        require(seen[name]==native.digest(ROOT/"scripts"/source),"source drift")
    require(native.kv(run/"05_exit.txt").get("ssh_exit_status")=="0","capture failed")
    require(native.kv(run/"02_context.txt").get("scope")=="READ_ONLY_NO_MMIO_NO_DMA","wrong capture scope")
    result=summarize(json.loads((run/"03_platform_map.json").read_text()))
    result["files_sha256_verified"]=len(seen)
    return result

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-dir",type=Path,required=True)
    try:
        print(json.dumps(inspect(ap.parse_args().run_dir),indent=2,sort_keys=True))
    except (ValueError,KeyError,TypeError,OSError) as exc:
        print("PLATFORM_RECEIPT_REJECTED: "+str(exc),file=sys.stderr)
        sys.exit(2)
