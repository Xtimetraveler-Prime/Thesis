#!/usr/bin/env python3
"""Offline Test4 native Linux/PID1 build and exact package preflight.

Reuse accepted Test3 bit, FSBL, PMU, BL31 and BL33. No physical launch.
"""
import argparse
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess

import m08_m085_test3_xmpu_corrected_physical as prior
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
import m08_m085_static_linux_review as linux
import m08_m085_console_review as console
import m08_m085_full_capture as capture
import m08_m085_test4_uart_review as review
from m08_m085_protected_dtb_review import parse,regs
from m08_m085_boot_integration_review import find_archive,layout,validate_ranges

ROOT=q.ROOT
TEST3_SHA="79e27f76e03f71098d98861047694bef6ce41016fa820239434c7a6f3b2d560a"
TEST3_BYTES=46405658
TEST3_REV="097b159f8f169ff5f240666bce96720a7f7cbcaf"
CAPTURE_SHA="65781c15a6f2e59f31d7580af71f4969b95af22c539b47d52b383a033002d05f"
CONSOLE_SHA="ecef99843a52a5fd820177f8b20b603fa3c987d73440676784d63195c151cac8"
CONSOLE_BYTES=7391663
CONSOLE_REV="678c972badac01b5a7594089406aa473e64627be"
CONFIG_SHA="723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595"
IMAGE_SHA="7f2fd022e7f0df4132f40cabfb1ae9041ff4b59d512d40f42a41ae1a06bb78a4"
PROFILE=review.PROFILE
PASS="OFFLINE_TEST4_FULL_NATIVE_PACK_PASS"
ARCHIVE="original_test4_full_native_pack.tar.gz"
DIR_PREFIX="m08_m085_test4_full_native_pack_"
SELF="scripts/m08_m085_test4_full_native_pack.py"
REVIEW="scripts/m08_m085_test4_uart_review.py"
TEST="tests/test_m08_m085_test4_full_native_pack.py"
KERNEL_FILES=("m08_m085_full_adapter.h","m08_m085_powered_full.h",
              "m08_m085_full_linux_backend.h","m08_m085_full_static_capture.h",
              "m08_m085_full_static_owner.c","m08_m085_static_smc.h",
              "m08_m085_reserved_pool_contract.h","m08_m085_dma_contract.h",
              "m08_m085_inference_session.h","m08_m085_powered_owner.h")
INPUTS=tuple(dict.fromkeys((*prior.INPUTS,SELF,REVIEW,TEST,
    *("kernel/"+n for n in KERNEL_FILES),"kernel/m085_full_console_init.c",
    "scripts/m08_m085_full_capture.py","scripts/m08_m085_console_review.py",
    "scripts/m08_m085_static_linux_review.py","scripts/m08_m085_inference_capture.py",
    "tests/test_m08_m085_full_profile.py","tests/m08_m085_full_adapter_test.c",
    "tests/test_m08_m085_inference_session.py")))

def inputs():
    # Preserve the actual transitive oracle modules, as in the accepted
    # static Linux builder. No oracle output is embedded in the kernel.
    tracked=subprocess.check_output(["git","ls-files","src"],cwd=ROOT,text=True).splitlines()
    return tuple(sorted(set(INPUTS)|{p for p in tracked if p.endswith(".py")}))

