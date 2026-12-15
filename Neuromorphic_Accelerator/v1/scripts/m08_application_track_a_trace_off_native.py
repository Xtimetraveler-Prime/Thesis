#!/usr/bin/env python3
"""Trace-off native route and kernel-only build, separate receipts, no board/export."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import m08_application_track_a_trace_off as profile
import m08_application_native_route as route
import m08_application_track_a_population_recovery_native as accepted
import m08_application_track_a_population_recovery_linux as recovery
import m08_application_stage_native as stage
from m08_m085_boot_integration_review import find_archive, layout, validate_ranges
from m08_m085_native_boot_review import collect

q = profile.q
linux = recovery.linux
ROOT = q.ROOT
SELF = "scripts/m08_application_track_a_trace_off_native.py"
TEST = "tests/test_m08_application_track_a_trace_off_native.py"
PROFILE_REV = "c002f03f4bd92694604ee3c7cc527ffe5dac0ae5"
ROUTE_REV = "5d9b6b9dedb77ddfd601ca5bb454602b6f293be1"
HEADER = "m08_application_workload.h"
OWNER = recovery.OWNER_PATH
HEADER_PATH = str(Path(OWNER).with_name(HEADER))
ROUTE_PROFILE = "NPS1_TRACK_A_32_8_LIVE"
ROUTE_PASS = "M08_TRACK_A_TRACE_OFF_ROUTE_REVIEW_ONLY"
LINUX_PASS = "M08_TRACK_A_TRACE_OFF_LINUX_REVIEW_ONLY"


def baseline(raw):
    d = q.records(q.exact(raw, accepted.LINUX_SHA, "accepted scheduled Linux archive", accepted.LINUX_BYTES))
    if len(d) != 81 or d["owner_revision.txt"].decode().strip() != accepted.OWNER:
        raise ValueError("baseline receipt identity")
    r = json.loads(d["result.json"])
    if r["status"] != recovery.PASS or r["linux_built"] is not True or any(
        r.get(k) is not False for k in ("physical_authorized","board_access","owner_enabled",
            "dt_enabled","vivado_run","console_route_final","bl31_built")):
        raise ValueError("baseline status")
    if r["layout"]["capture_bytes"] != 86016 or r["layout"]["inter_frame_cond_resched"] is not True:
        raise ValueError("baseline timing/capture")
    q.exact(d["effective/"+HEADER_PATH], profile.BASE_HEADER_SHA, "accepted workload")
    q.exact(d["effective/"+OWNER], recovery.NEW_OWNER_SHA, "accepted scheduled owner")
    q.exact(d["resolved.config"], recovery.old.CONFIG_SHA, "closed Linux config", 41031)
    if d["accepted.config"] != d["resolved.config"]:
        raise ValueError("baseline config")
    return d


def checked_source(name, rev):
    raw = (ROOT/name).read_bytes()
    if raw != q.git_bytes(rev,name):
        raise ValueError("uncommitted source "+name)
    return raw


def source_candidate(d):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p/HEADER).write_bytes(d["effective/"+HEADER_PATH])
        (p/"workload.json").write_bytes(d["workload.json"])
        return profile.candidate(p)


def route_tcl(raw):
    if linux.blob(raw) != "1540810e7345f82e896780392c9b16f0466fd9c5":
        raise ValueError("original route Tcl identity")
    s = raw.decode("ascii")
    s = profile.replace(s, "profile=NPS1_TRACK_A_32_8_TRACE", "profile="+ROUTE_PROFILE)
    s = profile.replace(s, "geometry=32,8,1", "geometry=32,8,0")
    return s.encode("ascii")


def parse_route(raw):
    lines = raw.decode("ascii").splitlines()
    values = dict(line.split("=",1) for line in lines)
    if len(lines) != len(values):
        raise ValueError("duplicate route fields")
    expected = {"status":"OFFLINE_NPS1_APPLICATION_ROUTE_ONLY","profile":ROUTE_PROFILE,
        "geometry":"32,8,0","window_bytes":"4608","pool_base":"0x7fe00000",
        "physical_release":"NO","bitstream":"NOT_CREATED","fan_request":"ACTIVE_LOW_CONSTANT_ZERO",
        "register_timing_nonnegative":"1","global_timing_nonnegative":"1"}
    if any(values.get(k) != v for k,v in expected.items()):
        raise ValueError("route identity/timing flags")
    period = float(values["pl0_period_ns"])
    slacks = [float(values[k+"_slack_ns"]) for k in
              ("register_setup","register_hold","global_setup","global_hold")]
    if not math.isfinite(period) or abs(period-10)>0.001 or any(
        not math.isfinite(x) or x<0 for x in slacks):
        raise ValueError("route timing")
    return values


def linux_overlay(d, files):
    effective = {n[10:]:v for n,v in d.items() if n.startswith("effective/")}
    # Original effective driver/header must be the exact reverse of the new delta.
    if (files[HEADER].replace(b"#define APP_TRACE 0U\n",b"#define APP_TRACE 1U\n",1)
        != effective[HEADER_PATH] or
        files[profile.OWNER].replace(b"static_assert(APP_TRACE==0 && APP_FRAMES==1024U);",
            b"static_assert(APP_TRACE==1 && APP_FRAMES==1024U);",1) != effective[OWNER]):
        raise ValueError("unexpected Linux source delta")
    effective[HEADER_PATH] = files[HEADER]
    effective[OWNER] = files[profile.OWNER]
    return effective


def stage_inputs(receipt, d, rev):
    # Keep historical implementation unchanged; pin the accepted source chain.
    names = (SELF,TEST,"scripts/m08_application_track_a_trace_off.py",
             "tests/test_m08_application_track_a_trace_off.py")
    for n in names:
        raw = checked_source(n,rev)
        if n not in (SELF,TEST) and raw != q.git_bytes(PROFILE_REV,n):
            raise ValueError("verified source profile drift "+n)
        q.write(receipt,"inputs/"+n,raw)
    if {n[7:] for n in d if n.startswith("inputs/")} != set(accepted.LINUX_INPUTS):
        raise ValueError("baseline source set")
    for n in accepted.LINUX_INPUTS:
        raw = checked_source(n,rev)
        if raw != d["inputs/"+n] or raw != q.git_bytes(accepted.OWNER,n):
            raise ValueError("accepted Linux source drift "+n)
        q.write(receipt,"inputs/"+n,raw)
    q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
    files, manifest = source_candidate(d)
    q.put_json(receipt,"source_manifest.json",manifest)
    for n,v in files.items():
        q.write(receipt,"candidate/"+n,v)
    return files


def do_route(out, receipt, d, files, rev):
    snap = out/"rtl_snapshot";snap.mkdir()
    for n in route.SOURCES+[route.SCRIPT]:
        raw = checked_source(n,rev)
        if raw != q.git_bytes(ROUTE_REV,n):
            raise ValueError("accepted route source drift "+n)
        q.write(receipt,"inputs/"+n,raw)
        if n in route.SOURCES:
            candidate = files[profile.TOP] if n == profile.TOP else raw
            q.write(receipt,"route_snapshot/"+Path(n).name,candidate)
            (snap/Path(n).name).write_bytes(candidate)
        else:
            tcl = route_tcl(raw)
            q.write(receipt,"route_snapshot/route.tcl",tcl)
    vivado = shutil.which("vivado")
    if not vivado:
        raise ValueError("source Vivado 2025.2 settings")
    linux.run([vivado,"-mode","batch","-source",receipt/"route_snapshot/route.tcl",
        "-log",out/"vivado.log","-journal",out/"vivado.jou","-tclargs",out,snap],
        out,receipt/"vivado_stdout.txt")
    return parse_route((out/"native_route_result.txt").read_bytes())


def route_evidence(out,receipt):
    for p in sorted(out.iterdir()):
        if p.is_file() and p.suffix in (".txt",".rpt",".log",".jou",".tcl",".v",".xdc"):
            q.write(receipt,p.name,p.read_bytes())
    collect(out,receipt,"project",lambda p:p.suffix in (".bd",".xci",".hwh",".rpt") or
            p.name in ("psu_init.c","psu_init.h","psu_init.tcl","runme.log"))
    checkpoints = [{"path":p.relative_to(out).as_posix(),"bytes":p.stat().st_size,
                    "sha256":q.sha(p.read_bytes())}
                   for p in sorted((out/"project").rglob("*_routed.dcp")) if p.is_file()]
    q.put_json(receipt,"routed_checkpoints.json",checkpoints)
    forbidden = [p for p in out.rglob("*") if p.is_file() and p.suffix.lower() in (".bit",".pdi",".xsa")]
    if forbidden:
        raise ValueError("unexpected programming/platform artifact")
    return checkpoints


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
    replay=out/"replayed_Image"
    run([cross+"objcopy",*recovery.replay_args((receipt/"Image.cmd").read_text(),cross),
         obj/"vmlinux",replay],"image_replay.txt")
    if replay.read_bytes()!=image or (obj/".config").read_bytes()!=cfg:
        raise ValueError("Image replay/config mismatch")
    q.write(receipt,"resolved.config",cfg)
    dt=d["application_disabled.dtb"];initrd=d["initramfs.cpio"]
    memory,reserved=recovery.validate_dt(dt)
    plan=layout(image,dt,initrd)
    prior=layout(d["Image"],dt,initrd)
    used={"kernel":(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
          "dt":plan["dt"],"initrd":plan["initrd"],"bl33":plan["bl33"]}
    validate_ranges(used,memory,reserved)
    if plan["kernel_entry"]!=0x02000000 or plan!=prior:
        raise ValueError("boot layout changed; retain build, review new layout before reuse")
    q.write(receipt,"linux_Image_padded.bin",image+bytes(plan["image_size"]-len(image)))
    for name in ("application_disabled.dtb","initramfs.cpio","init.elf","bl33.bin","bl33.elf"):
        q.write(receipt,"retained/"+name,d[name])
    return {"boot_spans":used,"retained_layout":True,"capture_bytes":86016,
            "owner_enabled":False,"dt_enabled":False,"bl31_built":False}


def build(mode,out,base,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_authorized":False,"board_access":False,
            "bitstream_created":False,"firmware_binding":False,"mode":mode}
    try:
        p=find_archive(base,recovery.ARCHIVE,accepted.LINUX_SHA)
        d=baseline(p.read_bytes())
        q.write(receipt,"baseline_linux_sha256.txt",(accepted.LINUX_SHA+"\n").encode())
        rev=q.current_revision()
        files=stage_inputs(receipt,d,rev)
        if mode=="route":
            result["native"]=do_route(out,receipt,d,files,rev)
            result["status"]=ROUTE_PASS
        else:
            result.update(do_linux(out,receipt,d,files,base,cross))
            result["status"]=LINUX_PASS
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        if mode=="route":
            try:
                checkpoints=route_evidence(out,receipt)
                if result["status"]==ROUTE_PASS and len(checkpoints)!=1:
                    raise ValueError("unique routed checkpoint absent")
            except Exception as exc:
                result.update(status="INCOMPLETE",evidence_error=str(exc))
        q.put_json(receipt,"result.json",result)
        q.seal(out,"original_track_a_trace_off_"+mode+".tar.gz")
    print(json.dumps(result,indent=2))
    return 0 if result["status"] in (ROUTE_PASS,LINUX_PASS) else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("route","linux"))
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--cross",default="aarch64-linux-gnu-")
    a=parser.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_trace_off_"+a.mode+"_") or not out.is_dir() or any(out.iterdir()):
        parser.error("fresh mode-specific evidence directory required")
    return build(a.mode,out,base,a.cross)


if __name__=="__main__":
    raise SystemExit(main())
