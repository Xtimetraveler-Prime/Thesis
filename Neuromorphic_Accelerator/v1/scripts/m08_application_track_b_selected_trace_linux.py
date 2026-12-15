#!/usr/bin/env python3
"""Ordinal1023 trace-on Linux/binding preparation, strictly offline.

Reuses the accepted trace-one geometry and unchanged outer firmware.
Original scalar oracle and independent recurrence are host-only.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct

import m08_application_track_b_full1024_physical as population
import m08_application_track_b_physical as pilot
import m08_application_track_b_uart_review as review
import m08_application_track_b_full1024_uart_review as full_review
import m08_application_track_b_native_route as route
import m08_application_track_b_boot_inputs as boot
import m08_application_track_b_linux as l
import m08_application_track_b_source as b
import m08_application_track_b_native_source as n
import m08_application_prepare_inputs as prep
import m08_application_stage_native as stage

q=pilot.q
SELF="scripts/m08_application_track_b_selected_trace_linux.py"
TEST="tests/test_m08_application_track_b_selected_trace_linux.py"
INPUTS=tuple(dict.fromkeys((*population.INPUTS,*pilot.INPUTS,*route.INPUTS,*l.INPUTS,SELF,TEST)))
FULL_SHA="9920a49cbef4b800188d41fe15d309fda8452d74bd979d7565709b489726c3ba"
FULL_REV="f3e89cab1d0cd2c1824f92967bfc2b6cae7357d2"
FULL_GUARD="e696c0ab93f527fa85a434f46092def9a758f72da6c18bc944a906071afa78d6"
PILOT_SHA="a3b156faf910223035043abc669320a864cba3b517318e8947e29badaefab5b1"
PILOT_REV="27645f6a05245c17adaf9a6661af94e17a3b2ebe"
PILOT_GUARD="62300999b2190aab1e6ae066915734e679b94647510aebc1c545b5641723c56d"
BIT_SHA="dfc4aaffa77a52888208ed2d7d45e463217dc23498f9e363559365466d7faa61"
FULL_CAPTURE_SHA="22ada3c0970dc6e546ab1d6f15aaf2ad8d1adeb22452984053b28c890cf40dbe"
ORDINAL=1023
TRAIN_INDEX=42925
COUNTS=(25,0,0,0,0,0,0,0,0,0)
ARCHIVE="original_application_track_b_selected_trace_linux.tar.gz"
PASS="M08_TRACK_B_SELECTED_TRACE_LINUX_BINDING_REVIEW_ONLY"
CAPTURE_BYTES=315204
OWNER="drivers/misc/nps1_application/m08_application_static_owner.c"
HEADER="drivers/misc/nps1_application/m08_application_workload.h"


def selected_pixel_sha(row):
    """Digest from the independently admitted, SHA-pinned scalar oracle row."""
    digest=row.get("raw_pixels_sha256")
    if (row.get("ordinal")!=ORDINAL or row.get("TRAIN_source_index")!=TRAIN_INDEX
        or row.get("expected_output_spike_counts")!=list(COUNTS)
        or row.get("expected_prediction")!=0
        or not isinstance(digest,str) or re.fullmatch(r"[0-9a-f]{64}",digest) is None):
        raise ValueError("selected scalar row identity")
    return digest


def selected_header(pilot_header,full_header,row):
    """Prove identical frozen non-pixel bytes by deriving both ways."""
    digest=selected_pixel_sha(row)
    q.exact(pilot_header,review.HEADER_SHA,"accepted trace-one workload")
    pixels=full_review.inputs(full_header)
    q.exact(pixels[:784],review.PIXELS_SHA,"accepted pilot pixels",784)
    chosen=q.exact(pixels[ORDINAL*784:(ORDINAL+1)*784],digest,"ordinal1023 pixels",784)
    old=prep.array("app_pixels","na_u8",pixels[:784])
    new=prep.array("app_pixels","na_u8",chosen)
    selected=n.replace(pilot_header.decode("ascii"),old,new)
    from_full=n.replace(full_header.decode("ascii"),"#define APP_FRAMES 1024U\n","#define APP_FRAMES 1U\n")
    from_full=n.replace(from_full,"#define APP_TRACE 0U\n","#define APP_TRACE 1U\n")
    from_full=n.replace(from_full,prep.array("app_pixels","na_u8",pixels),new)
    if selected!=from_full:
        raise ValueError("frozen weights/records/header differ between accepted profiles")
    return selected.encode("ascii"),pixels


def selected_record(old,header,row):
    digest=selected_pixel_sha(row)
    if (old.get("header_sha256")!=review.HEADER_SHA or old.get("selected_pixels_sha256")!=review.PIXELS_SHA
        or (old.get("first"),old.get("frames"),old.get("hidden"),old.get("lanes"),old.get("window"))!=(0,1,1000,8,97536)
        or old.get("trace") is not True or old.get("pool_sha256")!=b.POOL_SHA
        or old.get("effective_weights_sha256")!=b.WEIGHT_SHA
        or old.get("comparison_only_oracle_sha256")!=b.ORACLE_SHA or old.get("physical_authorized") is not False):
        raise ValueError("trace-one workload identity")
    return dict(old,profile="NPS1_TRACK_B_SELECTED_TRACE_LINUX_BINDING_REVIEW_ONLY",
        first=ORDINAL,selected_pixels_sha256=digest,header_sha256=q.sha(header),
        original_header_sha256=review.HEADER_SHA,physical_authorized=False)


def selected_reference(header,row,raw):
    """Host-only scalar recurrence and cross-check of the accepted final untraced row."""
    digest=selected_pixel_sha(row)
    q.exact(raw,FULL_CAPTURE_SHA,"accepted full1024 capture",86016)
    fields=struct.unpack_from("<17I",raw,1023*84)
    begin,end=struct.unpack_from("<QQ",raw,1023*84+68)
    if fields!=(1024,0,*COUNTS,*review.COUNTERS,0) or end-begin!=353650857 or not 0<begin<end:
        raise ValueError("accepted final untraced row mismatch")
    a,c,pixels=review.inputs(header)
    q.exact(pixels,digest,"selected recurrence pixels",784)
    counts,prediction,trace=review.reference(a,c,pixels)
    if counts!=COUNTS or prediction!=0 or len(trace)!=26260:
        raise ValueError("independent selected recurrence disagreement")
    return dict(ordinal=ORDINAL,TRAIN_source_index=TRAIN_INDEX,pixels_sha256=digest,
        counts=list(counts),prediction=prediction,reference_trace_rows=len(trace),
        reference_trace_fields=3*len(trace),reference_trace_sha256=q.sha(b"".join(struct.pack("<IIi",*r) for r in trace)),
        original_scalar_fnv64="0xF615552903E6C50F",fnv_scope_reproduced=False,
        accepted_untraced_service_ns=end-begin,physical_trace_observed=False,
        comparison_only=True,physical_authorized=False)


def plan_selected():
    plan=n.plan(True,1)
    if (plan["memory"]["capture_bytes"]!=CAPTURE_BYTES or plan["memory"]["trace_workspace_bytes"]!=315120
        or plan["memory"]["pixel_bytes"]!=784 or plan["counters"]["axi_bytes"]!=2665728):
        raise ValueError("selected trace geometry")
    return dict(plan,ordinal=ORDINAL,TRAIN_source_index=TRAIN_INDEX,commands=27,
        ticks=26,neuron_updates=26260,capture_lines=4926,separate_session=True)


def physical_record(raw,sha,size,revision,launcher,guard_sha,frames):
    d=q.records(q.exact(raw,sha,"accepted physical original",size))
    if d["owner_revision.txt"].decode().strip()!=revision:
        raise ValueError("physical revision")
    q.exact(d["attempt.json"],guard_sha,"consumed guard")
    r=json.loads(d["application_session_result.json"])
    if (r.get("status")!=launcher.SUCCESS or r.get("frames")!=frames
        or any(r.get(k) is not True for k in ("host_complete","physical_ddr_verified","arm_observed","attempt_reserved"))
        or any(r.get(k) is not False for k in ("physical_acceptance","allocation_release_authorized"))):
        raise ValueError("physical receipt scope")
    return d


def accepted(base,raw,pilot_raw,linux_raw,rev):
    full=physical_record(raw,FULL_SHA,84699529,FULL_REV,population,FULL_GUARD,1024)
    phys=physical_record(pilot_raw,PILOT_SHA,48753505,PILOT_REV,pilot,PILOT_GUARD,1)
    if len(full)!=194 or len(phys)!=161:
        raise ValueError("accepted physical ledger count")
    for d,launcher,owner,guard_sha in ((full,population,FULL_REV,FULL_GUARD),(phys,pilot,PILOT_REV,PILOT_GUARD)):
        pilot.pack.source_identity(d,launcher.INPUTS,owner,rev)
        path=base/launcher.ATTEMPT
        if path.is_symlink() or q.exact(path.read_bytes(),guard_sha,"persistent consumed guard")!=d["attempt.json"]:
            raise ValueError("persistent guard mismatch")
    fp=q.records(q.exact(full["accepted_"+population.pack.ARCHIVE],population.PACK_SHA,"accepted full1024 pack"))
    pk=q.records(q.exact(phys["accepted_"+pilot.pack.ARCHIVE],pilot.PACK_SHA,"accepted trace-one pack"))
    if len(fp)!=163 or len(pk)!=132:
        raise ValueError("accepted pack ledger count")
    for d,p,launcher in ((full,fp,population),(phys,pk,pilot)):
        if d["manifest.json"]!=p["manifest.json"]:
            raise ValueError("accepted manifest mismatch")
        runner,values,tm=launcher.transport(p,json.loads(p["manifest.json"]))
        if (d[q.RUNNER]!=runner or json.loads(d["transport_manifest.json"])!=tm
            or d["verified_bundle/"+q.BIT]!=p[q.BIT]
            or any(d["verified_bundle/payloads/"+k]!=v for k,v in values.items())):
            raise ValueError("accepted staged identity")
        for row in tm["payloads"]:
            if "address" in row and d["ddr_readbacks/"+row["name"]]!=values[row["name"]]:
                raise ValueError("accepted DDR readback identity")
    # Reopen original Linux evidence, but do not run its native build again.
    route.verify_linux(linux_raw,rev)
    ld=q.records(linux_raw)
    bit=q.exact(pk[q.BIT],BIT_SHA,"trace-on bitstream")
    vals={name:pk["payloads/"+name] for name in pilot.pack.NAMES}
    q.exact(vals["fsbl.elf"],pilot.pack.native.FSBL_SHA,"trace-on protected FSBL")
    q.exact(vals["pmufw.elf"],pilot.pack.native.fs.prior.PMU_SHA,"accepted PMU")
    if (ld["effective/"+HEADER]!=pk["m08_application_workload.h"] or ld["workload.json"]!=pk["workload.json"]
        or ld["linux_Image_padded.bin"]!=vals["linux_Image.bin"] or ld["bl33.bin"]!=vals["bl33_load0.bin"]
        or ld["initramfs.cpio"]!=vals["initramfs.cpio"]):
        raise ValueError("accepted trace-on Linux/pack mismatch")
    # Authenticate the entire original oracle and cross-check all 1024 rows
    # against the immutable pool before taking the selected row's digest.
    oracle=full["comparison_only_scalar_oracle.json"]
    rows=full_review.expected_rows(fp["m08_application_workload.h"],fp["workload.json"],oracle)
    row=rows[ORDINAL]
    header,_=selected_header(pk["m08_application_workload.h"],fp["m08_application_workload.h"],row)
    reference=selected_reference(header,row,full["inference_capture.bin"])
    workload=selected_record(json.loads(ld["workload.json"]),header,row)
    return full,phys,ld,bit,vals,header,workload,reference


def build(base,out,physical,pilot_original,linux_original,cross):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",frames=1,trace=True,ordinal=ORDINAL,physical_authorized=False,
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
        raw=physical.read_bytes();pr=pilot_original.read_bytes();lr=linux_original.read_bytes()
        full,phys,ld,bit,vals,header,workload,reference=accepted(base,raw,pr,lr,rev)
        q.put_json(receipt,"workload.json",workload)
        q.put_json(receipt,"selected_plan.json",plan_selected())
        q.put_json(receipt,"comparison_only_reference.json",reference)
        save("accepted_original_full1024_physical.tar.gz",raw)
        save("accepted_original_trace_one_physical.tar.gz",pr)
        save("accepted_original_trace_one_linux.tar.gz",lr)
        save("consumed_full1024_attempt.json",full["attempt.json"])
        save("consumed_trace_one_attempt.json",phys["attempt.json"])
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
        sizes=l.check_symbols((receipt/"owner_readelf.txt").read_text(),True,1)
        extent=n.image_extent(image)
        q.put_json(receipt,"owner_memory.json",dict(symbol_bytes=sizes,image_bytes=len(image),image_runtime_extent=extent))
        replay=out/"replayed_Image"
        run([cross+"objcopy",*l.old_build.replay_args((receipt/"Image.cmd").read_text(),cross),obj/"vmlinux",replay],"image_replay.txt")
        if replay.read_bytes()!=image:raise ValueError("Image replay mismatch")
        l.require_config_unchanged(cfg,(obj/".config").read_bytes())
        if any((src/name).read_bytes()!=v for name,v in effective.items() if not name.startswith("review/")):
            raise ValueError("effective Linux source drift")
        result["linux_built"]=True
        # Identical capture size and console implementation: reuse the exact
        # previously linked PID1/initramfs and BL33 rather than recompiling.
        for name in ("application_disabled.dtb","bl33.bin","bl33.elf","init.elf","initramfs.cpio"):
            save(name,ld[name])
        initrd=ld["initramfs.cpio"]
        if initrd!=l.console.cpio(ld["init.elf"]):
            raise ValueError("original initramfs replay")
        dt,mem,res=boot.final_dt(ld["application_disabled.dtb"],receipt/"application_candidate.dtb",initrd,(99999001,99999001))
        if dt!=vals["linux.dtb"]:
            raise ValueError("unchanged trace-on bound DT not reproduced")
        plan=boot.layout(image,dt,initrd)
        if [plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]]!=extent:raise ValueError("kernel runtime extent")
        plan["dma_reserved"]=[n.BASE,n.BASE+n.RESERVATION]
        used=dict(kernel=extent,dt=plan["dt"],initrd=plan["initrd"],bl33=plan["bl33"])
        boot.validate_ranges(used,mem,res)
        q.put_json(receipt,"boot_layout.json",dict(plan=plan,used=used,memory=mem,reserved=res))
        padded=image+bytes(plan["image_size"]-len(image));save("linux_Image_padded.bin",padded)
        for name,data in (("nps1_application.bit",bit),("protected_fsbl.elf",vals["fsbl.elf"]),("accepted_test3_pmufw.elf",vals["pmufw.elf"])):
            save(name,data)
        h,m,digest=prep.package_header(prep.fmt.Layout(1000,8,True),
            dict(image=padded,dtb=dt,initrd=initrd,bl33=ld["bl33.bin"]),
            dict(bitstream=q.sha(bit),pmu=q.sha(vals["pmufw.elf"]),fsbl=q.sha(vals["fsbl.elf"])),q.sha(header))
        save("binding/m08_application_package.h",h.encode())
        q.put_json(receipt,"binding/binding.json",dict(binding=m,binding_sha256=digest))
        result.update(status=PASS,binding_created=True,binding_sha256=digest,
            image_sha256=q.sha(image),padded_image_sha256=q.sha(padded),dt_sha256=q.sha(dt),
            initrd_sha256=q.sha(initrd),capture_bytes=CAPTURE_BYTES,
            selected_pixels_sha256=reference["pixels_sha256"],comparison_oracle_sha256=b.ORACLE_SHA)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        if (obj/".config").is_file():save("resolved.config",(obj/".config").read_bytes())
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("physical","pilot-original","linux-original","out"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args();base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_track_b_selected_trace_linux_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh selected trace M08 output required")
    for path,name in ((a.physical,population.ARCHIVE),(a.pilot_original,pilot.ARCHIVE),(a.linux_original,l.ARCHIVE)):
        if path.is_symlink() or not path.is_file() or path.resolve().parent.parent!=base or path.name!=name:
            p.error("original M08 receipt required: "+name)
    return build(base,out,a.physical,a.pilot_original,a.linux_original,a.cross)


if __name__=="__main__":raise SystemExit(main())