def original_records(raw,rev):
    d=q.records(q.exact(raw,TEST3_SHA,"accepted physical Test3",TEST3_BYTES))
    if len(d)!=113 or d["owner_revision.txt"].decode().strip()!=TEST3_REV:
        raise ValueError("physical Test3 revision/ledger")
    names={k.removeprefix("inputs/") for k in d if k.startswith("inputs/")}
    if names!=set(prior.INPUTS) or len(names)!=79:raise ValueError("physical Test3 input set")
    for n in names:
        v=d["inputs/"+n]
        if v!=q.git_bytes(TEST3_REV,n) or v!=q.git_bytes(rev,n) or v!=(ROOT/n).read_bytes():
            raise ValueError("physical Test3 source drift: "+n)
    r=json.loads(d["test3_session_result.json"])
    h=json.loads(d["host_session_result.json"])
    if (r.get("status")!=prior.SUCCESS or r.get("host_complete") is not True or
        r.get("arm_observed") is not True or r.get("capture_bytes")!=66048 or
        h.get("xsdb_exit_code")!=0 or h.get("exclusive_uart") is not True or
        h.get("pack_sha256")!=prior.PACK_SHA or h.get("runner_sha256")!=prior.RUNNER_SHA):
        raise ValueError("not accepted completed Test3")
    result,actual=prior.review.review_success(d["uart.log"])
    if result!=json.loads(d["uart_numeric_review.json"]) or \
       actual!=q.exact(d["commission_capture.bin"],CAPTURE_SHA,"accepted Test3 capture",66048):
        raise ValueError("Test3 independent numeric evidence")
    pack=prior.validate(d["accepted_original_xmpu_corrected_native_pack.tar.gz"],rev)
    for name in ("manifest.json",q.RUNNER,"original_"+q.RUNNER):
        if d[name]!=pack[name]:raise ValueError("physical Test3 package mismatch: "+name)
    if d["verified_bundle/"+q.BIT]!=pack[q.BIT]:raise ValueError("physical bit mismatch")
    for row in json.loads(pack["manifest.json"])["payloads"]:
        n=row["name"];v=pack["payloads/"+n]
        if d["verified_bundle/payloads/"+n]!=v or \
           ("address" in row and d["ddr_readbacks/"+n]!=v):
            raise ValueError("physical Test3 payload/readback mismatch: "+n)
    stages=[d["stage_"+n+".bin"] for n in ("before","observed","after")]
    if len(stages[0])!=136 or len(set(stages))!=1:raise ValueError("stage snapshots")
    return pack

def accepted_console(base,pack,receipt):
    raw=find_archive(base,"original_console_review.tar.gz",CONSOLE_SHA).read_bytes()
    d=q.records(q.exact(raw,CONSOLE_SHA,"accepted original console build",CONSOLE_BYTES))
    if len(d)!=130 or d["owner_revision.txt"].decode().strip()!=CONSOLE_REV:
        raise ValueError("console original identity")
    cfg=q.exact(d["resolved.config"],CONFIG_SHA,"accepted closed Linux config",41031)
    image=q.exact(d["Image"],IMAGE_SHA,"accepted console Image",4648968)
    old=pack["payloads/linux_Image.bin"]
    if len(old)!=5242880 or old!=image+bytes(len(old)-len(image)) or \
       d["initramfs.cpio"]!=pack["payloads/initramfs.cpio"]:
        raise ValueError("console original does not match Test3")
    linux.verify_config(cfg.decode())
    if any("CONFIG_"+n+"=y" not in cfg.decode().splitlines() for n in console.CONSOLE_REQUIRED):
        raise ValueError("console requirements")
    q.write(receipt,"accepted_original_console_review.tar.gz",raw)
    return cfg

