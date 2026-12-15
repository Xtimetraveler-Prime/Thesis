#!/usr/bin/env python3
"""Full1024 Track B offline Linux and binding build; reuse accepted trace-off PL/FSBL/PMU.

No vendor FPGA or Vitis run, no board access, no physical release.
The full original pool is device input; scalar oracle remains comparison-only.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil

import m08_application_track_b_trace_off_physical as pilot
import m08_application_track_b_trace_off_boot_inputs as boot
import m08_application_track_b_linux as l
import m08_application_track_b_source as b
import m08_application_track_b_native_source as n
import m08_application_prepare_inputs as prep
import m08_application_stage_native as stage

q=pilot.q
SELF="scripts/m08_application_track_b_full1024_linux.py"
TEST="tests/test_m08_application_track_b_full1024_linux.py"
INPUTS=tuple(dict.fromkeys((*pilot.INPUTS,*l.INPUTS,SELF,TEST)))
PHYSICAL_SHA="800843a8f21451673577eb096a6e5837fb640b8cdbfb339dc3cbb864f231feec"
PHYSICAL_REV="d1201268b062955e594e793258ebc5410d811333"
GUARD_SHA="4e451b8c922600a6633bbc6425daab6fa86d12c69ee925f72407b7aba678bad5"
CONFIG_SHA="05b88afaf7acb772b533967d354da16bf932981539b98bcf7ff1c56198dd2032"
ARCHIVE="original_application_track_b_full1024_linux.tar.gz"
PASS="M08_TRACK_B_FULL1024_LINUX_BINDING_REVIEW_ONLY"
FRAMES=1024
CAPTURE_BYTES=86016
OWNER="drivers/misc/nps1_application/m08_application_static_owner.c"
HEADER="drivers/misc/nps1_application/m08_application_workload.h"


def population_header(original,pixels):
    q.exact(original,n.HEADER_SHA,"accepted three-image workload")
    q.exact(pixels,b.POOL_SHA,"original full1024 TRAIN pixel pool",802816)
    q.exact(pixels[:2352],n.SELECTED_SHA,"original first three frames",2352)
    text=original.decode("ascii")
    # Change only the immutable frame count and pixel bytes. Preserve the
    # admitted actual weights, neuron records and trace flag byte-for-byte.
    old=prep.array("app_pixels","na_u8",pixels[:2352])
    new=prep.array("app_pixels","na_u8",pixels)
    text=n.replace(text,"#define APP_FRAMES 3U\n","#define APP_FRAMES 1024U\n")
    return n.replace(text,old,new).encode("ascii")


def population_record(old,header,pixels):
    if (old.get("header_sha256")!=n.HEADER_SHA or old.get("trace") is not False or
        (old.get("first"),old.get("frames"),old.get("hidden"),old.get("lanes"),old.get("window"))!=(0,3,1000,8,97536)
        or old.get("pool_sha256")!=b.POOL_SHA or old.get("effective_weights_sha256")!=b.WEIGHT_SHA
        or old.get("physical_authorized") is not False):
        raise ValueError("three-image workload identity")
    return dict(old,profile="NPS1_TRACK_B_FULL1024_LINUX_BINDING_REVIEW_ONLY",
        frames=FRAMES,selected_pixels_sha256=q.sha(pixels),header_sha256=q.sha(header),
        original_header_sha256=n.HEADER_SHA,physical_authorized=False)


def accepted(raw,linux_raw,rev):
    d=q.records(q.exact(raw,PHYSICAL_SHA,"accepted three-image physical original",47944395))
    if len(d)!=182 or d["owner_revision.txt"].decode().strip()!=PHYSICAL_REV:
        raise ValueError("physical receipt identity")
    pilot.pack.prior.source_identity(d,pilot.INPUTS,PHYSICAL_REV,rev)
    q.exact(d["attempt.json"],GUARD_SHA,"accepted eleventh attempt")
    r=json.loads(d["application_session_result.json"])
    if (r.get("status")!=pilot.SUCCESS or r.get("frames")!=3 or r.get("capture_bytes")!=252
        or r.get("commands")!=81 or r.get("reported_axi_bytes")!=7997184
        or any(r.get(k) is not True for k in ("host_complete","physical_ddr_verified","arm_observed","attempt_reserved"))
        or any(r.get(k) is not False for k in ("physical_acceptance","allocation_release_authorized"))):
        raise ValueError("three-image physical scope")
    pk=q.records(q.exact(d["accepted_"+pilot.pack.ARCHIVE],pilot.PACK_SHA,"accepted trace-off pack",41999309))
    if pk["manifest.json"]!=d["manifest.json"] or pk[q.RUNNER]!=d[q.RUNNER]:
        raise ValueError("physical pack identity")
    vals={n:pk["payloads/"+n] for n in pilot.pack.NAMES}
    for name,v in vals.items():
        if d["verified_bundle/payloads/"+name]!=v or (pilot.pack.ADDR[name] is not None and d["ddr_readbacks/"+name]!=v):
            raise ValueError("accepted payload identity "+name)
    bit=q.exact(pk[q.BIT],boot.BIT_SHA,"accepted trace-off bitstream",7797842)
    if d["verified_bundle/"+q.BIT]!=bit:raise ValueError("physical bit identity")
    q.exact(vals["pmufw.elf"],pilot.pack.native.fs.prior.PMU_SHA,"accepted PMU",876036)
    q.exact(vals["fsbl.elf"],pilot.pack.native.FSBL_SHA,"accepted FSBL",417400)
    ld=q.records(q.exact(linux_raw,boot.route.LINUX_SHA,"accepted trace-off Linux",boot.route.LINUX_BYTES))
    if len(ld)!=110 or ld["owner_revision.txt"].decode().strip()!=boot.route.LINUX_REV:
        raise ValueError("Linux original identity")
    pilot.pack.prior.source_identity(ld,l.INPUTS,boot.route.LINUX_REV,rev)
    if (ld["effective/"+HEADER]!=pk["m08_application_workload.h"] or ld["workload.json"]!=pk["workload.json"]
        or ld["linux_Image_padded.bin"]!=vals["linux_Image.bin"] or ld["bl33.bin"]!=vals["bl33_load0.bin"]
        or ld["initramfs.cpio"]!=vals["initramfs.cpio"]):
        raise ValueError("Linux/physical payload identity")
    q.exact(ld["resolved.config"],CONFIG_SHA,"accepted resolved Linux configuration")
    for name,digest in boot.route.PINS.items():q.exact(ld[name],digest,"accepted Linux "+name)
    if ld["effective/"+OWNER]!=n.derive_owner((q.ROOT/n.OWNER).read_bytes(),False):
        raise ValueError("effective static owner identity")
    return d,pk,ld,bit,vals


def plan_population():
    plan=n.plan(False,FRAMES)
    if (plan["memory"]["capture_bytes"]!=CAPTURE_BYTES or plan["memory"]["pixel_bytes"]!=802816
        or plan["counters"]["axi_bytes"]!=2729705472 or plan["counters"]["axi_bytes"]>=2**32):
        raise ValueError("full population accounting")
    return dict(plan,commands=27648,ticks=26624,neuron_updates=26890240,
        ordinary_timing_ordinals=[0,1022],final_trace_ordinal=1023,
        final_trace_separate_session=True)


def build(base,out,physical,linux_original,pixel_path,oracle_path,cross):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",frames=FRAMES,trace=False,physical_authorized=False,
        board_access=False,boot_authorized=False,arm_authorized=False,physical_release=False,
        linux_built=False,binding_created=False,bl31_built=False,bitstream_created=False,
        fsbl_rebuilt=False,pmu_rebuilt=False)
    src=out/"linux";obj=out/"build";obj.mkdir()
    def save(name,data):q.write(receipt,name,data)
    def run(args,log,cwd=out,env=None):l.linux.run(args,cwd,receipt/log,env)
    try:
        rev=q.current_revision()
        save("owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            data=(q.ROOT/name).read_bytes()
            if data!=q.git_bytes(rev,name):raise ValueError("uncommitted input "+name)
            save("inputs/"+name,data)
        raw=physical.read_bytes();lr=linux_original.read_bytes()
        phys,pk,ld,bit,vals=accepted(raw,lr,rev)
        guard=base/pilot.ATTEMPT
        if guard.is_symlink() or q.exact(guard.read_bytes(),GUARD_SHA,"persistent eleventh guard")!=phys["attempt.json"]:
            raise ValueError("persistent eleventh guard identity")
        pixels=b.pinned(pixel_path,b.POOL_SHA,802816)
        rows=b.validate_rows(json.loads(b.pinned(oracle_path,b.ORACLE_SHA)),pixels)
        # Verify pilot reference against the original scalar rows. Do not copy
        # rows, expected counts or predictions to the native build or payload.
        observed=json.loads(phys["uart_numeric_review.json"])["frames"]
        for i,row in enumerate(observed):
            if row["counts"]!=rows[i]["expected_output_spike_counts"] or row["prediction"]!=rows[i]["expected_prediction"]:
                raise ValueError("original scalar oracle/pilot disagreement")
        header=population_header(ld["effective/"+HEADER],pixels)
        workload=population_record(json.loads(ld["workload.json"]),header,pixels)
        q.put_json(receipt,"workload.json",workload)
        q.put_json(receipt,"population_plan.json",plan_population())
        save("accepted_original_three_image_physical.tar.gz",raw)
        save("accepted_original_trace_off_linux.tar.gz",lr)
        save("consumed_three_image_attempt.json",phys["attempt.json"])
        for tool in ("git","make","gcc","flex","bison","bc","dtc","fdtput",
                     *(cross+x for x in ("gcc","readelf","objdump","objcopy"))):
            if not shutil.which(tool):raise ValueError("missing tool "+tool)
        original=l.find_archive(base,"original_static_linux_review.tar.gz",l.console.PRIOR).parent/"linux"
        run(["git","clone","--no-hardlinks","--no-checkout",original,src],"clone.txt")
        run(["git","checkout","--detach",l.linux.REV],"checkout.txt",src)
        upstream=stage.check_checkout(src,l.linux.REV,l.linux.PINS)
        if upstream!={k[9:]:v for k,v in ld.items() if k.startswith("upstream/")}:
            raise ValueError("upstream drift from accepted Linux")
        for name,data in upstream.items():save("upstream/"+name,data)
        effective={k[10:]:v for k,v in ld.items() if k.startswith("effective/")}
        effective[HEADER]=header
        for name,data in effective.items():
            save("effective/"+name,data)
            if not name.startswith("review/"):
                target=src/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        cfg=ld["resolved.config"];save("accepted.config",cfg)
        (obj/".config").write_bytes(cfg)
        env=dict(os.environ)
        for key in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES","KCONFIG_CONFIG","KCONFIG_ALLCONFIG"):env.pop(key,None)
        cmd=["make","-j2","ARCH=arm64","CROSS_COMPILE="+cross,"O="+str(obj)]
        run([cross+"gcc","--version"],"compiler.txt")
        if (receipt/"compiler.txt").read_bytes().splitlines()[1]!=l.CC_CURRENT:
            raise ValueError("exact previously accepted compiler required")
        run(cmd+["olddefconfig"],"config.txt",src,env)
        l.require_config_unchanged(cfg,(obj/".config").read_bytes())
        run(cmd+["Image"],"kernel_build.txt",src,env)
        log=(receipt/"kernel_build.txt").read_text()
        if not re.search(r"\bCC\s+drivers/misc/nps1_application/m08_application_static_owner\.o\b",log) or not re.search(r"\bLD\s+vmlinux\b",log):
            raise ValueError("native owner compile/link evidence")
        owner=obj/"drivers/misc/nps1_application/m08_application_static_owner.o"
        image=(obj/"arch/arm64/boot/Image").read_bytes()
        for path,name in ((owner,"owner.o"),(obj/"vmlinux","vmlinux"),(obj/"arch/arm64/boot/.Image.cmd","Image.cmd")):
            save(name,path.read_bytes())
        save("Image",image)
        run([cross+"readelf","-h","-sW",owner],"owner_readelf.txt")
        run([cross+"objdump","-dr",owner],"owner_disassembly.txt")
        run([cross+"readelf","-h","-lW","-sW",obj/"vmlinux"],"vmlinux_readelf.txt")
        for name in ("owner_readelf.txt","vmlinux_readelf.txt"):
            log=(receipt/name).read_text()
            if not all(x in log for x in ("AArch64","app_probe","app_capture_read","sysfs_create_bin_file")):
                raise ValueError("actual owner symbols "+name)
        if "cdns_uart_probe" not in (receipt/"vmlinux_readelf.txt").read_text():raise ValueError("UART not linked")
        sizes=l.check_symbols((receipt/"owner_readelf.txt").read_text(),False,FRAMES)
        if not re.search(r"\b_+cond_resched\b",(receipt/"owner_disassembly.txt").read_text()):
            raise ValueError("inter-frame rescheduling not linked")
        extent=n.image_extent(image)
        q.put_json(receipt,"owner_memory.json",dict(symbol_bytes=sizes,image_bytes=len(image),image_runtime_extent=extent))
        replay=out/"replayed_Image"
        run([cross+"objcopy",*l.old_build.replay_args((receipt/"Image.cmd").read_text(),cross),obj/"vmlinux",replay],"image_replay.txt")
        if replay.read_bytes()!=image:raise ValueError("Image replay mismatch")
        l.require_config_unchanged(cfg,(obj/".config").read_bytes())
        if any((src/name).read_bytes()!=v for name,v in effective.items() if not name.startswith("review/")):
            raise ValueError("effective Linux source drift")
        result["linux_built"]=True
        # Original disabled DT and BL33 are independent of frame count.
        # No repeat vendor DT build or BL33 compilation.
        for name in ("application_disabled.dtb","bl33.bin","bl33.elf"):save(name,ld[name])
        init=receipt/"init.elf"
        run([cross+"gcc","-Os","-nostdlib","-static","-ffreestanding","-fno-stack-protector",
             "-fno-pie","-no-pie","-Wl,-e,_start","-Wall","-Wextra","-Werror",
             "-DAPP_CAPTURE_BYTES="+str(CAPTURE_BYTES),
             receipt/"effective/review/m08_application_console_init.c","-o",init],"init_compile.txt")
        run([cross+"readelf","-h","-lW",init],"init_readelf.txt")
        run([cross+"objdump","-d",init],"init_disassembly.txt")
        log=(receipt/"init_readelf.txt").read_text()
        if "AArch64" not in log or "INTERP" in log or b"/application_capture\0" not in init.read_bytes():
            raise ValueError("PID1 identity")
        initrd=l.console.cpio(init.read_bytes());save("initramfs.cpio",initrd)
        dt,mem,res=boot.final_dt(ld["application_disabled.dtb"],receipt/"application_candidate.dtb",initrd,(99999001,99999001))
        plan=boot.layout(image,dt,initrd)
        if [plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]]!=extent:raise ValueError("kernel runtime extent")
        plan["dma_reserved"]=[n.BASE,n.BASE+n.RESERVATION]
        used=dict(kernel=extent,dt=plan["dt"],initrd=plan["initrd"],bl33=plan["bl33"])
        boot.validate_ranges(used,mem,res)
        q.put_json(receipt,"boot_layout.json",dict(plan=plan,used=used,memory=mem,reserved=res))
        padded=image+bytes(plan["image_size"]-len(image));save("linux_Image_padded.bin",padded)
        for name,data in (("nps1_application.bit",bit),("protected_fsbl.elf",vals["fsbl.elf"]),("accepted_test3_pmufw.elf",vals["pmufw.elf"])):
            save(name,data)
        h,m,digest=prep.package_header(prep.fmt.Layout(1000,8,False),
            dict(image=padded,dtb=dt,initrd=initrd,bl33=ld["bl33.bin"]),
            dict(bitstream=q.sha(bit),pmu=q.sha(vals["pmufw.elf"]),fsbl=q.sha(vals["fsbl.elf"])),q.sha(header))
        save("binding/m08_application_package.h",h.encode())
        q.put_json(receipt,"binding/binding.json",dict(binding=m,binding_sha256=digest))
        result.update(status=PASS,binding_created=True,binding_sha256=digest,
            image_sha256=q.sha(image),padded_image_sha256=q.sha(padded),dt_sha256=q.sha(dt),
            initrd_sha256=q.sha(initrd),capture_bytes=CAPTURE_BYTES,
            original_pool_sha256=q.sha(pixels),comparison_oracle_sha256=b.ORACLE_SHA)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        if (obj/".config").is_file():save("resolved.config",(obj/".config").read_bytes())
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("physical","linux-original","pixels","oracle","out"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args();base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_track_b_full1024_linux_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh full1024 M08 output required")
    for path,name in ((a.physical,pilot.ARCHIVE),(a.linux_original,l.ARCHIVE)):
        if path.is_symlink() or not path.is_file() or path.resolve().parent.parent!=base or path.name!=name:
            p.error("original M08 receipt required: "+name)
    return build(base,out,a.physical,a.linux_original,a.pixels,a.oracle,a.cross)


if __name__=="__main__":raise SystemExit(main())
