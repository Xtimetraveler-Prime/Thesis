#!/usr/bin/env python3
"""Pinned Linux static owner and disabled review DTB. Offline cross-build only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

ROOT=Path(__file__).resolve().parents[1]
TAG="xlnx_rebase_v6.12_LTS_2025.2"
REV="31626ef92ff11f9d3dee01926720572666fcc65a"
BASE_DTB="xilinx/zynqmp-sm-k26-revA-sck-kv-g-revB.dtb"
PINS={
    "arch/arm64/boot/dts/xilinx/zynqmp.dtsi":"2fa52f778b20d89b18ff940f6c61ee23d29d49b8",
    "arch/arm64/boot/dts/xilinx/zynqmp-sm-k26-revA.dts":"66edb66f5e62c21b468d83dc0d57163b2c215540",
    "arch/arm64/boot/dts/xilinx/zynqmp-sck-kv-g-revB.dtso":"a4ae37ebaccf6f8eb39da938ab388c3dcbd087cc",
    "drivers/misc/Makefile":"7d3ea54d58b721f3ab6b75c8861a496bde6f0a4b",
    "include/linux/arm-smccc.h":"67f6fdf2e7cd846ed599a32400e94af287509d07",
    "include/linux/sysfs.h":"c4e64dc112063f7cb89bf66059d0338716089e87",
    "include/linux/dma-direct.h":"d7e30d4f7503a898a456df8eedf6a2cd284c35ff",
    "drivers/of/of_reserved_mem.c":"45445a1600a968be354efd8838aa3e192c7b4a8a",
}
KERNEL_FILES=("m08_m085_static_capture.h","m08_m085_static_smc.h","m08_m085_static_owner.c","m085_static_review.config","m085_static_review.dtso",
    "m08_m085_reserved_pool_contract.h","m08_m085_dma_contract.h","m08_m085_inference_session.h",
    "m08_m085_commission_session.h","m08_m085_commission_adapter.h","m08_m085_powered_owner.h",
    "m08_m085_powered_commission.h","m08_m085_powered_linux_backend.h")
SCRIPTS=("m08_m085_static_linux_review.py","m08_m085_commission_capture.py","m08_m085_inference_capture.py",
    "m08_paged_m06_lif_fixture.py","m08_d3d2c_m06_vectors.py","m08_d3d2d_event_vectors.py",
    "m06_g3_3_m02_m03_owner_vectors.py","m06_generate_paged_lif16_vectors.py")
REQUIRED=("ARM64","ARCH_ZYNQMP","ARM64_4K_PAGES","OF","OF_RESERVED_MEM","DMA_DECLARE_COHERENT","ARM_PSCI_FW","SYSFS")
DENIED=("MODULES","OF_DYNAMIC","OF_OVERLAY","KEXEC","KEXEC_FILE","HIBERNATION","SUSPEND",
    "CPU_IDLE","CPU_FREQ","HOTPLUG_CPU","DEVMEM","DEVPORT","UIO","VFIO","FPGA","REMOTEPROC",
    "DEBUG_FS","BPF_SYSCALL","ZYNQMP_FIRMWARE","ZYNQMP_FIRMWARE_SECURE","ZYNQMP_POWER")

def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def verify_config(s):
    cfg=dict(line.split("=",1) for line in s.splitlines() if line.startswith("CONFIG_") and "=" in line)
    bad=[k for k in REQUIRED if cfg.get("CONFIG_"+k)!="y"]
    bad += [k for k in DENIED if cfg.get("CONFIG_"+k,"n")!="n"]
    if bad:raise RuntimeError("resolved kernel configuration mismatch: "+", ".join(bad))

def run(args,cwd,log,env=None):
    with log.open("xb") as f:
        f.write((json.dumps([str(a) for a in args])+"\n").encode());f.flush()
        rc=subprocess.run([str(a) for a in args],cwd=cwd,stdout=f,stderr=subprocess.STDOUT,env=env).returncode
        f.write(("\nexit="+str(rc)+"\n").encode())
    if rc:raise RuntimeError("command failed: "+log.name+" exit="+str(rc))

def validate_dtb(dtb,receipt):
    def get(node,prop,typ="s"):
        return subprocess.check_output(["fdtget","-t",typ,str(dtb),node,prop],text=True).strip()
    def children(node):
        return subprocess.check_output(["fdtget","-l",str(dtb),node],text=True).splitlines()
    def props(node):
        return subprocess.check_output(["fdtget","-p",str(dtb),node],text=True).splitlines()
    pool="/reserved-memory/m085-ddr-pool@7fef0000"
    bl31="/reserved-memory/m085-bl31@0"
    owner="/axi/m085@a4000000"
    if "xlnx,zynqmp-sk-kv260-rev2" not in get("/","compatible").split():
        raise RuntimeError("wrong board DT")
    for node,expected in ((pool,[0,0x7fef0000,0,0x10000]),(bl31,[0,0,0,0x200000]),(owner,[0,0xa4000000,0,0x1000])):
        if [int(x,16) for x in get(node,"reg","x").split()]!=expected:
            raise RuntimeError("wrong DT register range: "+node)
    if get(pool,"compatible")!="shared-dma-pool" or get(owner,"compatible")!="thesis,m08-m085-powered-owner":
        raise RuntimeError("wrong pool or owner compatible")
    if "no-map" not in props(pool) or "no-map" not in props(bl31) or set(props(pool))&{"reusable","linux,cma-default","linux,dma-default"}:
        raise RuntimeError("unsafe reserved memory property")
    if get(owner,"memory-region","x")!=get(pool,"phandle","x"):
        raise RuntimeError("owner pool phandle mismatch")
    if set(props(owner))&{"dma-coherent","iommus","dma-ranges","power-domains"}:
        raise RuntimeError("unexpected owner bus configuration")
    for node in (owner,"/cpus/cpu@1","/cpus/cpu@2","/cpus/cpu@3","/firmware/zynqmp-firmware"):
        if get(node,"status")!="disabled":raise RuntimeError("review node not disabled: "+node)
    # Reserved-memory ranges may not intersect either new carveout.
    for name in children("/reserved-memory"):
        node="/reserved-memory/"+name
        if node in (pool,bl31):continue
        if "reg" not in props(node):raise RuntimeError("unresolved dynamic reservation "+node)
        words=[int(x,16) for x in get(node,"reg","x").split()]
        if len(words)%4:raise RuntimeError("unexpected reserved-memory cells")
        for a,b,c,d in zip(words[0::4],words[1::4],words[2::4],words[3::4]):
            lo=(a<<32)|b;hi=lo+((c<<32)|d)
            if any(lo<end and hi>start for start,end in ((0,0x200000),(0x7fef0000,0x7ff00000))):
                raise RuntimeError("overlapping reservation "+node)
    (receipt/"dt_review.json").write_text(json.dumps({"owner_disabled":True,"pool":pool,"bl31":bl31,
        "pool_base":0x7fef0000,"pool_bytes":65536,"physical_release":False},indent=2)+"\n")

def build(out,cross):
    receipt=out/"receipt";receipt.mkdir()
    src=out/"linux";obj=out/"build";obj.mkdir()
    result={"status":"INCOMPLETE","linux_revision":REV,"config_verified":False,"owner_compiled":False,
            "dt_verified":False,"image_linked":False,"physical_release":False,"arm_enabled":False}
    try:
        tools=("git","make","gcc","flex","bison","bc","dtc","fdtoverlay","fdtget",cross+"gcc",cross+"readelf")
        paths={n:shutil.which(n) for n in tools}
        (receipt/"tool_paths.json").write_text(json.dumps(paths,indent=2)+"\n")
        if not all(paths.values()):
            missing=", ".join(k for k,v in paths.items() if not v)
            raise RuntimeError("missing tool(s): "+missing+
                "; PC prerequisites: build-essential gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu flex bison bc device-tree-compiler libssl-dev libelf-dev")
        run([cross+"gcc","--version"],out,receipt/"compiler.txt")
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        paths=["kernel/"+p for p in KERNEL_FILES]+["scripts/"+p for p in SCRIPTS]
        # Preserve all tracked Python oracle modules to reproduce the input.
        tracked=subprocess.check_output(["git","ls-files","src"],cwd=ROOT,text=True).splitlines()
        # git ls-files from subdirectory returns paths relative to ROOT.
        paths+= [p for p in tracked if p.endswith(".py")]
        snap=receipt/"inputs"
        for path in sorted(set(paths)):
            data=(ROOT/path).read_bytes()
            committed=subprocess.check_output(["git","show",f"{rev}:Neuromorphic_Accelerator/v1/{path}"],cwd=ROOT)
            if data!=committed:raise RuntimeError("uncommitted source "+path)
            dest=snap/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        run([sys.executable,snap/"scripts/m08_m085_commission_capture.py","export-input",receipt/"workload"],
            out,receipt/"input_generation.txt",dict(os.environ,PYTHONDONTWRITEBYTECODE="1"))
        workload=(receipt/"workload/commission_input.bin").read_bytes()
        if len(workload)!=65536:raise RuntimeError("commission input length")
        header="static const unsigned char m085_review_input[65536] = {\n"
        header+="\n".join(",".join("0x%02x"%v for v in workload[i:i+16])+"," for i in range(0,len(workload),16))
        header+="\n};\n"
        (receipt/"m085_review_input.h").write_text(header)
        run(["git","clone","--depth","1","--branch",TAG,"https://github.com/Xilinx/linux-xlnx.git",src],
            out,receipt/"clone.txt")
        if subprocess.check_output(["git","rev-parse","HEAD"],cwd=src,text=True).strip()!=REV:
            raise RuntimeError("pinned Linux tag mismatch")
        for path,want in PINS.items():
            data=(src/path).read_bytes()
            if blob(data)!=want:raise RuntimeError("vendor blob mismatch "+path)
            dest=receipt/"upstream"/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        dest=src/"drivers/misc/m085_review";dest.mkdir()
        for p in KERNEL_FILES:
            if p.endswith((".h",".c")):shutil.copyfile(snap/"kernel"/p,dest/p)
        shutil.copyfile(receipt/"m085_review_input.h",dest/"m085_review_input.h")
        (dest/"Makefile").write_text("obj-y += m08_m085_static_owner.o\n")
        with (src/"drivers/misc/Makefile").open("a") as f:f.write("\nobj-y += m085_review/\n")
        shutil.copyfile(src/"drivers/misc/Makefile",receipt/"patched_misc_Makefile")
        shutil.copyfile(dest/"Makefile",receipt/"owner_Makefile")
        env=dict(os.environ)
        for k in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES","KCONFIG_CONFIG","KCONFIG_ALLCONFIG"):
            env.pop(k,None)
        cmd=["make","-j2","ARCH=arm64","CROSS_COMPILE="+cross,"O="+str(obj)]
        run(cmd+["allnoconfig"],src,receipt/"config.txt",dict(env,KCONFIG_ALLCONFIG=str(snap/"kernel/m085_static_review.config")))
        verify_config((obj/".config").read_text())
        result["config_verified"]=True
        run(cmd+["drivers/misc/m085_review/m08_m085_static_owner.o"],src,receipt/"owner_compile.txt",env)
        owner=obj/"drivers/misc/m085_review/m08_m085_static_owner.o"
        shutil.copyfile(owner,receipt/"static_owner.o")
        run([cross+"readelf","-h","-sW",owner],out,receipt/"owner_readelf.txt")
        if not all(n in (receipt/"owner_readelf.txt").read_text() for n in ("m085_static_probe","m085_capture_read","sysfs_create_bin_file")):raise RuntimeError("owner/capture symbol missing")
        result["owner_compiled"]=True
        run(cmd+[BASE_DTB],src,receipt/"base_dtb_build.txt",env)
        base=obj/"arch/arm64/boot/dts"/BASE_DTB
        shutil.copyfile(base,receipt/"vendor_kv260.dtb")
        run(["dtc","-@","-I","dts","-O","dtb","-o",receipt/"review.dtbo",snap/"kernel/m085_static_review.dtso"],
            out,receipt/"review_overlay_compile.txt")
        final=receipt/"m085_static_review.dtb"
        run(["fdtoverlay","-i",base,"-o",final,receipt/"review.dtbo"],out,receipt/"offline_dtb_merge.txt")
        validate_dtb(final,receipt)
        run(["dtc","-I","dtb","-O","dts","-o",receipt/"m085_static_review.realized.dts",final],out,receipt/"dtb_decompile.txt")
        result["dt_verified"]=True
        run(cmd+["Image"],src,receipt/"kernel_build.txt",env)
        run([cross+"readelf","-h","-sW",obj/"vmlinux"],out,receipt/"vmlinux_readelf.txt")
        text=(receipt/"vmlinux_readelf.txt").read_text()
        if "AArch64" not in text or "m085_static_probe" not in text or "m085_static_driver" not in text or "m085_capture_read" not in text:
            raise RuntimeError("static owner not linked into AArch64 vmlinux")
        verify_config((obj/".config").read_text())
        for p in (obj/"vmlinux",obj/"arch/arm64/boot/Image"):
            shutil.copyfile(p,receipt/p.name)
        result["image_linked"]=True
        result["status"]="STATIC_LINUX_BUILD_ONLY_PASS"
    except Exception as exc:
        result["error"]=str(exc)
    finally:
        if (obj/".config").is_file():shutil.copyfile(obj/".config",receipt/"resolved.config")
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix()
              for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(rows)+"\n")
        with tarfile.open(out/"original_static_linux_review.tar.gz","x:gz") as a:a.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2));print(out/"original_static_linux_review.tar.gz")
    return 0 if result["image_linked"] else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args();out=a.out.resolve(strict=True)
    if out.parent!=(Path.home()/"Thesis_Evidence/M08").resolve() or not out.name.startswith("m08_m085_static_linux_review_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh mktemp directory under ~/Thesis_Evidence/M08 required")
    return build(out,a.cross)
if __name__=="__main__":sys.exit(main())