def native_build(base,out,receipt,pack,cross,result):
    cfg=accepted_console(base,pack,receipt)
    source=find_archive(base,"original_static_linux_review.tar.gz",console.PRIOR).parent/"linux"
    if subprocess.check_output(["git","rev-parse","HEAD"],cwd=source,text=True).strip()!=linux.REV:
        raise ValueError("accepted local Linux vendor revision")
    for n in ("git","make","gcc","flex","bison","bc",cross+"gcc",cross+"readelf",cross+"objdump",cross+"objcopy"):
        if not shutil.which(n):raise ValueError("missing native tool: "+n)
    src=out/"linux";obj=out/"build";obj.mkdir()
    linux.run(["git","clone","--no-hardlinks","--no-checkout",source,src],out,receipt/"clone.txt")
    linux.run(["git","checkout","--detach",linux.REV],src,receipt/"checkout.txt")
    if subprocess.check_output(["git","rev-parse","HEAD"],cwd=src,text=True).strip()!=linux.REV:
        raise ValueError("new Linux source revision")
    for name,pin in linux.PINS.items():
        b=(src/name).read_bytes()
        if linux.blob(b)!=pin:raise ValueError("pinned vendor source: "+name)
        q.write(receipt,"upstream/"+name,b)
    dest=src/"drivers/misc/m085_review";dest.mkdir()
    for n in KERNEL_FILES:
        b=(receipt/"inputs/kernel"/n).read_bytes()
        (dest/n).write_bytes(b);q.write(receipt,"effective_kernel/"+n,b)
    image=capture.input_image()
    if len(image)!=65536:raise ValueError("full input length")
    q.write(receipt,"workload/input_pool.bin",image)
    header="static const unsigned char m085_review_input[65536] = {\n"
    header+="\n".join(",".join("0x%02x"%v for v in image[i:i+16])+"," for i in range(0,len(image),16))
    header+="\n};\n"
    (dest/"m085_review_input.h").write_text(header)
    q.write(receipt,"effective_kernel/m085_review_input.h",header.encode())
    (dest/"Makefile").write_text("obj-y += m08_m085_full_static_owner.o\n")
    q.write(receipt,"effective_kernel/Makefile",(dest/"Makefile").read_bytes())
    misc=src/"drivers/misc/Makefile"
    misc.write_bytes(misc.read_bytes()+b"\nobj-y += m085_review/\n")
    q.write(receipt,"patched_misc_Makefile",misc.read_bytes())
    (obj/".config").write_bytes(cfg)
    env=dict(os.environ)
    for k in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES","KCONFIG_CONFIG","KCONFIG_ALLCONFIG"):
        env.pop(k,None)
    cmd=["make","-j2","ARCH=arm64","CROSS_COMPILE="+cross,"O="+str(obj)]
    linux.run([cross+"gcc","--version"],out,receipt/"compiler.txt")
    linux.run(cmd+["olddefconfig"],src,receipt/"config.txt",env)
    resolved=(obj/".config").read_bytes()
    q.write(receipt,"resolved.config",resolved)
    # No configuration drift, including closed mutation interfaces.
    if resolved!=cfg:raise ValueError("resolved Linux config differs from accepted console config")
    linux.run(cmd+["Image"],src,receipt/"kernel_build.txt",env)
    result["linux_built"]=True
    log=(receipt/"kernel_build.txt").read_text()
    if not re.search(r"\bCC\s+drivers/misc/m085_review/m08_m085_full_static_owner\.o\b",log) or \
       not re.search(r"\bLD\s+vmlinux\b",log) or not log.endswith("exit=0\n"):
        raise ValueError("actual full owner compile/link missing")
    owner=obj/"drivers/misc/m085_review/m08_m085_full_static_owner.o"
    for path,name in ((owner,"full_static_owner.o"),(obj/"vmlinux","vmlinux"),
                      (obj/"arch/arm64/boot/Image","Image"),
                      (obj/"arch/arm64/boot/.Image.cmd","Image.cmd")):
        q.write(receipt,name,path.read_bytes())
    linux.run([cross+"readelf","-h","-sW",owner],out,receipt/"owner_readelf.txt")
    linux.run([cross+"objdump","-dr",owner],out,receipt/"owner_disassembly.txt")
    linux.run([cross+"readelf","-h","-lW","-sW",obj/"vmlinux"],out,receipt/"vmlinux_readelf.txt")
    for name in ("owner_readelf.txt","vmlinux_readelf.txt"):
        log=(receipt/name).read_text()
        if not all(x in log for x in ("AArch64","m085_static_probe","m085_capture_read","sysfs_create_bin_file")):
            raise ValueError("full owner symbols missing: "+name)
    if "cdns_uart_probe" not in (receipt/"vmlinux_readelf.txt").read_text():
        raise ValueError("linked UART driver absent")
    if (obj/".config").read_bytes()!=cfg:raise ValueError("post-build config drift")
    vmlinux=(receipt/"vmlinux").read_bytes()
    # Reproduce the ARM64 kernel's actual Image objcopy operation, not a
    # hash comparison of an unrelated ELF. The logged .Image.cmd is kept.
    image_cmd=(receipt/"Image.cmd").read_text()
    if "-O binary" not in image_cmd:raise ValueError("actual Image objcopy command absent")
    # ARM64 boot/Makefile uses these exact removal flags (check actual cmd).
    # Independently execute the generated command only after parsing the
    # fixed executable/options/input/output, never invoke a shell string.
    import shlex
    line=next((l for l in image_cmd.splitlines() if " -O binary " in l and ":=" in l),None)
    if line is None:raise ValueError("Image objcopy command line")
    args=shlex.split(line.split(":=",1)[1].strip())
    if (len(args)<5 or Path(args[0]).name!=Path(cross+"objcopy").name or
        args[-2]!="vmlinux" or args[-1]!="arch/arm64/boot/Image" or
        any(x not in ("-O","binary","-R",".note",".note.gnu.build-id",".comment","-S","--strip-all")
            for x in args[1:-2])):
        raise ValueError("unexpected Image objcopy flags/paths: "+repr(args))
    replay=out/"replayed_Image"
    linux.run([cross+"objcopy",*args[1:-2],obj/"vmlinux",replay],out,receipt/"image_replay.txt")
    native=(receipt/"Image").read_bytes()
    if replay.read_bytes()!=native:raise ValueError("Image/vmlinux byte mismatch")
    if q.sha(native)==IMAGE_SHA:raise ValueError("unchanged commissioning kernel")
    result.update(image_sha256=q.sha(native),image_bytes=len(native),vmlinux_sha256=q.sha(vmlinux),
                  workload_sha256=q.sha(image))
    linux.run([cross+"gcc","-Os","-nostdlib","-static","-ffreestanding","-fno-stack-protector",
        "-fno-pie","-no-pie","-Wl,-e,_start","-Wall","-Wextra","-Werror",
        receipt/"inputs/kernel/m085_full_console_init.c","-o",receipt/"init.elf"],out,receipt/"init_compile.txt")
    linux.run([cross+"readelf","-h","-lW",receipt/"init.elf"],out,receipt/"init_readelf.txt")
    linux.run([cross+"objdump","-d",receipt/"init.elf"],out,receipt/"init_disassembly.txt")
    log=(receipt/"init_readelf.txt").read_text()
    init=(receipt/"init.elf").read_bytes()
    if "AArch64" not in log or "INTERP" in log or b"/inference_capture\0" not in init or \
       b"M085_CAPTURE_BEGIN bytes=71936\n" not in init:
        raise ValueError("native full PID1 capture profile")
    initrd=console.cpio(init)
    q.write(receipt,"initramfs.cpio",initrd)
    result.update(init_built=True,init_sha256=q.sha(init),initrd_sha256=q.sha(initrd))
    return native,initrd

