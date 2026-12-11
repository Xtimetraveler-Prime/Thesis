#!/usr/bin/env python3
"""Offline full1024 scheduling correction after the exact consumed UART timeout.
No physical authority. Preserve the accepted input, prior build and all guards.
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

import m08_application_stage_native as stage
import m08_application_track_a_population as population
import m08_application_track_a_population_physical as prior
import m08_application_track_a_population_native as prior_native
import m08_m085_static_linux_review as linux
import m08_m085_console_review as console
import m08_m085_test4_full_native_pack as old
import m08_m085_qualified_physical_session as q
from m08_m085_boot_integration_review import find_archive,layout,validate_ranges
from m08_m085_protected_dtb_review import parse,regs

POOL="/reserved-memory/nps1-ddr@7fe00000"
BL31="/reserved-memory/nps1-bl31@0"
OWNER="/axi/npc1@a4000000"
WINDOW=(0x7fe00000,0x7ff00000)
DENY=("/cpus/cpu@1","/cpus/cpu@2","/cpus/cpu@3","/firmware/zynqmp-firmware")
SELF="scripts/m08_application_track_a_population_recovery_linux.py"
TEST="tests/test_m08_application_track_a_population_recovery_linux.py"
FAILURE_SHA="44f6ee40d929477fa5cea187c2918f3172f3977e0717ec45b6aaa02a59fae187"
FAILURE_BYTES=43546004
FAILURE_REV="fcc37661c9372c97a227495e78676dced28a8f40"
FAILURE_GUARD_SHA="15520d40f0c5ba25a721894207e0cbee5c260f5868a5dc422f630fa0266c9bd1"
UART_SHA="3ba1b2d325b8a14482b553cf04e79fd971c02c051ef3c8bf01540c769a34ca0c"
PREFIX_SHA="0ae50d3b74c95faa4096d015ba5d4d2a9507f3d69835637f5c70582c96f12b37"
OLD_OWNER_SHA="5ffc372e735479ce56f81bce2632199c9b90c7f7df1e6bd2af566010bd5d0067"
NEW_OWNER_SHA="7a625348501f93c53d22a647d049b70a59968349e42515ae4e4185a9ac32df9f"
OWNER_PATH="drivers/misc/nps1_application/m08_application_static_owner.c"
OBSERVATION_MS=480000
HOST_BACKSTOP_SECONDS=840
PASS="M08_APPLICATION_POPULATION_RECOVERY_LINUX_BUILD_ONLY_PASS"
ARCHIVE="original_application_track_a_population_recovery_linux.tar.gz"


def failure_prefix(raw):
    q.exact(raw,UART_SHA,"original partial UART")
    text=raw.decode("ascii").replace("\r","")
    clock=prior.clock_evidence(raw)
    marker="M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1"
    if (text.count(marker)!=1 or text.count("M08_APPLICATION_CAPTURE_BEGIN")!=1 or
        "M08_APPLICATION_CAPTURE_END" in text or "M08_APPLICATION_IDLE_NO_COMMANDS" in text or
        text.count("rcu: INFO: rcu_sched detected stalls")!=5):
        raise ValueError("original incomplete capture markers")
    body=text.split("M08_APPLICATION_CAPTURE_BEGIN\n",1)[1].splitlines()
    if len(body)!=658 or any(len(x)!=128 for x in body[:-1]) or len(body[-1])!=110 or any(not re.fullmatch("[0-9a-f]+",x) for x in body):
        raise ValueError("original partial hex shape")
    decoded=bytes.fromhex("".join(body))
    if len(decoded)!=42103:raise ValueError("original partial capture extent")
    q.exact(decoded[:501*84],PREFIX_SHA,"independently reviewed 501-frame prefix",42084)
    return {"owner_reported_frames":1024,"complete_records":501,"partial_tail_bytes":19,
            "raw_prefix_sha256":PREFIX_SHA,"clock":clock,"rcu_stalls":5,
            "physical_acceptance":False}


def failure_evidence(base,rev):
    path=find_archive(base,prior.ARCHIVE,FAILURE_SHA)
    raw=q.exact(path.read_bytes(),FAILURE_SHA,"original full1024 timeout",FAILURE_BYTES)
    d=q.records(raw)
    if len(d)!=123 or d["owner_revision.txt"].decode().strip()!=FAILURE_REV:
        raise ValueError("timeout original receipt")
    names=set((*prior_native.INPUTS,prior.SELF,prior.TEST))
    if {n[7:] for n in d if n.startswith("inputs/")}!=names:raise ValueError("timeout source set")
    for n in names:
        v=d["inputs/"+n]
        if v!=q.git_bytes(FAILURE_REV,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("timeout source drift "+n)
    guard=q.exact(d["attempt.json"],FAILURE_GUARD_SHA,"consumed original guard")
    if guard!=(base/prior.ATTEMPT).read_bytes() or json.loads(guard)["session"]!=str(path.parent):
        raise ValueError("preserve exact consumed guard")
    pkg,m,values,_=prior.validate(d["accepted_original_application_track_a_population_native.tar.gz"],rev)
    for n in ("manifest.json","binding/binding.json","bound_linux.dtb",q.RUNNER):
        if d[n]!=pkg[n]:raise ValueError("timeout staged input "+n)
    if d["verified_bundle/"+q.BIT]!=pkg[q.BIT]:raise ValueError("timeout bit identity")
    for row in m["payloads"]:
        n=row["name"]
        if d["verified_bundle/payloads/"+n]!=values[n] or ("address" in row and d["ddr_readbacks/"+n]!=values[n]):
            raise ValueError("timeout readbacks "+n)
    if any(d["stage_"+n+".bin"]!=prior.physical.STAGE for n in ("before","observed","after")):
        raise ValueError("timeout stage snapshots")
    h=json.loads(d["host_session_result.json"]);r=json.loads(d["application_session_result.json"])
    if (h["status"]!="INCOMPLETE_OR_FAILED" or h["xsdb_started"] is not True or h["xsdb_exit_code"]!=1 or
        h["exclusive_uart"] is not True or h["prelaunch_quiet_pass"] is not True or d["prelaunch_uart.bin"] or
        h["uart_bytes"]!=len(d["uart.log"]) or d["xsdb_exit_code.txt"]!=b"1\n" or
        r["status"]!="INCOMPLETE_OR_FAILED" or r["arm_observed"] is not True or r["attempt_reserved"] is not True or
        r["physical_acceptance"] is not False or r["allocation_release_authorized"] is not False or
        "inference_capture.bin" in d or b"FAILED: NPS1 UART timeout; power off" not in d["xsdb.log"]):
        raise ValueError("not exact failed physical outcome")
    evidence=failure_prefix(d["uart.log"])
    evidence.update(original_sha256=FAILURE_SHA,guard_sha256=FAILURE_GUARD_SHA,
                    prior_native_sha256=prior.PACK_SHA,classification="OWNER_COMPLETED_PARTIAL_UART_TIMEOUT")
    return pkg,evidence


def scheduled_owner(raw):
    q.exact(raw,OLD_OWNER_SHA,"original timed owner")
    s=raw.decode("ascii")
    s=population.batch.replace_once(s,"#include <linux/timekeeping.h>",
                                      "#include <linux/timekeeping.h>\n#include <linux/sched.h>")
    anchor="        na_put(timing+8,(u32)end_ns);na_put(timing+12,(u32)(end_ns>>32));\n    }"
    s=population.batch.replace_once(s,anchor,anchor[:-5]+
        "        /* Yield only between completed frames, outside service timing. */\n        cond_resched();\n    }")
    return q.exact(s.encode("ascii"),NEW_OWNER_SHA,"scheduled timed owner")


def recovery_gate():
    # Future distinct native package only; not a runnable loader.
    return population.batch.replace_once(prior_native.gate(),"+300000","+%d"%OBSERVATION_MS)


def scheduled_overlay(workload,upstream):
    files,meta=population.population_overlay(workload,upstream)
    files[OWNER_PATH]=scheduled_owner(files[OWNER_PATH])
    return files,dict(meta,inter_frame_cond_resched=True,
                      uart_observation_ms=OBSERVATION_MS,host_backstop_seconds=HOST_BACKSTOP_SECONDS)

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
    if regs(o)!=[(0xa4000000,0xa4001000)] or o.get("compatible")!=b"thesis,m08-npc1-static-owner\0" or any(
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
    if any(n.startswith("/axi/m085@") or n.startswith("/reserved-memory/m085-") for n in nodes):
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

def build(out,base,cross):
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
        for name in (SELF,TEST,prior.SELF,prior.TEST,prior_native.SELF,prior_native.TEST,population.SELF,population.TEST,population.BUILD,"scripts/m08_application_build_linux.py","scripts/m08_application_stage_native.py",
                     "scripts/m08_application_prepare_inputs.py","kernel/m08_application_native.h",
                     "kernel/m08_application_static_owner.c","kernel/Kbuild.application",
                     "kernel/m08_application_console_init.c","kernel/m08_application_review.dtso",
                     "kernel/m085_static_review.config","kernel/m085_console_review.config",
                     "firmware/boot/m085_linux_entry.S","firmware/boot/m085_linux_entry.ld"):
            raw=(stage.ROOT/name).read_bytes()
            if raw!=q.git_bytes(rev,name):raise ValueError("uncommitted source "+name)
            save("inputs/"+name,raw)
        pkg,evidence=failure_evidence(base,rev)
        q.put_json(receipt,"failure_review.json",evidence)
        save("recovery_uart_gate.tcl",recovery_gate().encode("ascii"))
        workload=out/"workload";workload.mkdir()
        for name in ("m08_application_workload.h","workload.json"):
            q.write(workload,name,pkg[name])
        population.validated_workload(workload)
        cfg=accepted_config(base);save("accepted.config",cfg)
        original=find_archive(base,"original_static_linux_review.tar.gz",console.PRIOR).parent/"linux"
        run(["git","clone","--no-hardlinks","--no-checkout",original,src],"clone.txt")
        run(["git","checkout","--detach",linux.REV],"checkout.txt",src)
        upstream=stage.check_checkout(src,linux.REV,linux.PINS)
        for name,raw in upstream.items():save("upstream/"+name,raw)
        files,meta=scheduled_overlay(workload,upstream)
        save("workload.json",(workload/"workload.json").read_bytes())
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
        if (obj/".config").read_bytes()!=cfg:raise ValueError("resolved config drift")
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
        if not re.search(r"\bktime_get_raw(?:_ns)?\b",(receipt/"owner_disassembly.txt").read_text()):raise ValueError("raw timing calls not linked")
        if not re.search(r"\b_+cond_resched\b",(receipt/"owner_disassembly.txt").read_text()):raise ValueError("inter-frame scheduling call not linked")
        replay=out/"replayed_Image"
        run([cross+"objcopy",*replay_args((receipt/"Image.cmd").read_text(),cross),obj/"vmlinux",replay],"image_replay.txt")
        if replay.read_bytes()!=image or (obj/".config").read_bytes()!=cfg:
            raise ValueError("Image replay/config mismatch")
        result["linux_built"]=True
        run(cmd+[linux.BASE_DTB],"base_dtb_build.txt",src,env)
        vendor=obj/"arch/arm64/boot/dts"/linux.BASE_DTB
        save("vendor_kv260.dtb",vendor.read_bytes())
        overlay=receipt/"review.dtbo";dt=receipt/"application_disabled.dtb"
        run(["dtc","-@","-I","dts","-O","dtb","-o",overlay,receipt/"effective/review/m08_application_review.dtso"],"dtc.txt")
        run(["fdtoverlay","-i",vendor,"-o",dt,overlay],"dt_merge.txt")
        memory,reserved=validate_dt(dt.read_bytes())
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
        if plan["kernel_entry"]!=0x02000000:raise ValueError("fixed entry")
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
        result.update(status=PASS,layout=meta,boot_spans=used,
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
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args();out=a.out.resolve(strict=True);base=(Path.home()/"Thesis_Evidence/M08").resolve()
    if out.parent!=base or not out.name.startswith("m08_application_track_a_population_recovery_linux_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh mktemp evidence directory required")
    return build(out,base,a.cross)
if __name__=="__main__":raise SystemExit(main())
