#!/usr/bin/env python3
"""Exact owner-reported Track B trace1 Linux receipt -> offline route only."""
import argparse
import json
import math
from pathlib import Path
import shutil
import tarfile
import tempfile

import m08_application_track_b_linux as l
import m08_m085_qualified_physical_session as q
from m08_m085_native_boot_review import collect
from m08_m085_static_linux_review import run
from m08_m085_boot_integration_review import layout,validate_ranges

ROOT=l.n.ROOT
SELF="scripts/m08_application_track_b_native_route.py"
TEST="tests/test_m08_application_track_b_native_route.py"
LINUX_REV="45588cbd62aa92660238cbfe23bba8282cf34c6a"
LINUX_SHA="782faa0fd456e168523682f3ac95f9999dadf315adf6f655ad448bc3fda2f85e"
CONFIG_SHA="723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595"
RESOLVED_SHA="05b88afaf7acb772b533967d354da16bf932981539b98bcf7ff1c56198dd2032"
COMPILER_SHA="d6353e998f2f650b5ba63d276aedb59aa8ddf2972cf583d2f0cdc48fe6029c2c"
HEADER_SHA="06965a63e458fe8148d4e4e6ddd75365d22a1d7f5ccbb133873a5cdd65ea8495"
PIXELS_SHA="5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3"
ARCHIVE="original_application_track_b_native_route.tar.gz"
PASS="M08_TRACK_B_NATIVE_ROUTE_REVIEW_ONLY"
SCRIPT="route_only.tcl"
INPUTS=tuple(dict.fromkeys((*l.INPUTS,SELF,TEST,
    "scripts/m08_m085_static_linux_review.py","scripts/m08_m085_boot_integration_review.py",
    "scripts/m08_m085_native_boot_review.py","scripts/m08_m085_qualified_physical_session.py")))
sha=q.sha


def exact_json(actual,expected,label):
    if json.dumps(actual,sort_keys=True)!=json.dumps(expected,sort_keys=True):
        raise ValueError(label)


def check_result(r):
    if (r.get("status")!=l.PASS or r.get("profile")!="trace_on" or
        any(r.get(k) is not True for k in ("linux_built","route_prepared")) or
        any(r.get(k) is not False for k in ("physical_authorized","board_access","vivado_run",
            "owner_enabled","firmware_binding","bitstream_created","dt_enabled",
            "console_route_final","bl31_built")) or "error" in r):
        raise ValueError("not successful disabled Track B Linux receipt")


def staged_manifest():
    profiles={}
    for name,(trace,frames) in l.PROFILES.items():
        files=l.n.source_files(trace)
        profiles[name]=dict(l.n.plan(trace,frames),files={p:sha(v) for p,v in files.items()})
    return dict(status="M08_TRACK_B_NATIVE_GEOMETRY_SOURCE_ONLY",
                original_admission_header_sha256=l.n.HEADER_SHA,original_git_blobs=l.n.PINS,
                profiles=profiles,native_route=False,firmware_binding=False,physical_authorized=False)


def subset(d,prefix):
    return {k[len(prefix):]:v for k,v in d.items() if k.startswith(prefix)}