def edit_dt(original,old_initrd,new_initrd):
    nodes,res,cpu=parse(original)
    start=0x06200000
    before=struct.pack(">Q",start+len(old_initrd))
    after=struct.pack(">Q",start+len(new_initrd))
    chosen=nodes["/chosen"]
    if chosen.get("linux,initrd-start")!=struct.pack(">Q",start) or \
       chosen.get("linux,initrd-end")!=before or original.count(before)!=1:
        raise ValueError("accepted DT initrd extent anchor")
    changed=original.replace(before,after,1)
    chosen["linux,initrd-end"]=after
    if parse(changed)!=(nodes,res,cpu):raise ValueError("DT change beyond initrd-end")
    return changed

def payloads(pack,image,initrd):
    rows={r["name"]:dict(r) for r in json.loads(pack["manifest.json"])["payloads"]}
    if len(rows)!=8 or set(rows)!=set(q.PAYLOAD_ADDRESSES):raise ValueError("payload set")
    values={n:q.exact(pack["payloads/"+n],r["sha256"],n,r["bytes"]) for n,r in rows.items()}
    dt=edit_dt(values["linux.dtb"],values["initramfs.cpio"],initrd)
    plan=layout(image,dt,initrd)
    if plan["kernel_entry"]!=0x02000000:raise ValueError("fixed BL33 entry mismatch")
    nodes,res,cpu=parse(dt)
    memory=[r for k,v in nodes.items() if k.startswith("/memory@") for r in regs(v)]
    reserved=[r for k,v in nodes.items() if k.startswith("/reserved-memory/") for r in regs(v)]
    reserved.extend((a,a+n) for a,n in res)
    used={"kernel":(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
          "dt":plan["dt"],"initrd":plan["initrd"],"bl33":plan["bl33"]}
    validate_ranges(used,memory,reserved)
    values.update({"linux_Image.bin":image+bytes(plan["image_size"]-len(image)),
                   "linux.dtb":dt,"initramfs.cpio":initrd})
    updated={n:dict(row) for n,row in rows.items()}
    for n in ("linux_Image.bin","linux.dtb","initramfs.cpio"):
        updated[n].update(bytes=len(values[n]),sha256=q.sha(values[n]))
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in updated.values() if "address" in r)
    if len(spans)!=6 or any(e>s for (_,e),(s,_) in zip(spans,spans[1:])):
        raise ValueError("staged range overlap")
    return rows,updated,values,sum(e-s for s,e in spans),plan

