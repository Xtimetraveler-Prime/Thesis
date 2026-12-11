#!/usr/bin/env python3
"""Read-only KV260 platform inventory. No MMIO, allocation, configuration or authority claim."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

DEVICE="/sys/bus/platform/devices/a4000000.m085"
DT="/sys/firmware/devicetree/base"
NODE=DT+"/axi/m085@a4000000"
POOL=DT+"/reserved-memory/m085-ddr-pool@7fef0000"
PATHS={
    "model":DT+"/model","compatible":DT+"/compatible",
    "boot_id":"/proc/sys/kernel/random/boot_id","cmdline":"/proc/cmdline",
    "iomem":"/proc/iomem","modules":"/proc/modules",
    "modules_disabled":"/proc/sys/kernel/modules_disabled",
    "kexec_disabled":"/proc/sys/kernel/kexec_load_disabled",
    "lockdown":"/sys/kernel/security/lockdown",
    "fdt":"/sys/firmware/fdt","root_address_cells":DT+"/#address-cells",
    "root_size_cells":DT+"/#size-cells",
    "axi_address_cells":DT+"/axi/#address-cells",
    "axi_size_cells":DT+"/axi/#size-cells",
    "axi_ranges":DT+"/axi/ranges","axi_dma_ranges":DT+"/axi/dma-ranges",
    "node_reg":NODE+"/reg","node_compatible":NODE+"/compatible",
    "node_status":NODE+"/status","node_memory_region":NODE+"/memory-region",
    "node_iommus":NODE+"/iommus","node_dma_coherent":NODE+"/dma-coherent",
    "node_dma_ranges":NODE+"/dma-ranges",
    "reserved_ranges":DT+"/reserved-memory/ranges",
    "reserved_address_cells":DT+"/reserved-memory/#address-cells",
    "reserved_size_cells":DT+"/reserved-memory/#size-cells",
    "pool_reg":POOL+"/reg","pool_compatible":POOL+"/compatible",
    "pool_phandle":POOL+"/phandle","pool_no_map":POOL+"/no-map",
    "pool_reusable":POOL+"/reusable",
    "device_resource":DEVICE+"/resource","device_modalias":DEVICE+"/modalias",
    "device_uevent":DEVICE+"/uevent",
}
META={
    "dev_mem":"/dev/mem","dev_kmem":"/dev/kmem","dev_port":"/dev/port",
    "device_driver":DEVICE+"/driver","device_iommu_group":DEVICE+"/iommu_group",
    "device_of_node":DEVICE+"/of_node",
    "fpga_manager":"/sys/class/fpga_manager","fpga_region":"/sys/class/fpga_region",
    "overlays":"/sys/kernel/config/device-tree/overlays",
    "uio":"/sys/class/uio","vfio":"/dev/vfio","iommu_groups":"/sys/kernel/iommu_groups",
}
CONFIG_KEYS=("CONFIG_DEVMEM","CONFIG_STRICT_DEVMEM","CONFIG_IO_STRICT_DEVMEM",
             "CONFIG_DEVKMEM","CONFIG_DEVPORT","CONFIG_UIO","CONFIG_VFIO",
             "CONFIG_MODULES","CONFIG_MODULE_SIG_FORCE","CONFIG_SECURITY_LOCKDOWN_LSM",
             "CONFIG_FPGA","CONFIG_FPGA_MGR_ZYNQMP_FPGA","CONFIG_OF_OVERLAY",
             "CONFIG_CONFIGFS_FS","CONFIG_IOMMU_API","CONFIG_ARM_SMMU","CONFIG_KEXEC")

def digest(data):return hashlib.sha256(data).hexdigest()

def read_one(root,path):
    try:
        return (root/path.lstrip("/")).read_bytes(),None
    except OSError as exc:
        return None,{"status":"UNAVAILABLE","errno":exc.errno}

def meta_one(root,path):
    p=root/path.lstrip("/")
    try:
        st=p.lstat()
        result={"status":"OBSERVED","mode":stat.filemode(st.st_mode),"uid":st.st_uid,"gid":st.st_gid}
        if p.is_symlink():result["link"]=os.readlink(p)
        if p.is_dir():result["entries"]=sorted(x.name for x in p.iterdir())
        return result
    except OSError as exc:
        return {"status":"UNAVAILABLE","errno":exc.errno}

def collect(root,out,kernel,identity):
    records={}
    for key,path in PATHS.items():
        data,err=read_one(root,path)
        if err:
            records[key]={"path":path,**err}
            continue
        name="observed/"+key+".bin"
        (out/name).write_bytes(data)
        records[key]={"path":path,"status":"OBSERVED","bytes":len(data),
                      "sha256":digest(data),"file":name}
    config,err=read_one(root,f"/lib/modules/{kernel}/build/.config")
    if err:
        records["kernel_config"]=err
    else:
        # Preserve the hash of the entire configuration, but only retain
        # security-relevant lines, with unset distinguished from unavailable.
        lines=config.decode(errors="replace").splitlines()
        selected={key:next((s for s in lines if s.startswith(key+"=") or
                       s=="# "+key+" is not set"),"NOT_LISTED") for key in CONFIG_KEYS}
        records["kernel_config"]={"status":"OBSERVED","full_sha256":digest(config),"selected":selected}
    meta={key:{"path":path,**meta_one(root,path)} for key,path in META.items()}
    # Record only manager state/flags, never firmware writes or MMIO.
    for name in meta.get("fpga_manager",{}).get("entries",[]):
        if re.fullmatch(r"fpga[0-9]+",name):
            for attr in ("state","flags","name"):
                key="manager_"+name+"_"+attr
                path="/sys/class/fpga_manager/"+name+"/"+attr
                data,err=read_one(root,path)
                if err:records[key]={"path":path,**err}
                else:
                    leaf="observed/"+key+".bin";(out/leaf).write_bytes(data)
                    records[key]={"path":path,"status":"OBSERVED","bytes":len(data),"sha256":digest(data),"file":leaf}
    result={"schema":"m08-m085-platform-authority-inventory-v1","identity":identity,
            "records":records,"metadata":meta,"physical_mmio_accessed":False,
            "physical_dma_allowed":False,"physical_programming_authorized":False,
            "control_route_verified":False,"driver_bound_verified":False,
            "physical_drain_verified":False,
            "limitations":["normal-user permission failures are not evidence of absence",
                "DT and kernel metadata are not live AFI/XMPU/XPPU register evidence",
                "AxPROT provenance, exclusive bus ownership and cold-reset lifetime remain unverified"]}
    (out/"inventory.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    return result

def ledger(out):
    with (out/"99_evidence_sha256.txt").open("x") as f:
        for path in sorted(out.rglob("*")):
            if path.is_file() and path.name!="99_evidence_sha256.txt":
                f.write(digest(path.read_bytes())+"  "+path.relative_to(out).as_posix()+"\n")

def verify(out):
    def need(ok,msg):
        if not ok:raise ValueError(msg)
    need(out.is_dir() and not out.is_symlink(),"bad receipt directory")
    rows={}
    for line in (out/"99_evidence_sha256.txt").read_text().splitlines():
        sha,name=line.split("  ",1)
        need(re.fullmatch(r"[a-zA-Z0-9_./-]+",name) and not name.startswith("/") and
             ".." not in Path(name).parts and Path(name).as_posix()==name and name not in rows,
             "unsafe or duplicate ledger path")
        p=out
        for part in Path(name).parts:
            p=p/part;need(not p.is_symlink(),"symlink in receipt")
        need(p.is_file() and digest(p.read_bytes())==sha,"digest mismatch: "+name)
        rows[name]=sha
    need(set(rows)=={p.relative_to(out).as_posix() for p in out.rglob("*")
          if p.is_file() and p.name!="99_evidence_sha256.txt"},"file-set mismatch")
    result=json.loads((out/"inventory.json").read_text())
    need(result["schema"]=="m08-m085-platform-authority-inventory-v1","wrong schema")
    need(rows.get("collector_source.py")==digest(Path(__file__).read_bytes()),"collector source mismatch")
    for key in ("physical_mmio_accessed","physical_dma_allowed","physical_programming_authorized",
                "control_route_verified","driver_bound_verified","physical_drain_verified"):
        need(result[key] is False,"inventory cannot grant authority")
    need(set(PATHS)<=set(result["records"]) and set(META)==set(result["metadata"]),"missing inventory fields")
    for rec in result["records"].values():
        if "file" in rec:
            need(rows.get(rec["file"])==rec["sha256"] and
                 (out/rec["file"]).stat().st_size==rec["bytes"],"observation mismatch")
    return {"status":"READ_ONLY_INVENTORY_VERIFIED_NOT_AUTHORITY","files_sha256_verified":len(rows),
            "observed":sum(r["status"]=="OBSERVED" for r in result["records"].values()),
            "unavailable":sum(r["status"]=="UNAVAILABLE" for r in result["records"].values()),
            "physical_dma_allowed":False}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--review",type=Path)
    args=ap.parse_args()
    if args.review:
        print(json.dumps(verify(args.review),indent=2));return 0
    u=os.uname()
    if os.geteuid()==0 or u.machine!="aarch64" or u.release!="6.8.0-1036-xilinx":
        raise ValueError("run as normal user on exact KV260 kernel")
    model=(Path(DT)/"model").read_bytes()
    if b"KV260" not in model:raise ValueError("unexpected board model")
    out=Path(tempfile.mkdtemp(prefix="m085_authority_inventory_",dir=Path.home()))
    (out/"observed").mkdir()
    print("M085_AUTHORITY_INVENTORY_DIR="+str(out),flush=True)
    (out/"collector_source.py").write_bytes(Path(__file__).read_bytes())
    collect(Path("/"),out,u.release,{"kernel":u.release,"architecture":u.machine,
                                   "uid":os.geteuid(),"scope":"READ_ONLY_NO_MMIO"})
    ledger(out)
    print(json.dumps(verify(out),indent=2));return 0
if __name__=="__main__":
    try:sys.exit(main())
    except (OSError,ValueError,KeyError) as exc:
        print("M085_AUTHORITY_INVENTORY_REJECTED: "+str(exc),file=sys.stderr);sys.exit(2)
