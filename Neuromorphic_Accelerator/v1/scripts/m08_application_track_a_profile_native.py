#!/usr/bin/env python3
"""Offline native Linux/PID1 and binding-input candidate for trace-off profiling.
No Vivado, TF-A build, board access, launch or guard consumption.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import re
import shutil
import struct
import tempfile

import m08_application_track_a_profile as profile
import m08_application_track_a_packed_live_native as control
import m08_application_track_a_packed_live_physical as packed
import m08_application_track_a_trace_off_physical as live
import m08_application_track_a_trace_off_export as ex
from m08_m085_boot_integration_review import find_archive, layout, validate_ranges
from m08_m085_protected_dtb_review import parse

old=ex.n
q=old.q
ROOT=q.ROOT
linux=old.linux
recovery=old.recovery
stage=old.stage
OWNER=old.OWNER
RUNTIME_PATH=control.RUNTIME_PATH
ACCOUNT_PATH=str(Path(OWNER).with_name("m08_application_profile.h"))
HEADER_PATH=old.HEADER_PATH
SELF="scripts/m08_application_track_a_profile_native.py"
TEST="tests/test_m08_application_track_a_profile_native.py"
SOURCE_REV="780b8bf701ecf23e018ad781e6484d62ba2db8ec"
ARCHIVE="original_track_a_profile_native.tar.gz"
PASS="M08_TRACK_A_PROFILE_NATIVE_BINDING_INPUTS_REVIEW_ONLY"
CAPTURE_BYTES=1024*profile.FRAME_BYTES
HEX_LINES=(CAPTURE_BYTES+63)//64
HEX_DIGITS=2*CAPTURE_BYTES
UART_LIMIT=524288
OBSERVATION_MS=600000
HOST_BACKSTOP_SECONDS=960
PACKED_GUARD_SHA="268d0741eac48f233a7b8d88c95a45e4ce16f0378c49f2b4f3cef923c61236dc"
CONSOLE="review/m08_application_console_init.c"
PROFILE_INPUTS=(profile.RUNTIME,profile.OWNER,profile.ACCOUNT,
    "scripts/m08_application_track_a_profile.py","tests/test_m08_application_track_a_profile.py",
    "tests/m08_application_profile_shim.c")


def envelope():
    # CRLF per line, 8N1 wire time only. Boot and service durations are not bounded by this estimate.
    body=HEX_DIGITS+2*HEX_LINES
    if body>=UART_LIMIT or HOST_BACKSTOP_SECONDS<=OBSERVATION_MS//1000:
        raise ValueError("UART envelope")
    return dict(capture_bytes=CAPTURE_BYTES,hex_lines=HEX_LINES,hex_digits=HEX_DIGITS,
        hex_body_crlf_bytes=body,uart_limit=UART_LIMIT,uart_other_bytes_budget=UART_LIMIT-body,
        baud=115200,wire_body_seconds=body*10/115200,
        observation_ms=OBSERVATION_MS,host_backstop_seconds=HOST_BACKSTOP_SECONDS,
        physical_authorized=False,actual_overhead_measured=False)


def uart_gate(raw):
    # Derive the future gate only, not a runnable loader. Original remains untouched.
    if raw!=recovery.recovery_gate():
        raise ValueError("original UART gate identity")
    return profile.edits(raw,(
        ("$end-$begin!=1345","$end-$begin!="+str(HEX_LINES+1)),
        ("172032-$count",str(HEX_DIGITS)+"-$count"),
        ("$count!=172032","$count!="+str(HEX_DIGITS)),
        (">262144",">"+str(UART_LIMIT)),
        ("+480000","+"+str(OBSERVATION_MS)),
    ))


def check_owner(listing,obj_symbols,linked_symbols):
    # Instrumentation changes raw-clock relocation count: the old exact three-call
    # check is inappropriate. Require actual timing and interframe yield relocations,
    # and immutable data/capture extents in both object and linked ELF.
    calls=re.findall(r"(?m)^\s*([0-9a-f]+): R_AARCH64_CALL26\s+(ktime_get_raw(?:_ns)?|__cond_resched)\s*$",listing)
    clock=[a for a,n in calls if n.startswith("ktime_get_raw")]
    yields=[a for a,n in calls if n=="__cond_resched"]
    if len(clock)<2 or len(yields)!=1:
        raise ValueError("profile raw clock/scheduling relocations")
    for text in (obj_symbols,linked_symbols):
        for name,size in (("capture",CAPTURE_BYTES),("app_pixels",802816),
                          ("app_input_weights",100352),("app_output_weights",1280),
                          ("app_records",1344)):
            check_symbol(text,name,size)


def check_symbol(text,name,size):
    # readelf may show optimized static symbol suffixes; reject ambiguity.
    rows=re.findall(r"(?m)^\s*\d+:\s+[0-9a-fA-F]+\s+(0x[0-9a-fA-F]+|\d+)\s+OBJECT\s+\S+\s+\S+\s+\d+\s+"+
                    re.escape(name)+r"(?:\.[A-Za-z0-9_]+)*\s*$",text)
    if [int(x,16) if x.startswith("0x") else int(x) for x in rows]!=[size]:
        raise ValueError("linked extent "+name)


def check_pid1(raw,listing):
    if "AArch64" not in listing or "INTERP" in listing or b"/application_capture\0" not in raw:
        raise ValueError("output-only PID1 identity")
    check_symbol(listing,"capture",CAPTURE_BYTES)


def linux_overlay(d,files):
    effective={n[10:]:v for n,v in d.items() if n.startswith("effective/")}
    if ACCOUNT_PATH in effective:
        raise ValueError("unexpected existing accountant")
    if effective[RUNTIME_PATH]!=(ROOT/profile.RUNTIME).read_bytes() or \
       effective[OWNER]!=profile.trace.live_owner((ROOT/profile.OWNER).read_bytes()):
        raise ValueError("accepted trace-off runtime/owner drift")
    q.exact(effective[HEADER_PATH],ex.HEADER_SHA,"retained workload")
    if files[old.HEADER]!=effective[HEADER_PATH] or files[profile.RUNTIME]!=profile.runtime(effective[RUNTIME_PATH]) or \
       files[profile.OWNER]!=profile.owner((ROOT/profile.OWNER).read_bytes()) or \
       files[profile.ACCOUNT]!=(ROOT/profile.ACCOUNT).read_bytes():
        raise ValueError("profile overlay delta")
    if effective[CONSOLE]!=(ROOT/"kernel/m08_application_console_init.c").read_bytes():
        raise ValueError("PID1 source drift")
    effective[RUNTIME_PATH]=files[profile.RUNTIME]
    effective[OWNER]=files[profile.OWNER]
    effective[ACCOUNT_PATH]=files[profile.ACCOUNT]
    return effective


def stage_inputs(receipt,rd,ld,basepack,rev):
    source={}
    for d in (rd,ld,basepack):
        for n,v in d.items():
            if n.startswith("inputs/"):
                if n in source and source[n]!=v:
                    raise ValueError("accepted input disagreement "+n)
                source[n]=v
    extras=(*PROFILE_INPUTS,SELF,TEST,live.SELF,live.TEST,packed.SELF,control.SELF,
            "scripts/m08_application_track_a_packed_live.py")
    for n in extras:
        v=old.checked_source(n,rev)
        if n not in (SELF,TEST) and v!=q.git_bytes(SOURCE_REV,n):
            raise ValueError("profile dependency drift "+n)
        if "inputs/"+n in source and source["inputs/"+n]!=v:
            raise ValueError("accepted input disagreement "+n)
        source["inputs/"+n]=v
    for n,v in source.items():
        if v!=old.checked_source(n[7:],rev):
            raise ValueError("accepted source drift "+n)
        q.write(receipt,n,v)
    return source


def source_candidate(receipt,rd,ld,trace_on):
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        for n in (old.HEADER,"workload.json"):
            (path/n).write_bytes(trace_on[n])
        files,manifest=profile.candidate(path)
    if files[profile.trace.TOP]!=rd["route_snapshot/"+Path(profile.trace.TOP).name]:
        raise ValueError("accepted trace-off PL source drift")
    linux_overlay(ld,files)
    for n,v in files.items():
        q.write(receipt,"candidate/"+n,v)
    q.put_json(receipt,"source_manifest.json",manifest)
    return files


def spans(plan):
    return {"kernel":(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
            "dt":plan["dt"],"initrd":plan["initrd"],"bl33":plan["bl33"]}


def bound_dt(raw,old_initrd,new_initrd):
    # Exact accepted DTB; change only the existing chosen end value if needed.
    q.exact(raw,live.native.DT_SHA,"accepted bound DT",46310)
    if not 0<new_initrd<=0x01e00000 or new_initrd%4:
        raise ValueError("new initrd extent/alignment")
    nodes,res,cpu=parse(raw)
    before=struct.pack(">Q",0x06200000+old_initrd)
    after=struct.pack(">Q",0x06200000+new_initrd)
    if nodes["/chosen"]["linux,initrd-start"]!=struct.pack(">Q",0x06200000) or \
       nodes["/chosen"]["linux,initrd-end"]!=before or raw[35736:35744]!=before:
        raise ValueError("accepted initrd property identity")
    updated=raw[:35736]+after+raw[35744:]
    nodes["/chosen"]["linux,initrd-end"]=after
    if parse(updated)!=(nodes,res,cpu):
        raise ValueError("unexpected DT semantic delta")
    return updated


def binding_inputs(receipt,basepack,values,files):
    image=(receipt/"Image").read_bytes()
    padded=(receipt/"linux_Image_padded.bin").read_bytes()
    initrd=(receipt/"initramfs.cpio").read_bytes()
    dt=bound_dt(basepack["bound_linux.dtb"],len(values["initramfs.cpio"]),len(initrd))
    memory,reserved=recovery.validate_dt((receipt/"retained/application_disabled.dtb").read_bytes())
    plan=layout(image,dt,initrd)
    validate_ranges(spans(plan),memory,reserved)
    if (plan["kernel_entry"]!=0x02000000 or len(padded)!=plan["image_size"] or
        padded!=image+bytes(plan["image_size"]-len(image)) or len(padded)%4 or
        (receipt/"retained/bl33.bin").read_bytes()!=values["bl33_load0.bin"]):
        raise ValueError("boot layout/retained BL33")
    header=q.exact(files[old.HEADER],ex.HEADER_SHA,"unchanged workload")
    bit=q.exact(basepack[q.BIT],live.candidate.BIT_SHA,"retained trace-off bit")
    outer={"bitstream":q.sha(bit),"pmu":q.sha(values["pmufw.elf"]),"fsbl":q.sha(values["fsbl.elf"])}
    payloads={"image":padded,"dtb":dt,"initrd":initrd,"bl33":values["bl33_load0.bin"]}
    prep=live.candidate.native.prep
    text,binding,digest=prep.package_header(prep.fmt.Layout(32,8,False),payloads,outer,q.sha(header))
    original=json.loads(basepack["binding/binding.json"])
    if original["binding_sha256"]!=live.candidate.BINDING_SHA or q.sha(json.dumps(
        original["binding"],sort_keys=True,separators=(",",":")).encode())!=original["binding_sha256"]:
        raise ValueError("accepted binding identity")
    expected=copy.deepcopy(original["binding"])
    for row in expected["boot"]:
        if row["name"] in ("image","dtb","initrd"):
            raw=payloads[row["name"]];row.update(bytes=len(raw),sha256=q.sha(raw))
    if binding!=expected or digest==original["binding_sha256"]:
        raise ValueError("unexpected binding delta")
    if padded==values["linux_Image.bin"] or initrd==values["initramfs.cpio"]:
        raise ValueError("profile kernel and PID1 must differ")
    q.write(receipt,"bound_linux.dtb",dt)
    q.write(receipt,"binding/m08_application_package.h",text.encode())
    q.put_json(receipt,"binding/binding.json",dict(binding=binding,binding_sha256=digest))
    q.put_json(receipt,"binding/layout.json",dict(plan=plan,used=spans(plan),
        memory=memory,reserved=reserved,dt_changed=dt!=basepack["bound_linux.dtb"],
        image_bytes=len(padded),initrd_bytes=len(initrd),retained_bit_sha256=q.sha(bit)))
    return digest


def do_linux(out,receipt,d,files,base,cross):
    # Build only changed Linux kernel and output-only PID1. No vendor PL or firmware work.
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
    check_owner((receipt/"owner_disassembly.txt").read_text(),
                (receipt/"owner_readelf.txt").read_text(),(receipt/"vmlinux_readelf.txt").read_text())
    for name,v in effective.items():
        if not name.startswith("review/") and (src/name).read_bytes()!=v:
            raise ValueError("effective source drift "+name)
    replay=out/"replayed_Image"
    run([cross+"objcopy",*recovery.replay_args((receipt/"Image.cmd").read_text(),cross),
         obj/"vmlinux",replay],"image_replay.txt")
    if replay.read_bytes()!=image or (obj/".config").read_bytes()!=cfg:
        raise ValueError("Image replay/config mismatch")
    q.write(receipt,"resolved.config",cfg)
    init=receipt/"init.elf"
    run([cross+"gcc","-Os","-nostdlib","-static","-ffreestanding","-fno-stack-protector",
         "-fno-pie","-no-pie","-Wl,-e,_start","-Wall","-Wextra","-Werror",
         "-DAPP_CAPTURE_BYTES="+str(CAPTURE_BYTES),
         receipt/"effective/review/m08_application_console_init.c","-o",init],"init_compile.txt")
    run([cross+"readelf","-h","-lW","-sW",init],"init_readelf.txt")
    run([cross+"objdump","-d",init],"init_disassembly.txt")
    check_pid1(init.read_bytes(),(receipt/"init_readelf.txt").read_text())
    initrd=recovery.console.cpio(init.read_bytes())
    q.write(receipt,"initramfs.cpio",initrd)
    dt=d["retained/application_disabled.dtb"]
    memory,reserved=recovery.validate_dt(dt)
    plan=layout(image,dt,initrd)
    prior=layout(d["Image"],dt,d["retained/initramfs.cpio"])
    used=spans(plan)
    validate_ranges(used,memory,reserved)
    if plan["kernel_entry"]!=0x02000000:
        raise ValueError("unexpected kernel entry")
    q.put_json(receipt,"boot_layout.json",{"plan":plan,"prior":prior,"used":used,
        "memory":memory,"reserved":reserved,"same_layout":plan==prior})
    q.write(receipt,"linux_Image_padded.bin",image+bytes(plan["image_size"]-len(image)))
    for name in ("application_disabled.dtb","bl33.bin","bl33.elf"):
        q.write(receipt,"retained/"+name,d["retained/"+name])
    return {"boot_spans":used,"retained_layout":plan==prior,"capture_bytes":CAPTURE_BYTES,
            "owner_enabled":False,"dt_enabled":False,"bl31_built":False}


def capture(text):
    # Only the dedicated PID1 emits this frame; no kernel message is legal
    # inside the hex body. Do not turn a partial/fault stream into success.
    if len(text)>UART_LIMIT:raise ValueError("UART log extent")
    text=text.decode("ascii",errors="strict").replace("\r","")
    if re.search(r"(?i)kernel panic|\bPANIC\b|\bSError\b|unhandled exception|M085_STARTUP_QUALIFY FAILED|M085_TEST3 PMU_TRANSPORT_FAILED|M08_APPLICATION_(?:SYSFS_FAILED|CAPTURE_UNAVAILABLE)|NPS1 op=[123] rc=-\d+|NPS1 op=2 rc=0",text):
        raise ValueError("terminal UART fault")
    markers=("M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
             "M085_STARTUP_QUALIFY PASS; ARM disabled",
             "NPS1 boot payload hashes verified; ARM not yet attempted",
             "M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1",
             "M08_APPLICATION_INIT","M08_APPLICATION_CAPTURE_BEGIN","M08_APPLICATION_CAPTURE_END",
             "M08_APPLICATION_IDLE_NO_COMMANDS")
    pos=[text.find(m) for m in markers]
    if pos!=sorted(set(pos)) or any(i<0 or text.count(m)!=1 for i,m in zip(pos,markers)):
        raise ValueError("UART marker order/identity")
    ops=list(re.finditer(r"NPS1 op=([123]) rc=(-?\d+) state=(\d+) seq=(\d+)(?=\n)",text))
    if (text.count("NPS1 op=")!=2 or len(ops)!=2 or
        tuple(tuple(map(int,m.groups()[:3])) for m in ops)!=((1,0,1),(3,0,3)) or
        not 0<int(ops[0][4])<int(ops[1][4])<=0xffffffff or
        not pos[3]<ops[0].start()<ops[1].start()<pos[4]):
        raise ValueError("UART provider evidence")
    lines=text.splitlines()
    start=lines.index(markers[6]);end=lines.index(markers[7])
    body=lines[start+1:end]
    if len(body)!=(CAPTURE_BYTES+63)//64 or any(len(s)!=min(128,2*CAPTURE_BYTES-i*128) or
                              not re.fullmatch(r"[0-9a-f]+",s) for i,s in enumerate(body)):
        raise ValueError("capture shape")
    raw=bytes.fromhex("".join(body))
    if len(raw)!=CAPTURE_BYTES:raise ValueError("capture size")
    return raw


def build(out,base,cross):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",physical_authorized=False,board_access=False,
                vivado_run=False,bitstream_created=False,bl31_built=False,
                fsbl_rebuilt=False,pmu_rebuilt=False,linux_built=False,
                binding_prepared=False,loader_created=False)
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        trace_on_raw=live.baseline_bytes(base)
        raw=find_archive(base,live.ARCHIVE,control.opt.BASELINE_PHYSICAL_SHA).read_bytes()
        actual=control.physical_control(raw)
        basepack,_,values,_=live.validate(actual["accepted_original_track_a_trace_off_pack.tar.gz"],rev,trace_on_raw)
        live.prior_guard(base,trace_on_raw)
        if (base/live.ATTEMPT).read_bytes()!=actual["attempt.json"]:
            raise ValueError("preserve trace-off guard")
        q.exact((base/packed.ATTEMPT).read_bytes(),PACKED_GUARD_SHA,"preserve packed guard")
        trace_on=q.records(trace_on_raw)
        rd,ld=ex.verify_receipts(
            find_archive(base,ex.ROUTE_ARCHIVE,ex.ROUTE_SHA).read_bytes(),
            find_archive(base,ex.LINUX_ARCHIVE,ex.LINUX_SHA).read_bytes(),rev)
        if ld["linux_Image_padded.bin"]!=values["linux_Image.bin"] or \
           ld["retained/initramfs.cpio"]!=values["initramfs.cpio"]:
            raise ValueError("accepted Linux/package mismatch")
        q.put_json(receipt,"accepted_inputs.json",dict(trace_off_physical_sha256=control.opt.BASELINE_PHYSICAL_SHA,
            trace_off_pack_sha256=live.PACK_SHA,trace_on_pack_sha256=live.baseline_physical.PACK_SHA,
            route_sha256=ex.ROUTE_SHA,linux_sha256=ex.LINUX_SHA,
            trace_off_guard_sha256=control.GUARD_SHA,packed_guard_sha256=PACKED_GUARD_SHA,
            retained_bit_sha256=live.candidate.BIT_SHA,profile_source_revision=SOURCE_REV))
        stage_inputs(receipt,rd,ld,basepack,rev)
        files=source_candidate(receipt,rd,ld,trace_on)
        q.put_json(receipt,"uart_envelope.json",envelope())
        q.write(receipt,"future_uart_gate.tcl",uart_gate(recovery.recovery_gate()).encode("ascii"))
        result.update(do_linux(out,receipt,ld,files,base,cross))
        result["linux_built"]=True
        result["binding_sha256"]=binding_inputs(receipt,basepack,values,files)
        result.update(status=PASS,binding_prepared=True)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(receipt,"result.json",result)
        q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_profile_native_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh native profile evidence directory required")
    return build(out,base,a.cross)


if __name__=="__main__":
    raise SystemExit(main())
