#!/usr/bin/env python3
"""Distinct packed-live route/kernel builds; exact accepted trace-off inputs.
No bitstream generation, firmware binding, board access, or physical release.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct

import m08_application_track_a_packed_live as opt
import m08_application_track_a_trace_off_native as old
import m08_application_track_a_trace_off_export as exported
import m08_application_track_a_trace_off_physical as physical
from m08_m085_boot_integration_review import find_archive, layout, validate_ranges

q=old.q
ROOT=q.ROOT
route=old.route
linux=old.linux
recovery=old.recovery
stage=old.stage
accepted=old.accepted
OWNER=old.OWNER
HEADER_PATH=old.HEADER_PATH
RUNTIME_PATH=str(Path(OWNER).with_name("m08_application_native.h"))
SOURCE_REV="727b93c98910da7a618b3ddacb82d49cefc7f9f1"
PHYSICAL_REV="917265cbe1d5aeb231d5e235689370f7eae8fb6c"
PHYSICAL_BYTES=11370360
GUARD_SHA="7331a435c31a37b30161115c066d6da6ed417123581fb4d7902e346885767735"
SELF="scripts/m08_application_track_a_packed_live_native.py"
TEST="tests/test_m08_application_track_a_packed_live_native.py"
PROFILE="NPS1_TRACK_A_32_8_PACKED_LIVE"
ROUTE_PASS="M08_TRACK_A_PACKED_LIVE_ROUTE_REVIEW_ONLY"
LINUX_PASS="M08_TRACK_A_PACKED_LIVE_LINUX_REVIEW_ONLY"
POP=old.profile.population
FRAMES=POP.FRAMES
FRAME_BYTES=POP.FRAME_BYTES
CAPTURE_BYTES=POP.CAPTURE_BYTES
CLOCK=POP.CLOCK
batch=POP.batch


def physical_control(raw):
    d=q.records(q.exact(raw,opt.BASELINE_PHYSICAL_SHA,"accepted trace-off physical original",PHYSICAL_BYTES))
    if len(d)!=143 or d["owner_revision.txt"].decode().strip()!=PHYSICAL_REV:
        raise ValueError("physical control identity")
    r=json.loads(d["application_session_result.json"])
    if (r["status"]!=physical.SUCCESS or r["frames"]!=1024 or r["verified_output_counts"]!=10240 or
        r["commands"]!=27648 or r["rcu_or_lockup_warnings"]!=0 or
        r["median_service_ns"]!=284483990 or r["population_span_ns"]!=291327666121 or
        any(r.get(k) is not True for k in ("host_complete","physical_ddr_verified","arm_observed","attempt_reserved"))):
        raise ValueError("physical control outcome")
    q.exact(d["accepted_original_track_a_trace_off_pack.tar.gz"],physical.PACK_SHA,"accepted control package",physical.PACK_BYTES)
    q.exact(d["attempt.json"],GUARD_SHA,"consumed trace-off guard")
    q.exact(d["original_consumed_attempt.json"],physical.BASELINE_GUARD_SHA,"consumed trace-on guard")
    q.exact(d["inference_capture.bin"],"4e899df8d87cdad4b534982d76c1dfaa2a3436a72971fe94100deb8910ad712c","accepted physical capture",86016)
    return d


def route_tcl(raw):
    return opt.replace(old.route_tcl(raw).decode("ascii"),"profile="+old.ROUTE_PROFILE,
                       "profile="+PROFILE).encode("ascii")


def parse_route(raw):
    s=raw.decode("ascii")
    values=old.parse_route(opt.replace(s,"profile="+PROFILE,"profile="+old.ROUTE_PROFILE).encode("ascii"))
    values["profile"]=PROFILE
    return values


def linux_overlay(d,files):
    effective={n[10:]:v for n,v in d.items() if n.startswith("effective/")}
    original=effective[RUNTIME_PATH]
    if original!=q.git_bytes(SOURCE_REV,opt.RUNTIME) or files[opt.RUNTIME]!=opt.derive(opt.RUNTIME,original):
        raise ValueError("packed runtime delta")
    q.exact(effective[HEADER_PATH],exported.HEADER_SHA,"unchanged trace-off workload")
    if effective[OWNER]!=old.profile.live_owner(q.git_bytes(SOURCE_REV,old.profile.OWNER)):
        raise ValueError("unchanged scheduled owner")
    effective[RUNTIME_PATH]=files[opt.RUNTIME]
    return effective


def stage_inputs(receipt,rd,ld,rev):
    # Reuse all sources from exact accepted route/Linux receipts.
    source={}
    for d in (rd,ld):
        for n,v in d.items():
            if n.startswith("inputs/"):
                if n in source and source[n]!=v:
                    raise ValueError("accepted input disagreement "+n)
                source[n]=v
    extra=(SELF,TEST,"scripts/m08_application_track_a_packed_live.py",
           "tests/test_m08_application_track_a_packed_live.py",
           "scripts/m08_application_track_a_trace_off_export.py",
           "scripts/m08_application_track_a_trace_off_physical.py")
    for name in extra:
        v=old.checked_source(name,rev)
        if name not in (SELF,TEST) and v!=q.git_bytes(SOURCE_REV,name):
            raise ValueError("source dependency drift "+name)
        source["inputs/"+name]=v
    for name,v in source.items():
        if v!=old.checked_source(name[7:],rev):
            raise ValueError("accepted source drift "+name)
        q.write(receipt,name,v)
    files={name:opt.derive(name,old.checked_source(name,rev)) for name in opt.PINS}
    if files[opt.TOP]!=rd["route_snapshot/"+Path(opt.TOP).name]:
        raise ValueError("trace-off top drift")
    for name in (opt.BULK,opt.CONTROL):
        if rd["route_snapshot/"+Path(name).name]!=q.git_bytes(SOURCE_REV,name):
            raise ValueError("accepted transport source drift")
    linux_overlay(ld,files)
    files[old.HEADER]=ld["candidate/"+old.HEADER]
    files["workload.json"]=ld["candidate/workload.json"]
    for name,v in files.items():
        q.write(receipt,"candidate/"+name,v)
    q.put_json(receipt,"source_manifest.json",{"profile":PROFILE,"source_revision":SOURCE_REV,
        "candidate_sha256":{name:q.sha(v) for name,v in files.items()},
        "normal_abi":opt.NORMAL_ABI,"traffic":opt.traffic(),"physical_authorized":False,
        "capture_bytes":CAPTURE_BYTES,"hardware_trace":False,"capture_trace":False,
        "timing_instrumentation_changed":False})
    return files


def do_route(out,receipt,rd,files,rev):
    snap=out/"rtl_snapshot";snap.mkdir()
    for name in route.SOURCES:
        leaf=Path(name).name
        raw=old.checked_source(name,rev)
        original=rd["route_snapshot/"+leaf]
        if name!=opt.TOP and original!=raw:
            raise ValueError("accepted route snapshot drift "+name)
        value=files.get(name,original)
        q.write(receipt,"route_snapshot/"+leaf,value)
        q.write(snap,leaf,value)
    tcl=route_tcl(old.checked_source(route.SCRIPT,rev))
    q.write(receipt,"route_snapshot/route.tcl",tcl)
    vivado=shutil.which("vivado")
    if not vivado:
        raise ValueError("source Vivado 2025.2 settings")
    linux.run([vivado,"-mode","batch","-source",receipt/"route_snapshot/route.tcl",
        "-log",out/"vivado.log","-journal",out/"vivado.jou","-tclargs",out,snap],
        out,receipt/"vivado_stdout.txt")
    return parse_route((out/"native_route_result.txt").read_bytes())


def do_linux(out,receipt,d,files,base,cross):
    # Build only changed kernel. Retain unchanged accepted DT, initramfs and BL33.
    src = out/"linux";obj = out/"build";obj.mkdir()
    def run(args, name, cwd=out, env=None):
        linux.run(args,cwd,receipt/name,env)
    for tool in ("git","make","gcc","flex","bison","bc",cross+"gcc",cross+"readelf",cross+"objdump",cross+"objcopy",cross+"ld"):
        if not shutil.which(tool):
            raise ValueError("missing tool "+tool)
    original = find_archive(base,"original_static_linux_review.tar.gz",recovery.console.PRIOR).parent/"linux"
    run(["git","clone","--no-hardlinks","--no-checkout",original,src],"clone.txt")
    run(["git","checkout","--detach",linux.REV],"checkout.txt",src)
    upstream = stage.check_checkout(src,linux.REV,linux.PINS)
    if upstream != {n[9:]:v for n,v in d.items() if n.startswith("upstream/")}:
        raise ValueError("vendor source drift")
    for n,v in upstream.items():
        q.write(receipt,"upstream/"+n,v)
    effective = linux_overlay(d,files)
    for n,v in effective.items():
        q.write(receipt,"effective/"+n,v)
        if not n.startswith("review/"):
            target = src/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(v)
    cfg = d["resolved.config"]
    q.write(receipt,"accepted.config",cfg)
    linux.verify_config(cfg.decode())
    (obj/".config").write_bytes(cfg)
    env = dict(os.environ)
    for k in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES","KCONFIG_CONFIG","KCONFIG_ALLCONFIG"):
        env.pop(k,None)
    cmd = ["make","-j2","ARCH=arm64","CROSS_COMPILE="+cross,"O="+str(obj)]
    run([cross+"gcc","--version"],"compiler.txt")
    run(cmd+["olddefconfig"],"config.txt",src,env)
    if (obj/".config").read_bytes()!=cfg:
        raise ValueError("resolved config drift")
    run(cmd+["Image"],"kernel_build.txt",src,env)
    log=(receipt/"kernel_build.txt").read_text()
    if not re.search(r"\bCC\s+drivers/misc/nps1_application/m08_application_static_owner\.o\b",log) or not re.search(r"\bLD\s+vmlinux\b",log):
        raise ValueError("native owner compile/link missing")
    owner=obj/OWNER.replace(".c",".o")
    image=(obj/"arch/arm64/boot/Image").read_bytes()
    for path,name in ((owner,"owner.o"),(obj/"vmlinux","vmlinux"),
                      (obj/"arch/arm64/boot/.Image.cmd","Image.cmd")):
        q.write(receipt,name,path.read_bytes())
    q.write(receipt,"Image",image)
    run([cross+"readelf","-h","-sW",owner],"owner_readelf.txt")
    run([cross+"objdump","-dr",owner],"owner_disassembly.txt")
    run([cross+"readelf","-h","-lW","-sW",obj/"vmlinux"],"vmlinux_readelf.txt")
    for name in ("owner_readelf.txt","vmlinux_readelf.txt"):
        if not all(x in (receipt/name).read_text() for x in
                   ("AArch64","app_probe","app_capture_read","sysfs_create_bin_file")):
            raise ValueError("linked owner symbols")
    if "cdns_uart_probe" not in (receipt/"vmlinux_readelf.txt").read_text():
        raise ValueError("UART not linked")
    accepted.check_calls((receipt/"owner_disassembly.txt").read_text())
    for name,v in effective.items():
        if not name.startswith("review/") and (src/name).read_bytes()!=v:
            raise ValueError("effective source drift "+name)
    replay=out/"replayed_Image"
    run([cross+"objcopy",*recovery.replay_args((receipt/"Image.cmd").read_text(),cross),
         obj/"vmlinux",replay],"image_replay.txt")
    if replay.read_bytes()!=image or (obj/".config").read_bytes()!=cfg:
        raise ValueError("Image replay/config mismatch")
    q.write(receipt,"resolved.config",cfg)
    dt=d["retained/application_disabled.dtb"];initrd=d["retained/initramfs.cpio"]
    memory,reserved=recovery.validate_dt(dt)
    plan=layout(image,dt,initrd)
    prior=layout(d["Image"],dt,initrd)
    used={"kernel":(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
          "dt":plan["dt"],"initrd":plan["initrd"],"bl33":plan["bl33"]}
    validate_ranges(used,memory,reserved)
    if plan["kernel_entry"]!=0x02000000:
        raise ValueError("unexpected kernel entry")
    # An altered kernel extent is recorded, not silently accepted for transport.
    q.put_json(receipt,"boot_layout.json",{"plan":plan,"prior":prior,"used":used,
        "memory":memory,"reserved":reserved,"same_layout":plan==prior})
    q.write(receipt,"linux_Image_padded.bin",image+bytes(plan["image_size"]-len(image)))
    for name in ("application_disabled.dtb","initramfs.cpio","init.elf","bl33.bin","bl33.elf"):
        q.write(receipt,"retained/"+name,d["retained/"+name])
    return {"boot_spans":used,"retained_layout":plan==prior,"capture_bytes":86016,
            "owner_enabled":False,"dt_enabled":False,"bl31_built":False}



def review_capture(raw,model):
    """Readout parity for every image and monotone raw-ns service intervals."""
    if len(raw)!=CAPTURE_BYTES:raise ValueError("population capture extent")
    a,b,pool=model
    if len(pool)!=FRAMES*784:raise ValueError("population pixel extent")
    rows=[];previous_end=0
    for i in range(FRAMES):
        frame=raw[i*FRAME_BYTES:(i+1)*FRAME_BYTES]
        fields=struct.unpack_from("<17I",frame)
        counts,pred,_=batch.pilot.reference(a,b,pool[i*784:(i+1)*784])
        if fields!=(i+1,pred,*counts,27,194,27,56576,0):
            raise ValueError("population frame/readout/counters "+str(i+1))
        begin,end=struct.unpack_from("<QQ",frame,68)
        if not 0<begin<end or begin<previous_end:raise ValueError("population clock order "+str(i+1))
        previous_end=end
        rows.append({"frame":i+1,"prediction":pred,"counts":list(counts),"start_raw_ns":begin,
                     "end_raw_ns":end,"service_ns":end-begin})
    ordered=sorted(r["service_ns"] for r in rows)
    median=(ordered[(FRAMES-1)//2]+ordered[FRAMES//2])/2
    return {"frames":FRAMES,"capture_sha256":q.sha(raw),"clock":CLOCK,"hardware_trace":False,
            "capture_trace":False,"transport":"PACKED_LIVE","normal_abi":opt.NORMAL_ABI,"median_service_ns":median,"p95_service_ns":ordered[(95*FRAMES+99)//100-1],
            "sum_service_ns":sum(ordered),"population_span_ns":rows[-1]["end_raw_ns"]-rows[0]["start_raw_ns"],
            "commands":FRAMES*27,"reported_read_bursts":FRAMES*194,"reported_write_bursts":FRAMES*27,
            "reported_axi_bytes":FRAMES*56576,"physical_acceptance":False,"per_frame":rows}



def build(mode,out,base,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","mode":mode,"physical_authorized":False,
            "board_access":False,"bitstream_created":False,"firmware_binding":False}
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        raw=find_archive(base,physical.ARCHIVE,opt.BASELINE_PHYSICAL_SHA).read_bytes()
        control=physical_control(raw)
        if (base/physical.ATTEMPT).read_bytes()!=control["attempt.json"] or (
                base/physical.baseline_physical.ATTEMPT).read_bytes()!=control["original_consumed_attempt.json"]:
            raise ValueError("preserve consumed physical guards")
        route_raw=find_archive(base,exported.ROUTE_ARCHIVE,exported.ROUTE_SHA).read_bytes()
        linux_raw=find_archive(base,exported.LINUX_ARCHIVE,exported.LINUX_SHA).read_bytes()
        rd,ld=exported.verify_receipts(route_raw,linux_raw,rev)
        q.put_json(receipt,"accepted_inputs.json",{"physical_sha256":opt.BASELINE_PHYSICAL_SHA,
            "physical_guard_sha256":GUARD_SHA,"route_sha256":exported.ROUTE_SHA,
            "linux_sha256":exported.LINUX_SHA,"source_revision":SOURCE_REV})
        files=stage_inputs(receipt,rd,ld,rev)
        if mode=="route":
            result["native"]=do_route(out,receipt,rd,files,rev)
            result["status"]=ROUTE_PASS
        else:
            result.update(do_linux(out,receipt,ld,files,base,cross))
            result["status"]=LINUX_PASS
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        if mode=="route":
            try:
                checkpoints=old.route_evidence(out,receipt)
                if result["status"]==ROUTE_PASS and len(checkpoints)!=1:
                    raise ValueError("unique routed checkpoint absent")
            except Exception as exc:
                result.update(status="INCOMPLETE",evidence_error=str(exc))
        q.put_json(receipt,"result.json",result)
        q.seal(out,"original_track_a_packed_live_"+mode+".tar.gz")
    print(json.dumps(result,indent=2))
    return 0 if result["status"] in (ROUTE_PASS,LINUX_PASS) else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("route","linux"))
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_packed_live_"+a.mode+"_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh mode-specific evidence directory required")
    return build(a.mode,out,base,a.cross)


if __name__=="__main__":
    raise SystemExit(main())
