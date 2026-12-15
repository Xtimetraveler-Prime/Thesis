#!/usr/bin/env python3
"""Review an original CPU-only kernel build receipt, never load a module."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from m08_m085_override_diff import need

SOURCE_BLOBS={
    "Kbuild.pool_check_v2":"0e3c712789eaa991502c85131cd0f9461be90a9e",
    "m08_m085_pool_check_v2.c":"6aa0defaa7d936a039c846c0f1040523e1caa455",
    "m08_m085_dma_contract.h":"c62ceb1ba3bc65af0dd1d603b5f75c34ea7e93cf",
    "m08_m085_reserved_pool_contract.h":"9bd7a0f3dd68975aeae695c318a998c6a2467a22",
    "compile_m08_m085_pool_check_v2_board.sh":"c90839c4cc0c26752fabfc429dfe0cc0bb1f8b53",
}
REPORTS={"00_context.txt","01_compiler.txt","02_kernel_inputs_sha256.txt","03_stdout.txt",
         "04_stderr.txt","05_exit.txt","06_elf.txt","07_modinfo.txt","m08_m085_pool_check_v2.ko"}
EXPECTED=REPORTS|{"input/"+n for n in SOURCE_BLOBS}

def git_blob(b):return hashlib.sha1(("blob %d\0"%len(b)).encode()+b).hexdigest()
def file_at(root,name):
    p=root/name
    need(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve()),"unsafe/missing receipt file "+name)
    return p
def ledger(root):
    need(root.is_dir() and not root.is_symlink(),"not a receipt directory")
    need(not (root/"input").is_symlink(),"input directory symlink")
    entries={}
    for line in file_at(root,"99_evidence_sha256.txt").read_text().splitlines():
        m=re.fullmatch(r"([a-f0-9]{64})  (?:\./)?([A-Za-z0-9_./-]+)",line)
        need(m is not None,"malformed receipt ledger")
        h,n=m.groups()
        need(n in EXPECTED and n not in entries,"unexpected or duplicate ledger name "+n)
        p=file_at(root,n)
        need(hashlib.sha256(p.read_bytes()).hexdigest()==h,"hash mismatch "+n)
        entries[n]=h
    need(set(entries)==EXPECTED,"incomplete compile receipt")
    for n,h in SOURCE_BLOBS.items():
        need(git_blob(file_at(root,"input/"+n).read_bytes())==h,"source revision mismatch "+n)
    return entries
def review(root):
    entries=ledger(root)
    ctx=file_at(root,"00_context.txt").read_text().splitlines()
    need(ctx==["kernel=6.8.0-1036-xilinx","architecture=aarch64","scope=CPU_ONLY_POOL_V2_BUILD_NO_LOAD"],"wrong kernel compile scope")
    need(file_at(root,"05_exit.txt").read_text().strip()=="make_exit_status=0","build did not succeed")
    need(file_at(root,"02_kernel_inputs_sha256.txt").read_text().splitlines()==[
        "d0937ab5ab55818252854b3b91d291148c89011e4e5d9f4e2cc134e4c3d9610f  /lib/modules/6.8.0-1036-xilinx/build/.config",
        "860c5609e229079a4836ec694447b89c9aa8ac42c26c0f1f5672d859f8cd1de1  /lib/modules/6.8.0-1036-xilinx/build/Module.symvers"],"kernel input revision mismatch")
    ko=file_at(root,"m08_m085_pool_check_v2.ko")
    def readelf(*args):
        return subprocess.run(["readelf",*args,str(ko)],check=True,capture_output=True,text=True).stdout
    head=readelf("-h")
    need(re.search(r"Machine:\s+AArch64",head) and re.search(r"Type:\s+REL\b",head),"wrong module ELF")
    info=readelf("-p",".modinfo")
    need("vermagic=6.8.0-1036-xilinx " in info,"wrong module vermagic")
    need("name=m08_m085_pool_check_v2" in info,"wrong module version")
    need("alias=" not in info,"unexpected automatic driver alias")
    sym=readelf("-Ws")
    names={line.split()[-1] for line in sym.splitlines() if line.strip() and re.match(r"\s*\d+:",line)}
    for n in ("pool_probe","init_module","cleanup_module","of_reserved_mem_device_init_by_idx","of_reserved_mem_device_release","of_reserved_mem_lookup","dma_alloc_attrs","dma_free_attrs","dma_set_mask","dma_set_coherent_mask"):
        need(n in names,"missing actual compiled symbol "+n)
    need("__platform_driver_probe" in names or "platform_driver_probe" in names,"missing probe registration path")
    need(not names.intersection({"ioremap","devm_ioremap_resource","devm_platform_ioremap_resource","remap_pfn_range"}),"unexpected MMIO/user mapping reference")
    return {"status":"CPU_ONLY_POOL_V2_NATIVE_BUILD_RECEIPT_CONSISTENT_NOT_LOADED",
            "source_revision":"m085-pool-v2","source_blobs":SOURCE_BLOBS,"verified_files":len(entries),
            "module_sha256":entries[ko.name],"module_bytes":ko.stat().st_size,
            "physical_dma_allowed":False,"module_load_authorized":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("run_dir",type=Path)
    a=p.parse_args()
    try:print(json.dumps(review(a.run_dir),indent=2,sort_keys=True))
    except (ValueError,OSError,subprocess.CalledProcessError) as e:
        print("POOL_CHECK_BUILD_RECEIPT_REJECTED: "+str(e),file=sys.stderr);sys.exit(2)
