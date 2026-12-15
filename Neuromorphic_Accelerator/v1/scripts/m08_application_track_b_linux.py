#!/usr/bin/env python3
"""Distinct scaled Track B disabled Linux build; no board or programming artifacts."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import tarfile

import m08_application_build_linux as old_build
import m08_application_stage_native as stage
import m08_application_prepare_inputs as prep
import m08_application_track_b_native_source as n
import m08_application_track_b_source as b
import m08_m085_static_linux_review as linux
import m08_m085_console_review as console
import m08_m085_qualified_physical_session as q
from m08_m085_boot_integration_review import find_archive,layout,validate_ranges

SELF="scripts/m08_application_track_b_linux.py"
TEST="tests/test_m08_application_track_b_linux.py"
ARCHIVE="original_application_track_b_linux_build.tar.gz"
PASS="M08_TRACK_B_DISABLED_LINUX_BUILD_ONLY_PASS"
ROUTE_TCL="scripts/m08_application_native_route.tcl"
INPUTS=tuple(dict.fromkeys((SELF,TEST,"scripts/m08_application_track_b_native_source.py",
    "scripts/m08_application_track_b_source.py","scripts/m08_application_build_linux.py",
    "scripts/m08_application_stage_native.py","scripts/m08_application_prepare_inputs.py",
    *n.PINS,"kernel/Kbuild.application","kernel/m08_application_console_init.c",
    "kernel/m08_application_review.dtso","kernel/m085_static_review.config",
    "kernel/m085_console_review.config","firmware/boot/m085_linux_entry.S",
    "firmware/boot/m085_linux_entry.ld")))
PROFILES={"trace_on":(True,1),"trace_off":(False,3)}
OWNER_REPORTED={
    "trace_on":("5c2e4788204ccf265dfabe3b7d931f6b888189a1482d0710484abe87d56276c6",
                "ea268b68b65d04fcf2e4800f236f9b13f40535845d01d597137b8975c4728040"),
    "trace_off":("801954b087548346771490ffb54ee82728ded974c7df9ff9c4cb0892e6ed065c",
                 "29821a618b1ba5c154c4b059b625aa56acd6f15281ac19643c36ec26eb722e6b")}


def exact_file(root,name):
    path=root/name
    if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("missing or unsafe source "+name)
    if any(parent.is_symlink() for parent in path.parents if parent!=root and parent.is_relative_to(root)):
        raise ValueError("symlinked source parent "+name)
    return path.read_bytes()


def verify_staged(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("original native source directory")
    profiles={}
    for name,(trace,frames) in PROFILES.items():
        files=n.source_files(trace)
        top="rtl/m08/"+n.top_name(trace)+".v"
        if (b.sha(files[top]),b.sha(files[n.OWNER]))!=OWNER_REPORTED[name]:
            raise ValueError("owner-reported scaled source identity")
        for path,raw in files.items():
            if exact_file(root,name+"/"+path)!=raw:
                raise ValueError("staged source drift "+path)
        profiles[name]=dict(n.plan(trace,frames),files={path:b.sha(raw) for path,raw in files.items()})
    expected=dict(status="M08_TRACK_B_NATIVE_GEOMETRY_SOURCE_ONLY",
                  original_admission_header_sha256=n.HEADER_SHA,original_git_blobs=n.PINS,
                  profiles=profiles,native_route=False,firmware_binding=False,physical_authorized=False)
    actual=json.loads(exact_file(root,"manifest.json"))
    if json.dumps(actual,sort_keys=True)!=json.dumps(expected,sort_keys=True):
        raise ValueError("staged manifest identity")
    return expected


def select_header(raw,trace):
    """Exact live3 -> trace1 selection; caller first verifies original header pin."""
    if type(trace) is not bool:
        raise ValueError("trace")
    s=raw.decode("ascii")
    if s.count("#define APP_HIDDEN 1000U\n")!=1 or s.count("#define APP_LANES 8U\n")!=1:
        raise ValueError("header geometry")
    matches=re.findall(r"static const na_u8 app_pixels\[\] = \{\n([0-9,\s]+)\n\};\n",s)
    if len(matches)!=1:
        raise ValueError("pixel array")
    pixels=bytes(int(v) for v in matches[0].split(",") if v.strip())
    if len(pixels)!=2352 or b.sha(pixels)!=n.SELECTED_SHA:
        raise ValueError("selected pixel identity")
    if s.count("#define APP_FRAMES 3U\n")!=1 or s.count("#define APP_TRACE 0U\n")!=1:
        raise ValueError("original header mode")
    if trace:
        s=n.replace(s,"#define APP_FRAMES 3U\n","#define APP_FRAMES 1U\n")
        s=n.replace(s,"#define APP_TRACE 0U\n","#define APP_TRACE 1U\n")
        s=n.replace(s,prep.array("app_pixels","na_u8",pixels),prep.array("app_pixels","na_u8",pixels[:784]))
        pixels=pixels[:784]
    return s.encode("ascii"),pixels


def workload_bytes(admission,profile):
    trace,frames=PROFILES[profile]
    original=n.read_admission(admission)
    raw=b.pinned(admission/"m08_application_workload.h",n.HEADER_SHA)
    header,pixels=select_header(raw,trace)
    rec=dict(original,profile="NPS1_TRACK_B_DISABLED_LINUX_INPUTS_ONLY",
             trace=trace,frames=frames,header_sha256=b.sha(header),
             selected_pixels_sha256=b.sha(pixels),original_header_sha256=n.HEADER_SHA)
    return header,rec


def kernel_overlay(header,rec,upstream,staged,profile):
    trace,frames=PROFILES[profile]
    if (rec["trace"],rec["frames"],rec["hidden"],rec["lanes"],rec["window"])!=(trace,frames,1000,8,97536):
        raise ValueError("scaled workload geometry")
    if b.sha(header)!=rec["header_sha256"]:
        raise ValueError("scaled header identity")
    base="drivers/misc/nps1_application/"
    files={base+"m08_application_workload.h":header,
           base+"m08_application_native.h":exact_file(staged,profile+"/kernel/m08_application_native.h"),
           base+"m08_application_static_owner.c":exact_file(staged,profile+"/"+n.OWNER),
           base+"Makefile":stage.source("kernel/Kbuild.application"),
           "drivers/misc/Makefile":upstream["drivers/misc/Makefile"]+b"\nobj-y += nps1_application/\n",
           "review/m08_application_review.dtso":stage.source("kernel/m08_application_review.dtso"),
           "review/m085_static_review.config":stage.source("kernel/m085_static_review.config"),
           "review/m085_console_review.config":stage.source("kernel/m085_console_review.config"),
           "review/m08_application_console_init.c":stage.source("kernel/m08_application_console_init.c"),
           "review/m085_linux_entry.S":stage.source("firmware/boot/m085_linux_entry.S"),
           "review/m085_linux_entry.ld":stage.source("firmware/boot/m085_linux_entry.ld")}
    return files,dict(capture_bytes=n.plan(trace,frames)["memory"]["capture_bytes"],
                      layout=rec,owner_enabled=False)


def route_tcl(trace):
    """Derive route-only Tcl, retaining original topology and reports."""
    raw=n.checked(ROUTE_TCL,(n.ROOT/ROUTE_TCL).read_bytes())
    s=raw.decode("ascii")
    for a,z in (("create_bd_cell -type module -reference m08_application_native_pspl_top accel",
                 "create_bd_cell -type module -reference "+n.top_name(trace)+" accel"),
                ("profile=NPS1_TRACK_A_32_8_TRACE","profile=NPS1_TRACK_B_1000_8_"+("TRACE" if trace else "LIVE")),
                ("geometry=32,8,1",f"geometry=1000,8,{int(trace)}"),
                ("window_bytes=4608","window_bytes=97536")):
        s=n.replace(s,a,z)
    return s.encode("ascii")


def check_symbols(text,trace,frames):
    """Check actual owner object array/capture sizes, independent of manifest."""
    expected={"app_input_weights":3136000,"app_output_weights":40000,
              "app_records":32320,"app_pixels":784*frames,
              "capture":n.plan(trace,frames)["memory"]["capture_bytes"]}
    if trace:expected["trace_rows"]=315120
    actual={}
    for line in text.splitlines():
        a=line.split()
        if len(a)==8 and a[0].endswith(":") and a[3]=="OBJECT" and a[7] in expected:
            name=a[7]
            if name in actual or a[6] in ("UND","ABS"):
                raise ValueError("owner symbol identity "+name)
            actual[name]=int(a[2],16 if a[2].startswith("0x") else 10)
    if actual!=expected:
        raise ValueError("owner symbol size mismatch")
    return actual


# Only the specific owner-observed Ubuntu compiler package revision is
# admissible here. Do not normalize arbitrary Kconfig metadata or feature flags.
CC_PREVIOUS=b"aarch64-linux-gnu-gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0"
CC_CURRENT=b"aarch64-linux-gnu-gcc (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0"


def cc_config_line(version):
    return b'CONFIG_CC_VERSION_TEXT="'+version+b'"'


def review_config(accepted,resolved,compiler_log):
    """Accept exact original or one exact, observed compiler-string delta.

    The caller loads the separately pinned accepted config. Neither input is
    rewritten. The actual resolved bytes become the new build's strict baseline.
    """
    old=cc_config_line(CC_PREVIOUS)
    new=cc_config_line(CC_CURRENT)
    lines=accepted.splitlines()
    if (lines.count(old)!=1 or
        sum(line.startswith(b"CONFIG_CC_VERSION_TEXT=") for line in lines)!=1 or
        any(lines.count(line)!=1 for line in
            (b"CONFIG_CC_IS_GCC=y",b"CONFIG_GCC_VERSION=130300",b"CONFIG_CLANG_VERSION=0"))):
        raise ValueError("accepted compiler config identity")
    if resolved==accepted:
        version=CC_PREVIOUS
        classification="EXACT_ACCEPTED_CONFIG"
    elif accepted.count(old+b"\n")==1 and resolved==accepted.replace(old+b"\n",new+b"\n",1):
        version=CC_CURRENT
        classification="EXACT_OBSERVED_UBUNTU_GCC_PACKAGE_REVISION_ONLY"
    else:
        raise ValueError("resolved config drift beyond exact compiler package revision")
    log=compiler_log.splitlines()
    # linux.run records argv, actual stdout/stderr and exit code.
    if len(log)<3 or log[1]!=version or log[-1]!=b"exit=0":
        raise ValueError("compiler version log/config mismatch")
    return dict(classification=classification,accepted_config_sha256=q.sha(accepted),
                resolved_config_sha256=q.sha(resolved),
                compiler_log_sha256=q.sha(compiler_log),
                accepted_compiler=CC_PREVIOUS.decode("ascii"),
                resolved_compiler=version.decode("ascii"),
                changed_config_keys=[] if resolved==accepted else ["CONFIG_CC_VERSION_TEXT"],
                all_other_config_bytes_identical=True,
                compiler_binary_equivalence_claimed=False)


def require_config_unchanged(expected,actual):
    if actual!=expected:
        raise ValueError("configuration changed after resolved-config admission")


def build(out,base,admission,staged,profile,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_authorized":False,"board_access":False,
            "vivado_run":False,"owner_enabled":False,"linux_built":False,
            "firmware_binding":False,"bitstream_created":False,"route_prepared":False}
    src=out/"linux";obj=out/"build";obj.mkdir()
    def save(name,data):
        path=receipt/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    def run(args,log,cwd=out,env=None):linux.run(args,cwd,receipt/log,env)
    try:
        for tool in ("git","make","gcc","flex","bison","bc","dtc","fdtoverlay",cross+"gcc",cross+"readelf",cross+"objdump",cross+"objcopy",cross+"ld"):
            if not shutil.which(tool):raise ValueError("missing tool "+tool)
        rev=q.current_revision();save("owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            raw=(stage.ROOT/name).read_bytes()
            if raw!=q.git_bytes(rev,name):raise ValueError("uncommitted source "+name)
            save("inputs/"+name,raw)
        manifest=verify_staged(staged)
        trace,frames=PROFILES[profile]
        header,rec=workload_bytes(admission,profile)
        save("source_manifest.json",exact_file(staged,"manifest.json"))
        for name in manifest["profiles"][profile]["files"]:
            save("staged/"+name,exact_file(staged,profile+"/"+name))
        save("original_workload.json",exact_file(admission,"workload.json"))
        save("original_workload.h",exact_file(admission,"m08_application_workload.h"))
        save("route_only.tcl",route_tcl(trace))
        cfg=old_build.accepted_config(base);save("accepted.config",cfg)
        original=find_archive(base,"original_static_linux_review.tar.gz",console.PRIOR).parent/"linux"
        run(["git","clone","--no-hardlinks","--no-checkout",original,src],"clone.txt")
        run(["git","checkout","--detach",linux.REV],"checkout.txt",src)
        upstream=stage.check_checkout(src,linux.REV,linux.PINS)
        for name,raw in upstream.items():save("upstream/"+name,raw)
        files,meta=kernel_overlay(header,rec,upstream,staged,profile)
        save("workload.json",(json.dumps(rec,indent=2)+"\n").encode())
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
        config_review=review_config(cfg,resolved,(receipt/"compiler.txt").read_bytes())
        save("config_review.json",(json.dumps(config_review,indent=2)+"\n").encode())
        result["config_review"]=config_review
        run(cmd+["Image"],"kernel_build.txt",src,env)
        log=(receipt/"kernel_build.txt").read_text()
        if not re.search(r"\bCC\s+drivers/misc/nps1_application/m08_application_static_owner\.o\b",log) or not re.search(r"\bLD\s+vmlinux\b",log):
            raise ValueError("native owner compile/link missing")
        owner=obj/"drivers/misc/nps1_application/m08_application_static_owner.o"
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
        sizes=check_symbols((receipt/"owner_readelf.txt").read_text(),trace,frames)
        if not re.search(r"\b_+cond_resched\b",(receipt/"owner_disassembly.txt").read_text()):
            raise ValueError("inter-frame rescheduling not linked")
        extent=n.image_extent(image)
        save("owner_memory.json",(json.dumps(dict(symbol_bytes=sizes,image_bytes=len(image),
             image_runtime_extent=extent),indent=2)+"\n").encode())
        replay=out/"replayed_Image"
        run([cross+"objcopy",*old_build.replay_args((receipt/"Image.cmd").read_text(),cross),obj/"vmlinux",replay],"image_replay.txt")
        require_config_unchanged(resolved,(obj/".config").read_bytes())
        if replay.read_bytes()!=image:
            raise ValueError("Image replay mismatch")
        result["linux_built"]=True
        run(cmd+[linux.BASE_DTB],"base_dtb_build.txt",src,env)
        vendor=obj/"arch/arm64/boot/dts"/linux.BASE_DTB
        save("vendor_kv260.dtb",vendor.read_bytes())
        overlay=receipt/"review.dtbo";dt=receipt/"application_disabled.dtb"
        run(["dtc","-@","-I","dts","-O","dtb","-o",overlay,receipt/"effective/review/m08_application_review.dtso"],"dtc.txt")
        run(["fdtoverlay","-i",vendor,"-o",dt,overlay],"dt_merge.txt")
        memory,reserved=old_build.validate_dt(dt.read_bytes())
        run(["dtc","-I","dtb","-O","dts","-o",receipt/"application_disabled.dts",dt],"dt_decompile.txt")
        init=receipt/"init.elf"
        run([cross+"gcc","-Os","-nostdlib","-static","-ffreestanding","-fno-stack-protector",
             "-fno-pie","-no-pie","-Wl,-e,_start","-Wall","-Wextra","-Werror",
             "-DAPP_CAPTURE_BYTES="+str(meta["capture_bytes"]),
             receipt/"effective/review/m08_application_console_init.c","-o",init],"init_compile.txt")
        run([cross+"readelf","-h","-lW",init],"init_readelf.txt")
        run([cross+"objdump","-d",init],"init_disassembly.txt")
        log=(receipt/"init_readelf.txt").read_text()
        if "AArch64" not in log or "INTERP" in log or b"/application_capture\0" not in init.read_bytes():
            raise ValueError("PID1 binary identity")
        initrd=console.cpio(init.read_bytes());save("initramfs.cpio",initrd)
        plan=layout(image,dt.read_bytes(),initrd)
        if [plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]]!=extent:raise ValueError("Image runtime footprint")
        plan["dma_reserved"]=[n.BASE,n.BASE+n.RESERVATION]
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
        require_config_unchanged(resolved,(obj/".config").read_bytes())
        if any(p.suffix.lower() in (".bit",".pdi",".xsa") for p in out.rglob("*") if p.is_file()):
            raise ValueError("unexpected programming artifact")
        result.update(status=PASS,profile=profile,route_prepared=True,layout=meta,boot_spans=used,
                      dt_enabled=False,console_route_final=False,bl31_built=False)
    except Exception as exc:result["error"]=str(exc)
    finally:
        if (obj/".config").is_file():save("resolved.config",(obj/".config").read_bytes())
        save("result.json",(json.dumps(result,indent=2)+"\n").encode())
        save("SHA256SUMS",("".join(q.sha(f.read_bytes())+"  "+f.relative_to(receipt).as_posix()+"\n"
                                   for f in sorted(receipt.rglob("*")) if f.is_file())).encode())
        with tarfile.open(out/ARCHIVE,"x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("out","admission","native-source"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--profile",choices=PROFILES,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_track_b_linux_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh mktemp M08 evidence directory required")
    for path in (a.admission,a.native_source):
        if path.is_symlink() or not path.is_dir() or path.resolve().parent!=base or path.resolve()==out:
            p.error("existing distinct original M08 input directories required")
    return build(out,base,a.admission,a.native_source,a.profile,a.cross)


if __name__=="__main__":raise SystemExit(main())