def once(s,a,b):
    if s.count(a)!=1:raise ValueError("runner anchor: "+a)
    return s.replace(a,b,1)

def derive_runner(raw,before,after):
    s=raw.decode("ascii")
    s=once(s,"# M08.5 distinct Test3 XMPU address correction candidate, XSDB 2025.2.",
              "# M08.5 distinct Test4 full inference candidate, XSDB 2025.2.")
    for n in ("linux_Image.bin","linux.dtb","initramfs.cpio"):
        a,z=before[n],after[n]
        s=once(s,"%s %d %s"%(n,a["bytes"],a["sha256"]),"%s %d %s"%(n,z["bytes"],z["sha256"]))
    if s.count("M085_CAPTURE_BEGIN bytes=66048")!=2:raise ValueError("old capture frame anchors")
    s=s.replace("M085_CAPTURE_BEGIN bytes=66048","M085_CAPTURE_BEGIN bytes=71936")
    s=once(s,"!= 1033","!= 1125")
    s=once(s,'    set owner {M085 owner terminal rc=0 state=5 capture_valid=1}',
        '    set counters {M085_FULL owner counters commands=75 captures=25}\n'
        '    if {[regexp -all {M085_FULL owner counters} $text]!=1 || [string first $counters $text]<0} {error "Test4 owner counters absent"}\n'
        '    set owner {M085 owner terminal rc=0 state=5 capture_valid=1}')
    s=once(s,'{*}[lrange $events 1 end] $owner M085_RESEARCH_INIT',
              '{*}[lrange $events 1 end] $counters $owner M085_RESEARCH_INIT')
    # Preserve terminal first-fault parsing and drain unchanged, but
    # require full-profile counters before the retained terminal record.
    s=once(s,'    if {[regexp {M085_CAPTURE_(BEGIN|END)} $text]} {error "capture on fault path"}',
        '    if {[regexp {M085_CAPTURE_(BEGIN|END)} $text]} {error "capture on fault path"}\n'
        '    if {[regexp -all {M085_FULL owner counters} $text]!=1 ||\n'
        '        ![regexp {M085_FULL owner counters commands=([0-9]+) captures=([0-9]+)\\r?\\n} $text -> commands captures] ||\n'
        '        $commands>75 || $captures>25 || $captures>$commands/3} {error "Test4 fault counters"}\n'
        '    set counters "M085_FULL owner counters commands=$commands captures=$captures"')
    s=once(s,'{*}$prefix [lindex $entries $index] $diag $live',
              '{*}$prefix [lindex $entries $index] $diag $live $counters')
    if s.count("mwr -bypass-cache-sync 0xfffe9e80 0x4d303835")!=1 or \
       s.count("    m085_diag_wait $uart\n    return\n")!=1:
        raise ValueError("single release boundary drift")
    return s.encode("ascii")