def verify_linux(raw,rev):
    q.exact(raw,LINUX_SHA,"owner-reported successful trace1 Linux original")
    d=q.records(raw)
    if d["owner_revision.txt"].decode().strip()!=LINUX_REV:
        raise ValueError("Linux receipt revision")
    if set(subset(d,"inputs/"))!=set(l.INPUTS):
        raise ValueError("Linux receipt input set")
    for name,v in subset(d,"inputs/").items():
        if v!=q.git_bytes(LINUX_REV,name) or v!=q.git_bytes(rev,name) or v!=(ROOT/name).read_bytes():
            raise ValueError("Linux receipt committed source "+name)
    r=json.loads(d["result.json"]);check_result(r)
    cfg=q.exact(d["accepted.config"],CONFIG_SHA,"accepted config")
    resolved=q.exact(d["resolved.config"],RESOLVED_SHA,"actual resolved config")
    compiler=q.exact(d["compiler.txt"],COMPILER_SHA,"actual compiler log")
    l.require_config_unchanged(resolved,d["prebuild.config"])
    review=l.review_config(cfg,resolved,compiler)
    exact_json(json.loads(d["config_review.json"]),review,"configuration review")
    exact_json(r["config_review"],review,"result configuration review")
    original=l.n.verify_admission_record(json.loads(d["original_workload.json"]))
    raw_header=q.exact(d["original_workload.h"],l.n.HEADER_SHA,"original workload header")
    header,pixels=l.select_header(raw_header,True)
    q.exact(header,HEADER_SHA,"derived trace1 header")
    q.exact(pixels,PIXELS_SHA,"original first pixel frame",784)
    w=dict(original,profile="NPS1_TRACK_B_DISABLED_LINUX_INPUTS_ONLY",
        trace=True,frames=1,header_sha256=HEADER_SHA,selected_pixels_sha256=PIXELS_SHA,
        original_header_sha256=l.n.HEADER_SHA)
    exact_json(json.loads(d["workload.json"]),w,"trace1 workload")
    exact_json(json.loads(d["source_manifest.json"]),staged_manifest(),"original stage manifest")
    files=l.n.source_files(True)
    if subset(d,"staged/")!=files or d[SCRIPT]!=l.route_tcl(True):
        raise ValueError("staged RTL or Tcl identity")
    upstream=subset(d,"upstream/")
    if set(upstream)!=set(l.linux.PINS) or any(l.n.blob(v)!=l.linux.PINS[k] for k,v in upstream.items()):
        raise ValueError("upstream Linux source pins")
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for name,v in files.items():
            f=root/"trace_on"/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
        effective,meta=l.kernel_overlay(header,w,upstream,root,"trace_on")
    if subset(d,"effective/")!=effective:
        raise ValueError("effective Linux overlay identity")
    exact_json(r["layout"],meta,"capture layout")
    for name in ("clone","checkout","config","kernel_build","owner_readelf","owner_disassembly",
                 "vmlinux_readelf","image_replay","base_dtb_build","dtc","dt_merge","dt_decompile",
                 "init_compile","init_readelf","init_disassembly","entry_compile","entry_link",
                 "entry_binary","entry_readelf"):
        if not d[name+".txt"].endswith(b"\nexit=0\n"):
            raise ValueError("native command not successful "+name)
    for name in ("owner_readelf.txt","vmlinux_readelf.txt"):
        if not all(x in d[name] for x in (b"AArch64",b"app_probe",b"app_capture_read",b"sysfs_create_bin_file")):
            raise ValueError("owner linked symbols")
    sizes=l.check_symbols(d["owner_readelf.txt"].decode(),True,1)
    image=d["Image"]
    extent=l.n.image_extent(image)
    if len(image)!=7794696 or extent!=[33554432,42532864]:
        raise ValueError("reported Image extent mismatch")
    exact_json(json.loads(d["owner_memory.json"]),dict(symbol_bytes=sizes,image_bytes=len(image),
        image_runtime_extent=extent),"owner memory review")
    dt=d["application_disabled.dtb"];initrd=d["initramfs.cpio"]
    memory,reserved=l.old_build.validate_dt(dt)
    if initrd!=l.console.cpio(d["init.elf"]) or not 0<len(d["bl33.bin"])<=4096:
        raise ValueError("initrd or BL33 extent")
    plan=layout(image,dt,initrd);plan["dma_reserved"]=[l.n.BASE,l.n.BASE+l.n.RESERVATION]
    expected=dict(kernel_entry=33554432,image_size=8978432,text_offset=0,flags=10,
        dt=[100663296,100709366],initrd=[102760448,102763820],
        bl33=[134217728,134221824],bl31_reserved=[0,2097152],
        dma_reserved=[2145386496,2146435072])
    exact_json(plan,expected,"reported boot plan")
    exact_json(json.loads(d["boot_layout.json"]),plan,"archived boot plan")
    used=dict(kernel=extent,dt=plan["dt"],initrd=plan["initrd"],bl33=plan["bl33"])
    exact_json(r["boot_spans"],used,"reported boot spans")
    validate_ranges(used,memory,reserved)
    if d["linux_Image_padded.bin"]!=image+bytes(plan["image_size"]-len(image)):
        raise ValueError("Image padding")
    return w,files,d[SCRIPT],dict(archive_sha256=LINUX_SHA,owner_revision=LINUX_REV,
        image_sha256=sha(image),padded_image_sha256=sha(d["linux_Image_padded.bin"]),
        dt_sha256=sha(dt),initrd_sha256=sha(initrd),bl33_sha256=sha(d["bl33.bin"]),
        boot_layout=plan,config_review=review,physical_authorized=False)


