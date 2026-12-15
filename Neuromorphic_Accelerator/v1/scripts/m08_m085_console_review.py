#!/usr/bin/env python3
"""Offline console-capable PS/FSBL and minimal Linux PID1 review. No boot/program."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import zipfile

from m08_m085_native_boot_review import RTL, collect, run
import m08_m085_static_linux_review as linux

ROOT=Path(__file__).resolve().parents[1]
PRIOR="8a966abee3fa3dceb792bc05c08b73072c549524149e85981e5bc580549bbb80"
PRIOR_REV="dbf63016f3d5d1465efa6ad1e4141c1a8723ab37"
INPUTS=["rtl/m08/"+p for p in RTL]+["rtl/m08_d3c_fabric_por.v",
    "scripts/m08_m085_native_console.tcl","scripts/m08_m085_native_boot_review.py",
    "scripts/m08_m085_pmu_patch.py","scripts/m08_m085_vitis_boot_review.py",
    "scripts/m08_m085_static_linux_review.py","scripts/m08_m085_console_review.py",
    "kernel/m085_console_init.c","kernel/m085_console_review.config"]
CONSOLE_REQUIRED=("BINFMT_ELF","TTY","SERIAL_XILINX_PS_UART","SERIAL_XILINX_PS_UART_CONSOLE","COMMON_CLK","BLK_DEV_INITRD")
UART="/axi/serial@ff010000"

def sha(data):return hashlib.sha256(data).hexdigest()

def cpio(init):
    """Deterministic newc: no shell, no executable other than PID1."""
    out=bytearray()
    entries=[("dev",stat.S_IFDIR|0o755,b"",0,0),
             ("dev/console",stat.S_IFCHR|0o600,b"",5,1),
             ("sys",stat.S_IFDIR|0o755,b"",0,0),
             ("init",stat.S_IFREG|0o755,init,0,0),
             ("TRAILER!!!",0,b"",0,0)]
    for i,(name,mode,data,major,minor) in enumerate(entries,1):
        n=name.encode()+b"\0"
        fields=(i,mode,0,0,2 if stat.S_ISDIR(mode) else 1,0,len(data),0,0,major,minor,len(n),0)
        out+=b"070701"+b"".join(f"{v:08x}".encode() for v in fields)+n
        out+=b"\0"*(-len(out)%4);out+=data;out+=b"\0"*(-len(out)%4)
    return bytes(out)

def decode_capture(log):
    """Accept exactly one full framed capture; reject truncated/duplicate/extra data."""
    lines=log.replace("\r","").splitlines()
    start=[i for i,l in enumerate(lines) if l=="M085_CAPTURE_BEGIN bytes=66048"]
    end=[i for i,l in enumerate(lines) if l=="M085_CAPTURE_END"]
    if len(start)!=1 or len(end)!=1 or end[0]-start[0]!=1033:
        raise ValueError("no unique complete capture frame")
    rows=lines[start[0]+1:end[0]]
    if any(not re.fullmatch("[0-9a-f]{128}",row) for row in rows):
        raise ValueError("malformed capture row")
    data=bytes.fromhex("".join(rows))
    if len(data)!=66048:raise ValueError("capture size")
    return data

def verify_prior(prior,receipt):
    archive=prior/"original_static_linux_review.tar.gz"
    if sha(archive.read_bytes())!=PRIOR:raise RuntimeError("prior Linux archive not accepted original")
    src=prior/"linux";obj=prior/"build"
    with tarfile.open(archive,"r:gz") as a:
        def get(name):
            m=a.getmember("receipt/"+name)
            if not m.isfile():raise RuntimeError("nonregular prior member")
            return a.extractfile(m).read()
        if get("owner_revision.txt").decode().strip()!=PRIOR_REV:raise RuntimeError("prior owner revision")
        for path,name in ((obj/".config","resolved.config"),(obj/"vmlinux","vmlinux"),(obj/"arch/arm64/boot/Image","Image")):
            if path.read_bytes()!=get(name):raise RuntimeError("prior build changed: "+name)
        if subprocess.check_output(["git","rev-parse","HEAD"],cwd=src,text=True).strip()!=linux.REV:
            raise RuntimeError("prior Linux source revision changed")
        tracked=subprocess.check_output(["git","diff","--name-only","HEAD"],cwd=src,text=True).splitlines()
        if tracked!=["drivers/misc/Makefile"] or (src/tracked[0]).read_bytes()!=get("patched_misc_Makefile"):
            raise RuntimeError("unexpected prior tracked source changes")
        # Check exact added source files; no extra untracked kernel source.
        dest=src/"drivers/misc/m085_review"
        expected={"Makefile":get("owner_Makefile"),"m085_review_input.h":get("m085_review_input.h")}
        for m in a.getmembers():
            if m.isfile() and m.name.startswith("receipt/inputs/kernel/") and Path(m.name).suffix in (".h",".c"):
                expected[Path(m.name).name]=a.extractfile(m).read()
        if {p.name for p in dest.iterdir()}!=set(expected) or any((dest/n).read_bytes()!=b for n,b in expected.items()):
            raise RuntimeError("prior added driver files changed")
        untracked=subprocess.check_output(["git","ls-files","--others","--exclude-standard"],cwd=src,text=True).splitlines()
        if set(untracked)!={"drivers/misc/m085_review/"+n for n in expected}:
            raise RuntimeError("unexpected prior untracked source changes")
        for n in ("resolved.config","m085_static_review.dtb","dt_review.json"):
            (receipt/("prior_"+n)).write_bytes(get(n))
    return src,obj

def console_overlay(uart,pclk):
    if not (1000000<=uart<=500000000 and 1000000<=pclk<=500000000):
        raise ValueError("invalid generated console frequency")
    return f'''/dts-v1/;
/plugin/;
/ {{
 fragment@0 {{ target-path = "/"; __overlay__ {{
  m085_uart_clk: m085-uart-clock {{ compatible = "fixed-clock"; #clock-cells = <0>; clock-frequency = <{uart}>; }};
  m085_pclk: m085-pclk {{ compatible = "fixed-clock"; #clock-cells = <0>; clock-frequency = <{pclk}>; }};
 }}; }};
 fragment@1 {{ target-path = "{UART}"; __overlay__ {{
  clocks = <&m085_uart_clk>, <&m085_pclk>;
  clock-names = "uart_clk", "pclk"; status = "okay";
 }}; }};
 fragment@2 {{ target-path = "/chosen"; __overlay__ {{
  bootargs = "console=ttyPS1,115200n8 earlycon rdinit=/init maxcpus=1";
  stdout-path = "serial1:115200n8";
 }}; }};
}};
'''

def build(out,prior,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","console_ps":False,"fsbl_built":False,"linux_built":False,
            "physical_release":False,"arm_enabled":False}
    try:
        rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        (receipt/"prior_workspace.txt").write_text(str(prior)+"\n")
        src,obj=verify_prior(prior,receipt)
        snap=out/"rtl_snapshot";snap.mkdir()
        for p in INPUTS:
            data=(ROOT/p).read_bytes()
            if data!=subprocess.check_output(["git","show",f"{rev}:Neuromorphic_Accelerator/v1/{p}"],cwd=ROOT):
                raise RuntimeError("uncommitted source "+p)
            dest=receipt/"inputs"/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
            if p.startswith("rtl/"):(snap/Path(p).name).write_bytes(data)
        tools=("vivado","vitis","dtc","fdtget","fdtput","fdtoverlay","make",cross+"gcc",cross+"readelf")
        if not all(shutil.which(x) for x in tools):raise RuntimeError("missing tools: "+", ".join(x for x in tools if not shutil.which(x)))
        linux.run(["vivado","-mode","batch","-source",receipt/"inputs/scripts/m08_m085_native_console.tcl",
                    "-log",out/"vivado.log","-journal",out/"vivado.jou","-tclargs",out,snap],
                    out,receipt/"vivado_stdout.txt")
        with zipfile.ZipFile(out/"native_review.xsa") as z:
            if any(Path(n).suffix.lower() in (".bit",".bin",".pdi") for n in z.namelist()):
                raise RuntimeError("programming output in console XSA")
        rates=dict(x.split("=",1) for x in (out/"console_ps.txt").read_text().splitlines())
        if rates["uart_enable"]!="1" or rates["uart_mio"]!="MIO 36 .. 37" or rates["gpo3"]!="1" or rates["gpo4"]!="0" or rates["gpo5"]!="0" or rates["fan"]!="1":
            raise RuntimeError("native console PS configuration mismatch")
        shutil.copyfile(out/"native_review.xsa",receipt/"console_review.xsa")
        result["console_ps"]=True
        # FSBL must match new PS initialization; don't reuse old FSBL.
        linux.run(["vitis","-s",receipt/"inputs/scripts/m08_m085_vitis_boot_review.py"],
                    out,receipt/"vitis_stdout.txt",dict(os.environ,M085_NATIVE_REVIEW_OUT=str(out)))
        fsbl=[p for p in (out/"vitis_workspace").rglob("*.elf") if "fsbl" in p.name.lower() and "qemu" not in p.parts]
        hashes={sha(p.read_bytes()) for p in fsbl}
        if not fsbl or len(hashes)!=1 or "M085_VITIS_BASELINE_BUILD_RETURNED" not in (receipt/"vitis_stdout.txt").read_text(errors="replace"):
            raise RuntimeError("unique new FSBL not established")
        shutil.copyfile(fsbl[0],receipt/"console_fsbl.elf")
        linux.run([cross+"readelf","-h","-lW",receipt/"console_fsbl.elf"],out,receipt/"fsbl_readelf.txt")
        if "AArch64" not in (receipt/"fsbl_readelf.txt").read_text():raise RuntimeError("FSBL machine")
        result["fsbl_built"]=True
        # Actual native rates, not defaults or caller-supplied values.
        overlay=receipt/"console.dtso";overlay.write_text(console_overlay(int(rates["uart_hz"]),int(rates["pclk_hz"])))
        linux.run(["dtc","-@","-I","dts","-O","dtb","-o",receipt/"console.dtbo",overlay],out,receipt/"dtc.txt")
        dt=receipt/"console_review.dtb"
        linux.run(["fdtoverlay","-i",receipt/"prior_m085_static_review.dtb","-o",dt,receipt/"console.dtbo"],out,receipt/"dt_merge.txt")
        for prop in ("power-domains","resets","assigned-clocks","assigned-clock-rates","assigned-clock-parents"):
            props=subprocess.check_output(["fdtget","-p",dt,UART],text=True).splitlines()
            if prop in props:subprocess.run(["fdtput","-d",dt,UART,prop],check=True)
        def get(node,prop,typ="s"):
            return subprocess.check_output(["fdtget","-t",typ,dt,node,prop],text=True).strip()
        if get(UART,"status")!="okay" or get(UART,"clock-names")!="uart_clk pclk" or get(UART,"clocks","x").split()!=[get("/m085-uart-clock","phandle","x"),get("/m085-pclk","phandle","x")]:
            raise RuntimeError("console clock phandle mismatch")
        for node,key in (("/m085-uart-clock","uart_hz"),("/m085-pclk","pclk_hz")):
            if int(get(node,"clock-frequency","u"))!=int(rates[key]):raise RuntimeError("console clock rate mismatch")
        linux.validate_dtb(dt,receipt)
        linux.run(["dtc","-I","dtb","-O","dts","-o",receipt/"console_review.realized.dts",dt],out,receipt/"dt_decompile.txt")
        # Minimal ELF PID1 and deterministic initramfs; no external rootfs or shell.
        linux.run([cross+"gcc","-Os","-nostdlib","-static","-ffreestanding","-fno-stack-protector",
                   "-fno-pie","-no-pie","-Wl,-e,_start","-Wall","-Wextra","-Werror",
                   receipt/"inputs/kernel/m085_console_init.c","-o",receipt/"init.elf"],out,receipt/"init_compile.txt")
        linux.run([cross+"readelf","-h","-lW",receipt/"init.elf"],out,receipt/"init_readelf.txt")
        initlog=(receipt/"init_readelf.txt").read_text()
        if "AArch64" not in initlog or "INTERP" in initlog:raise RuntimeError("init ELF not static AArch64")
        (receipt/"initramfs.cpio").write_bytes(cpio((receipt/"init.elf").read_bytes()))
        # New configuration requires a new kernel binary. Preserve previous
        # original receipt; reuse accepted source and objects incrementally.
        env=dict(os.environ)
        for k in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES","KCONFIG_CONFIG","KCONFIG_ALLCONFIG"):env.pop(k,None)
        cmd=["make","-j2","ARCH=arm64","CROSS_COMPILE="+cross,"O="+str(obj)]
        config=(obj/".config").read_text()
        fragment=(receipt/"inputs/kernel/m085_console_review.config").read_text()
        enabled={line[7:-2] for line in fragment.splitlines() if line.startswith("CONFIG_") and line.endswith("=y")}
        if enabled!=set(CONSOLE_REQUIRED)|{"SYSFS"}:
            raise RuntimeError("unexpected console config fragment")
        for key in sorted(enabled):
            config=re.sub(r"^(?:CONFIG_"+key+r"=.*|# CONFIG_"+key+r" is not set)\n?","",config,flags=re.M)
            config+="\nCONFIG_"+key+"=y\n"
        (obj/".config").write_text(config)
        linux.run(cmd+["olddefconfig"],src,receipt/"console_config.txt",env)
        resolved=(obj/".config").read_text();linux.verify_config(resolved)
        if any("CONFIG_"+k+"=y" not in resolved.splitlines() for k in CONSOLE_REQUIRED):
            raise RuntimeError("console config not resolved")
        linux.run(cmd+["Image"],src,receipt/"console_kernel_build.txt",env)
        for p in (obj/"vmlinux",obj/"arch/arm64/boot/Image"):shutil.copyfile(p,receipt/p.name)
        linux.run([cross+"readelf","-h","-sW",receipt/"vmlinux"],out,receipt/"vmlinux_readelf.txt")
        log=(receipt/"vmlinux_readelf.txt").read_text()
        if not all(k in log for k in ("m085_static_probe","m085_capture_read","cdns_uart_probe")):
            raise RuntimeError("console kernel owner or UART symbol missing")
        linux.verify_config((obj/".config").read_text())
        result["linux_built"]=True
        result["status"]="CONSOLE_BUILD_REVIEW_COMPLETE"
    except Exception as e:result["error"]=str(e)
    finally:
        for p in out.iterdir():
            if p.is_file() and p.suffix in (".txt",".log",".jou",".tcl",".xdc",".v"):shutil.copyfile(p,receipt/p.name)
        if (out/"project").is_dir():
            collect(out,receipt,"project",lambda p:p.suffix in (".bd",".xci",".hwh") or p.name in ("psu_init.c","psu_init.h","psu_init.tcl"))
        collect(out,receipt,"vitis_workspace",lambda p:"qemu" not in p.parts and
            (p.suffix in (".elf",".map",".log",".dts",".dtsi") or p.name in ("psu_init.c","psu_init.h","pm_cfg_obj.c","xparameters.h","CMakeCache.txt","compile_commands.json")))
        if (prior/"build/.config").is_file():shutil.copyfile(prior/"build/.config",receipt/"resolved.config")
        forbidden=[p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file() and p.suffix.lower() in (".bit",".pdi")]
        if forbidden:
            result["status"]="INCOMPLETE";result["error"]="unexpected programming output";result["unexpected_outputs"]=forbidden
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        (receipt/"SHA256SUMS").write_text("".join(sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix()+"\n" for p in sorted(receipt.rglob("*")) if p.is_file()))
        with tarfile.open(out/"original_console_review.tar.gz","x:gz") as a:a.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2));print(out/"original_console_review.tar.gz")
    return 0 if result["status"]=="CONSOLE_BUILD_REVIEW_COMPLETE" else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--prior",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args();out=a.out.resolve(strict=True);prior=a.prior.resolve(strict=True)
    base=(Path.home()/"Thesis_Evidence/M08").resolve()
    if out.parent!=base or not out.name.startswith("m08_m085_console_review_") or any(out.iterdir()):
        p.error("fresh console review directory required")
    if prior.parent!=base or not prior.name.startswith("m08_m085_static_linux_review_"):
        p.error("accepted static Linux workspace required")
    return build(out,prior,a.cross)
if __name__=="__main__":sys.exit(main())
