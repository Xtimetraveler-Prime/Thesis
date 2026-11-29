#!/usr/bin/env python3
"""Streamed to KV260: read-only live platform metadata, never MMIO or DMA."""
import json
import os
from pathlib import Path
import platform
import re
import shutil

DT=Path("/sys/firmware/devicetree/base")
PROPS=("compatible","status","#address-cells","#size-cells","reg","ranges",
       "dma-ranges","dma-coherent","iommus","iommu-map","iommu-map-mask",
       "#iommu-cells","memory-region","memory-region-names","phandle",
       "linux,phandle","no-map","reusable","linux,cma-default",
       "linux,dma-default","size","alignment","alloc-ranges")
MAX_NODES=4096
MAX_PROPERTY=65536

def read_prop(p):
    try:
        with p.open("rb") as h:
            v=h.read(MAX_PROPERTY+1)
        if len(v)>MAX_PROPERTY:
            raise ValueError("property exceeds limit: "+str(p))
        return v.hex()
    except FileNotFoundError:
        return None
    except PermissionError:
        return {"unavailable":"permission"}

def tree(root):
    nodes={}
    for directory,dirs,files in os.walk(root,followlinks=False):
        dirs.sort()
        path=Path(directory)
        if len(nodes)>=MAX_NODES:
            raise ValueError("DT node limit exceeded")
        name="/"+str(path.relative_to(root))
        if name=="/.":
            name="/"
        props={}
        for key in PROPS:
            if key in files:
                props[key]=read_prop(path/key)
        nodes[name]=props
    return nodes

def read_text(path,limit=262144):
    try:
        with Path(path).open("rb") as h:
            b=h.read(limit+1)
        return {"text":b[:limit].decode("utf-8","replace"),"truncated":len(b)>limit}
    except OSError as e:
        return {"unavailable":str(e)}

def link(p):
    try:
        return os.readlink(p)
    except OSError:
        return None

def inventory():
    model=(DT/"model").read_bytes().rstrip(b"\0").decode("utf-8","replace")
    if "KV260" not in model or platform.machine()!="aarch64":
        raise ValueError("unexpected board or architecture")
    release=platform.release()
    if not re.fullmatch(r"[A-Za-z0-9._+-]+",release):
        raise ValueError("unexpected kernel release")
    build=Path("/lib/modules")/release/"build"
    devices=[]
    for p in sorted(Path("/sys/bus/platform/devices").glob("*")):
        if len(devices)>=4096:
            raise ValueError("platform device limit exceeded")
        devices.append({"name":p.name,"of_node":link(p/"of_node"),
                        "driver":link(p/"driver"),"iommu_group":link(p/"iommu_group"),
                        "resource":read_text(p/"resource",16384),
                        "dma_mask_bits":read_text(p/"dma_mask_bits",128),
                        "coherent_dma_mask_bits":read_text(p/"coherent_dma_mask_bits",128)})
    return {"schema":"m085-platform-observation-v1","model":model,
            "kernel_release":release,"architecture":platform.machine(),
            "page_size":os.sysconf("SC_PAGE_SIZE"),
            "dt_nodes":tree(DT),"iomem":read_text("/proc/iomem"),
            "cmdline":read_text("/proc/cmdline",8192),
            "fpga_state":read_text("/sys/class/fpga_manager/fpga0/state",128),
            "iommu_groups":sorted(p.name for p in Path("/sys/kernel/iommu_groups").glob("*")),
            "platform_devices":devices,"headers":{"build":str(build),
                "makefile":(build/"Makefile").is_file(),
                "config":(build/".config").is_file(),
                "module_symvers":(build/"Module.symvers").is_file(),
                "make":bool(shutil.which("make")),"gcc":bool(shutil.which("gcc"))},
            "scope":"READ_ONLY_NO_MMIO_NO_DMA_NO_PLATFORM_RELEASE"}

if __name__=="__main__":
    print(json.dumps(inventory(),sort_keys=True,indent=2))