def parse_route(path):
    rows=path.read_text().splitlines()
    native=dict(x.split("=",1) for x in rows)
    if len(native)!=len(rows):raise ValueError("duplicate route result")
    expected={"status":"OFFLINE_NPS1_APPLICATION_ROUTE_ONLY","profile":"NPS1_TRACK_B_1000_8_TRACE",
        "geometry":"1000,8,1","window_bytes":"97536","pool_base":"0x7fe00000",
        "physical_release":"NO","bitstream":"NOT_CREATED","fan_request":"ACTIVE_LOW_CONSTANT_ZERO",
        "authority":"DOCUMENTED_APU_MID_HYPOTHESIS_NOT_PHYSICAL_ATTESTATION"}
    if any(native.get(k)!=v for k,v in expected.items()):raise ValueError("route result identity")
    period=float(native["pl0_period_ns"])
    if not math.isfinite(period) or abs(period-10)>0.001:raise ValueError("route clock")
    for kind in ("register","global"):
        values=[float(native[kind+"_"+delay+"_slack_ns"]) for delay in ("setup","hold")]
        if not all(map(math.isfinite,values)) or native[kind+"_timing_nonnegative"]!=str(int(min(values)>=0)):
            raise ValueError("timing report consistency")
    return native


def route(out,linux_archive):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"arm_authorized":False,
            "board_access":False,"bitstream_created":False,"route_observed":False}
    try:
        rev=q.current_revision()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        raw=linux_archive.read_bytes()
        workload,files,script,review=verify_linux(raw,rev)
        (receipt/"accepted_linux_sha256.txt").write_text(LINUX_SHA+"\n")
        (receipt/"linux_review.json").write_text(json.dumps(review,indent=2)+"\n")
        (receipt/"workload.json").write_text(json.dumps(workload,indent=2)+"\n")
        (receipt/"accepted_original_track_b_linux_build.tar.gz").write_bytes(raw)
        snap=out/"rtl_snapshot";snap.mkdir()
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            if data!=q.git_bytes(rev,name):raise ValueError("uncommitted input "+name)
            dest=receipt/"inputs"/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        for name,data in files.items():
            if name.startswith("rtl/"):
                (snap/Path(name).name).write_bytes(data)
                dest=receipt/"rtl_snapshot"/Path(name).name
                dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        (receipt/SCRIPT).write_bytes(script)
        vivado=shutil.which("vivado")
        if not vivado:raise ValueError("source Vivado 2025.2 settings")
        run([vivado,"-mode","batch","-source",receipt/SCRIPT,
             "-log",out/"vivado.log","-journal",out/"vivado.jou",
             "-tclargs",out,snap],out,receipt/"vivado_stdout.txt")
        native=parse_route(out/"native_route_result.txt")
        for name in ("route_drc.rpt","route_timing.rpt","route_utilization.rpt","route_clocks.rpt",
                     "route_status.rpt","route_methodology.rpt","clock_interaction.rpt","route_cdc.rpt",
                     "route_io.rpt","route_active.txt","synth_active.txt","validated_interfaces.txt",
                     "fan_routed.txt","console_ps.txt","impl_status.txt"):
            if not (out/name).is_file() or not (out/name).stat().st_size:
                raise ValueError("missing native report "+name)
        result.update(status=PASS,route_observed=True,native=native,
                      timing_nonnegative=native["register_timing_nonnegative"]=="1" and
                                         native["global_timing_nonnegative"]=="1",
                      native_acceptance=False,physical_authorized=False)
    except Exception as exc:result["error"]=str(exc)
    finally:
        forbidden=[p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file() and p.suffix.lower() in (".bit",".pdi",".xsa")]
        if forbidden:
            result.update(status="INCOMPLETE",error="unexpected programming/platform artifact",
                unexpected_outputs=forbidden,bitstream_created=any(x.endswith((".bit",".pdi")) for x in forbidden))
        for path in sorted(out.iterdir()):
            if path.is_file() and path.suffix in (".txt",".rpt",".log",".jou",".tcl",".v",".xdc"):
                shutil.copyfile(path,receipt/path.name)
        collect(out,receipt,"project",lambda p:p.suffix in (".bd",".xci",".hwh",".rpt") or
                p.name in ("psu_init.c","psu_init.h","psu_init.tcl","runme.log"))
        checkpoints=[{"path":p.relative_to(out).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p.read_bytes())}
                     for p in sorted((out/"project").rglob("*_routed.dcp")) if p.is_file()]
        (receipt/"routed_checkpoints.json").write_text(json.dumps(checkpoints,indent=2)+"\n")
        if result["route_observed"] and len(checkpoints)!=1:
            result.update(status="INCOMPLETE",error="unique routed checkpoint absent")
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix()
              for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(rows)+"\n")
        with tarfile.open(out/ARCHIVE,"x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--linux-archive",required=True,type=Path)
    a=p.parse_args()
    out=a.out.resolve(strict=True);base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_track_b_native_route_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh mktemp M08 route directory required")
    source=a.linux_archive
    if source.is_symlink() or not source.is_file() or source.resolve().parent.parent!=base or source.name!=l.ARCHIVE:
        p.error("existing exact original M08 Linux archive required")
    return route(out,source)


if __name__=="__main__":raise SystemExit(main())