def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":PROFILE,"stage":"VERIFY_SOURCES",
            "linux_built":False,"init_built":False,"xsdb_smoke_pass":False,
            "board_access":False,"bitstream_created":False,"bl31_built":False,"pmu_rebuilt":False,
            "physical_release":False,"arm_enabled":False,"boot_authorized":False}
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for n in inputs():
            v=(ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n):raise ValueError("uncommitted source: "+n)
            q.write(receipt,"inputs/"+n,v)
        result["stage"]="VERIFY_TEST3"
        raw=find_archive(base,prior.ARCHIVE,TEST3_SHA).read_bytes()
        pack=original_records(raw,rev)
        q.write(receipt,"accepted_original_test3_physical.tar.gz",raw)
        result["stage"]="BUILD_LINUX_AND_PID1"
        image,initrd=native_build(base,out,receipt,pack,cross,result)
        result["stage"]="DERIVE_PACK"
        a,z,values,total,plan=payloads(pack,image,initrd)
        runner=derive_runner(pack[q.RUNNER],a,z)
        q.write(receipt,"original_"+q.RUNNER,pack[q.RUNNER])
        q.write(receipt,q.RUNNER,runner)
        q.syntax_check(runner,receipt)
        q.write(receipt,q.BIT,q.exact(pack[q.BIT],q.BIT_SHA,"unchanged bit",7797837))
        for n,v in values.items():q.write(receipt,"payloads/"+n,v)
        manifest={"profile":PROFILE,"owner_revision":rev,"accepted_test3_sha256":TEST3_SHA,
            "accepted_test3_pack_sha256":prior.PACK_SHA,"bitstream_sha256":q.BIT_SHA,
            "pmu_sha256":prior.PMU_SHA,"bl31_sha256":prior.ELF_SHA,
            "original_runner_sha256":prior.RUNNER_SHA,"runner_sha256":q.sha(runner),
            "payloads":list(z.values()),"debugger_staging_bytes":total,"layout":plan,
            "xmpu_region_words":[0x7fe00,0x7fe00],"contains_conditional_arm":True,
            "physical_release":False,"arm_enabled":False,"boot_authorized":False,
            "commands_expected":75,"captures_expected":25,"comparisons_expected":512,
            "expected_axi_read_bytes":12800,"expected_axi_write_bytes":6400,"expected_capture_bytes":71936}
        q.put_json(receipt,"manifest.json",manifest)
        result["stage"]="OFFLINE_XSDB_SMOKE"
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=prior.pack.previous.XSDB_PATH:
            raise ValueError("accepted XSDB environment required")
        result["xsdb_path"]=str(Path(xsdb).resolve())
        with (receipt/"xsdb_smoke.log").open("x") as log,contextlib.redirect_stdout(log):
            if host.check_xsdb()!=0:raise ValueError("offline XSDB smoke failed")
        result.update(status=PASS,stage="COMPLETE",xsdb_smoke_pass=True,payloads=8,
                      debugger_staging_bytes=total,runner_sha256=q.sha(runner),
                      manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()),
                      bitstream_sha256=q.BIT_SHA,pmu_sha256=prior.PMU_SHA,bl31_sha256=prior.ELF_SHA)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(receipt,"result.json",result)
        q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2));print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    a=ap.parse_args();base=a.evidence_root.resolve(strict=True);out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith(DIR_PREFIX) or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh empty Test4 offline evidence directory required")
    return build(base,out,a.cross)

if __name__=="__main__":raise SystemExit(main())
