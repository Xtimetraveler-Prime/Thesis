#!/usr/bin/env python3
"""Offline guarded Track A AArch64 Linux/disabled DT/PID1 build.
Uses the exact accepted closed console config and local vendor Git object.
No bitstream, TF-A release, live DT overlay, board access or boot authority.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import struct
import subprocess
import tarfile

import m08_application_stage_native as prior_stage
import m08_option_b_stage_guarded_linux as stage
import m08_application_track_b_linux as prior_scaled
import m08_m085_static_linux_review as linux
import m08_m085_console_review as console
import m08_m085_test4_full_native_pack as old
import m08_m085_qualified_physical_session as q
from m08_m085_boot_integration_review import find_archive,layout,validate_ranges
from m08_m085_protected_dtb_review import parse,regs

POOL="/reserved-memory/nbo1-ddr@7fe00000"
BL31="/reserved-memory/nbo1-bl31@0"
OWNER="/axi/nbc1@a4000000"
WINDOW=(0x7fe00000,0x7ff00000)
DENY=("/cpus/cpu@1","/cpus/cpu@2","/cpus/cpu@3","/firmware/zynqmp-firmware")
def validate_dt(raw):
    nodes,memreserve,_=parse(raw)
    if b"xlnx,zynqmp-sk-kv260-rev2" not in nodes["/"]["compatible"].split(b"\0"):
        raise ValueError("board compatible")
    for n in ("/","/reserved-memory","/axi"):
        if any(nodes[n].get(k)!=struct.pack(">I",2) for k in ("#address-cells","#size-cells")):
            raise ValueError("address/size cells")
    if nodes["/reserved-memory"].get("ranges")!=b"":raise ValueError("reserved translation")
    if any(nodes[n].get("status")!=b"disabled\0" for n in (*DENY,OWNER)):
        raise ValueError("pre-Vivado owner/CPU/firmware must be disabled")
    p=nodes[POOL];o=nodes[OWNER]
    if regs(p)!=[WINDOW] or p.get("no-map")!=b"" or p.get("compatible")!=b"shared-dma-pool\0" or any(
        x in p for x in ("reusable","linux,cma-default","linux,dma-default")):
        raise ValueError("pool shape")
    if regs(nodes[BL31])!=[(0,0x200000)] or nodes[BL31].get("no-map")!=b"":
        raise ValueError("BL31 reservation")
    if regs(o)!=[(0xa4000000,0xa4001000)] or o.get("compatible")!=b"thesis,m08-nbc1-static-owner\0" or any(
        x in o for x in ("iommus","dma-coherent","dma-ranges")):
        raise ValueError("owner shape")
    ph=p.get("phandle")
    if not ph or len(ph)!=4 or ph==bytes(4) or o.get("memory-region")!=ph:
        raise ValueError("pool phandle")
    consumers=[]
    for n,v in nodes.items():
        if v.get("phandle")==ph and n!=POOL:raise ValueError("duplicate phandle")
        r=v.get("memory-region",b"")
        if len(r)%4:raise ValueError("memory-region cells")
        consumers.extend(n for i in range(0,len(r),4) if r[i:i+4]==ph)
    if consumers!=[OWNER]:raise ValueError("not sole consumer")
    memory=[r for n,v in nodes.items() if (n=="/memory" or n.startswith("/memory@")) and
            v.get("status",b"okay\0") in (b"okay\0",b"ok\0") for r in regs(v)]
    reserved=[(n,a,b) for n,v in nodes.items() if n.startswith("/reserved-memory/") for a,b in regs(v)]
    reserved += [("memreserve",a,a+size) for a,size in memreserve]
    for name,bounds in ((POOL,WINDOW),(BL31,(0,0x200000))):
        lo,hi=bounds
        if not any(a<=lo and hi<=b for a,b in memory):raise ValueError("reservation outside RAM")
        if any(n!=name and lo<b and a<hi for n,a,b in reserved):raise ValueError("reservation overlap")
    if any(n.startswith(("/axi/m085@","/axi/npc1@","/reserved-memory/m085-","/reserved-memory/nps1-")) for n in nodes):
        raise ValueError("old Test4 overlay present")
    return memory,[(a,b) for _,a,b in reserved]

def accepted_config(base):
    raw=find_archive(base,"original_console_review.tar.gz",old.CONSOLE_SHA).read_bytes()
    d=q.records(q.exact(raw,old.CONSOLE_SHA,"accepted console original",old.CONSOLE_BYTES))
    if len(d)!=130 or d["owner_revision.txt"].decode().strip()!=old.CONSOLE_REV:
        raise ValueError("console original identity")
    cfg=q.exact(d["resolved.config"],old.CONFIG_SHA,"accepted closed Linux config",41031)
    linux.verify_config(cfg.decode())
    if any("CONFIG_"+n+"=y" not in cfg.decode().splitlines() for n in console.CONSOLE_REQUIRED):
        raise ValueError("console config requirements")
    return cfg

def replay_args(raw,cross):
    line=next((s for s in raw.splitlines() if " -O binary " in s and ":=" in s),None)
    if line is None:raise ValueError("Image objcopy command absent")
    a=shlex.split(line.split(":=",1)[1].strip())
    if (len(a)<5 or Path(a[0]).name!=Path(cross+"objcopy").name or
        a[-2:]!=["vmlinux","arch/arm64/boot/Image"] or any(
        x not in ("-O","binary","-R",".note",".note.gnu.build-id",".comment","-S","--strip-all") for x in a[1:-2])):
        raise ValueError("unexpected Image objcopy command")
    return a[1:-2]

def build(out,base,workload,images,pixels,cross,route_archive):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_authorized":False,"board_access":False,
            "vivado_run":False,"owner_enabled":False,"linux_built":False}
    src=out/"linux";obj=out/"build";obj.mkdir()
    def save(name,data):
        path=receipt/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    def run(args,log,cwd=out,env=None):linux.run(args,cwd,receipt/log,env)
    try:
        for tool in ("git","make","gcc","flex","bison","bc","dtc","fdtoverlay",cross+"gcc",cross+"readelf",cross+"objdump",cross+"objcopy",cross+"ld"):
            if not shutil.which(tool):raise ValueError("missing tool "+tool)
        rev=q.current_revision();save("owner_revision.txt",(rev+"\n").encode())
        for name in ("scripts/m08_option_b_build_guarded_linux.py",*stage.INPUTS):
            raw=(stage.ROOT/name).read_bytes()
            if raw!=q.git_bytes(rev,name):raise ValueError("uncommitted source "+name)
            save("inputs/"+name,raw)
        route_raw=route_archive.read_bytes()
        route_review=stage.review_route(route_raw)
        save("accepted_guarded_route.tar.gz",route_raw)
        save("route_binding.json",(json.dumps(route_review,indent=2)+"\n").encode())
        result["route_binding"]=route_review
        cfg=accepted_config(base);save("accepted.config",cfg)
        original=find_archive(base,"original_static_linux_review.tar.gz",console.PRIOR).parent/"linux"
        run(["git","clone","--no-hardlinks","--no-checkout",original,src],"clone.txt")
        run(["git","checkout","--detach",linux.REV],"checkout.txt",src)
        upstream=prior_stage.check_checkout(src,linux.REV,linux.PINS)
        for name,raw in upstream.items():save("upstream/"+name,raw)
        files,meta=stage.overlay(workload,images,pixels,upstream)
        save("workload.json",(workload/"manifest.json").read_bytes())
        for name,raw in files.items():
            save("effective/"+name,raw)
            if not name.startswith("review/"):
                target=src/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        (obj/".config").write_bytes(cfg)
        env=dict(os.environ)
        for k in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES","KCONFIG_CONFIG","KCONFIG_ALLCONFIG"):env.pop(k,None)
        cmd=["make","-j2","ARCH=arm64","CROSS_COMPILE="+cross,"O="+str(obj)]
        run([cross+"gcc","--version"],"compiler.txt")
        run(cmd+["olddefconfig"],"config.txt",src,env)
        resolved=(obj/".config").read_bytes()
        save("prebuild.config",resolved)
        config_review=prior_scaled.review_config(cfg,resolved,(receipt/"compiler.txt").read_bytes())
        save("config_review.json",(json.dumps(config_review,indent=2)+"\n").encode())
        result["config_review"]=config_review
        run(cmd+["Image"],"kernel_build.txt",src,env)
        log=(receipt/"kernel_build.txt").read_text()
        if not re.search(r"\bCC\s+drivers/misc/nbo1_option_b/m08_option_b_static_owner\.o\b",log) or not re.search(r"\bLD\s+vmlinux\b",log):
            raise ValueError("native owner compile/link missing")
        owner=obj/"drivers/misc/nbo1_option_b/m08_option_b_static_owner.o"
        image=(obj/"arch/arm64/boot/Image").read_bytes()
        for path,name in ((owner,"owner.o"),(obj/"vmlinux","vmlinux"),
                          (obj/"arch/arm64/boot/.Image.cmd","Image.cmd")):
            save(name,path.read_bytes())
        save("Image",image)
        run([cross+"readelf","-h","-sW",owner],"owner_readelf.txt")
        run([cross+"objdump","-dr",owner],"owner_disassembly.txt")
        run([cross+"readelf","-h","-lW","-sW",obj/"vmlinux"],"vmlinux_readelf.txt")
        for name in ("owner_readelf.txt","vmlinux_readelf.txt"):
            text=(receipt/name).read_text()
            if not all(x in text for x in ("AArch64","app_probe","app_capture_read","sysfs_create_bin_file")):
                raise ValueError("linked owner symbols")
        if "cdns_uart_probe" not in (receipt/"vmlinux_readelf.txt").read_text():raise ValueError("UART not linked")
        symbols=stage.check_symbols((receipt/"owner_readelf.txt").read_text(),meta["layout"]["hidden"])
        stage.check_owner_binary(owner.read_bytes())
        save("owner_symbols.json",(json.dumps(symbols,indent=2)+"\n").encode())
        replay=out/"replayed_Image"
        run([cross+"objcopy",*replay_args((receipt/"Image.cmd").read_text(),cross),obj/"vmlinux",replay],"image_replay.txt")
        if replay.read_bytes()!=image or (obj/".config").read_bytes()!=resolved:
            raise ValueError("Image replay/config mismatch")
        result["linux_built"]=True
        run(cmd+[linux.BASE_DTB],"base_dtb_build.txt",src,env)
        vendor=obj/"arch/arm64/boot/dts"/linux.BASE_DTB
        save("vendor_kv260.dtb",vendor.read_bytes())
        overlay=receipt/"review.dtbo";dt=receipt/"application_disabled.dtb"
        run(["dtc","-@","-I","dts","-O","dtb","-o",overlay,receipt/"effective/review/m08_option_b_review.dtso"],"dtc.txt")
        run(["fdtoverlay","-i",vendor,"-o",dt,overlay],"dt_merge.txt")
        memory,reserved=validate_dt(dt.read_bytes())
        run(["dtc","-I","dtb","-O","dts","-o",receipt/"application_disabled.dts",dt],"dt_decompile.txt")
        init=receipt/"init.elf"
        run([cross+"gcc","-Os","-nostdlib","-static","-ffreestanding","-fno-stack-protector",
             "-fno-pie","-no-pie","-Wl,-e,_start","-Wall","-Wextra","-Werror",
             "-DAPP_CAPTURE_BYTES="+str(meta["capture_bytes"]),
             receipt/"effective/review/m08_option_b_console_init.c","-o",init],"init_compile.txt")
        run([cross+"readelf","-h","-lW","-sW",init],"init_readelf.txt")
        run([cross+"objdump","-d",init],"init_disassembly.txt")
        log=(receipt/"init_readelf.txt").read_text()
        init_symbols=stage.check_pid1(log,init.read_bytes())
        save("init_symbols.json",(json.dumps(init_symbols,indent=2)+"\n").encode())
        initrd=console.cpio(init.read_bytes());save("initramfs.cpio",initrd)
        plan=layout(image,dt.read_bytes(),initrd)
        if plan["kernel_entry"]!=0x02000000:raise ValueError("fixed entry")
        plan["dma_reserved"]=[0x7fe00000,0x7ff00000]
        save("boot_layout.json",(json.dumps(plan,indent=2)+"\n").encode())
        used={"kernel":(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
              "dt":plan["dt"],"initrd":plan["initrd"],"bl33":plan["bl33"]}
        validate_ranges(used,memory,reserved)
        save("linux_Image_padded.bin",image+bytes(plan["image_size"]-len(image)))
        run([cross+"gcc","-c","-DM085_KERNEL_ENTRY=0x02000000",
             receipt/"effective/review/m085_linux_entry.S","-o",receipt/"entry.o"],"entry_compile.txt")
        run([cross+"ld","-T",receipt/"effective/review/m085_linux_entry.ld",
             receipt/"entry.o","-o",receipt/"bl33.elf"],"entry_link.txt")
        run([cross+"objcopy","-O","binary",receipt/"bl33.elf",receipt/"bl33.bin"],"entry_binary.txt")
        run([cross+"readelf","-h","-lW",receipt/"bl33.elf"],"entry_readelf.txt")
        if not 0<(receipt/"bl33.bin").stat().st_size<=4096:raise ValueError("BL33 extent")
        prior_scaled.require_config_unchanged(resolved,(obj/".config").read_bytes())
        if any(p.suffix.lower() in (".bit",".pdi",".xsa") for p in out.rglob("*") if p.is_file()):
            raise ValueError("unexpected programming artifact")
        result.update(status="M08_OPTION_B_GUARDED_LINUX_BUILD_ONLY_PASS",layout=meta,boot_spans=used,
                      dt_enabled=False,console_route_final=False,bl31_built=False)
    except Exception as exc:result["error"]=str(exc)
    finally:
        if (obj/".config").is_file():save("resolved.config",(obj/".config").read_bytes())
        save("result.json",(json.dumps(result,indent=2)+"\n").encode())
        save("SHA256SUMS",("".join(q.sha(f.read_bytes())+"  "+f.relative_to(receipt).as_posix()+"\n"
                                   for f in sorted(receipt.rglob("*")) if f.is_file())).encode())
        with tarfile.open(out/"original_option_b_guarded_linux_build.tar.gz","x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/"original_option_b_guarded_linux_build.tar.gz")
    return 0 if result["status"]=="M08_OPTION_B_GUARDED_LINUX_BUILD_ONLY_PASS" else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--workload",type=Path,required=True)
    p.add_argument("--images",type=Path,required=True);p.add_argument("--pixels",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    p.add_argument("--route-archive",type=Path,required=True)
    a=p.parse_args();out=a.out.resolve(strict=True);base=(Path.home()/"Thesis_Evidence/M08").resolve()
    if out.parent!=base or not out.name.startswith("m08_option_b_guarded_linux_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh mktemp evidence directory required")
    return build(out,base,a.workload.resolve(strict=True),a.images,a.pixels,a.cross,a.route_archive)
if __name__=="__main__":raise SystemExit(main())
