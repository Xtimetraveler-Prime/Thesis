#!/usr/bin/env python3
"""Four-frame Track A native BL31 and offline package, no board launch.

Reuse the exact physically accepted outer hardware/firmware and DT/BL33.
Build only BL31 against the new measured Image/initramfs/header binding.
"""
import argparse
import contextlib
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile

import m08_application_track_a_batch as batch
import m08_application_physical as physical
import m08_application_native_pack as pack
import m08_application_tfa_native as native
import m08_application_build_linux as linux
import m08_m085_qualified_physical_session as q
from m08_m085_boot_integration_review import find_archive,layout,validate_ranges

BATCH_SHA="f48b8f365bc180f4736047b346740490aa379a7539027a50c0c1ef4b1bf072a6"
LINUX_SHA="2475df9b5fdba64bbf857af72f54ea8e8d2f625c0ee23f5851f9eb2a583f1c38"
OWNER="b8cb1e6b3c5b4821e2cfa427dbc929768b51522c"
HEADER_SHA="410a9bf07374664b5d44c7e4995e59aa9dff26bb0597778bea8379af13144c4a"
PIXELS_SHA="a9814d46323a81009aee608f8001476601e3f08e3f1ea4ffdc9a415f45712ed8"
BINDING_SHA="0c4d24bd018ee360de0bf9e33dba9a051d022b16b9428c53d9860b62f4d9d405"
IMAGE_SHA="62bd3fc8c7fdea0e19c0ca0e27604c82a812b05cff403ce9ea0379d77ee06c8b"
INITRD_SHA="5dad8b106abd7f57538f39c4ed4470f93d1aeeee12e25eb7da7916724ada9a40"
DISABLED_DT_SHA="cabba2ee6e40b2f8539f3a33a08ebbb4a839d79c0aa704a8e718e640bae36e55"
SELF="scripts/m08_application_track_a_batch_native.py"
TEST="tests/test_m08_application_track_a_batch_native.py"
PASS="NPS1_TRACK_A_FOUR_FRAME_NATIVE_PACKAGE_REVIEW_ONLY"
DDR_BYTES=5542556
LINUX_INPUTS=("scripts/m08_application_build_linux.py","scripts/m08_application_stage_native.py",
    "scripts/m08_application_prepare_inputs.py","kernel/m08_application_native.h",
    "kernel/m08_application_static_owner.c","kernel/Kbuild.application",
    "kernel/m08_application_console_init.c","kernel/m08_application_review.dtso",
    "kernel/m085_static_review.config","kernel/m085_console_review.config",
    "firmware/boot/m085_linux_entry.S","firmware/boot/m085_linux_entry.ld")
INPUTS=tuple(dict.fromkeys((*pack.INPUTS,physical.SELF,physical.TEST,batch.SELF,batch.TEST,
    *LINUX_INPUTS,SELF,TEST)))


def receipt_sources(d,names,rev):
    if {n[7:] for n in d if n.startswith("inputs/")}!=set(names):
        raise ValueError("original receipt source set")
    for n in names:
        if d["inputs/"+n]!=q.git_bytes(OWNER,n) or d["inputs/"+n]!=q.git_bytes(rev,n) or d["inputs/"+n]!=(q.ROOT/n).read_bytes():
            raise ValueError("original receipt source drift "+n)


def batch_records(batch_raw,linux_raw,rev,pkg,checked):
    b=q.records(q.exact(batch_raw,BATCH_SHA,"accepted four-frame input original",32051))
    l=q.records(q.exact(linux_raw,LINUX_SHA,"accepted four-frame Linux original",5961000))
    if len(b)!=8 or len(l)!=70 or any(d["owner_revision.txt"].decode().strip()!=OWNER for d in (b,l)):
        raise ValueError("four-frame receipt identity")
    receipt_sources(b,(batch.SELF,batch.TEST),rev)
    receipt_sources(l,LINUX_INPUTS,rev)
    br=json.loads(b["result.json"]);lr=json.loads(l["result.json"])
    if (br["status"]!=batch.PASS or br["frames"]!=4 or br["expected_capture_bytes"]!=batch.CAPTURE_BYTES or
        br["header_sha256"]!=HEADER_SHA or br["selected_pixels_sha256"]!=PIXELS_SHA or
        any(br.get(k) is not False for k in ("physical_authorized","board_access","linux_built","bitstream_created","golden_outputs_staged")) or
        lr["status"]!="M08_APPLICATION_LINUX_BUILD_ONLY_PASS" or lr["linux_built"] is not True or
        any(lr.get(k) is not False for k in ("physical_authorized","board_access","vivado_run","owner_enabled","dt_enabled","console_route_final","bl31_built"))):
        raise ValueError("native receipt outcome")
    if json.loads(b["accepted_pilot_review.json"])!={"archive_sha256":batch.PILOT_SHA,"capture":checked}:
        raise ValueError("pilot review changed")
    header=q.exact(b["workload/m08_application_workload.h"],HEADER_SHA,"four-frame header")
    w=json.loads(b["workload/workload.json"])
    if (l["workload.json"]!=b["workload/workload.json"] or
        l["effective/drivers/misc/nps1_application/m08_application_workload.h"]!=header or
        lr["layout"]!={"capture_bytes":batch.CAPTURE_BYTES,"layout":w,"owner_enabled":False} or
        b["batch_uart_gate.tcl"]!=batch.gate().encode()):
        raise ValueError("four-frame workload replay")
    old=pkg["m08_application_workload.h"]
    # The exact full pool was checked by the accepted input preparer; replay
    # the byte-level change against the previously accepted pilot header.
    import re
    match=re.findall(rb"\bapp_pixels\[\] = \{\n([0-9,\s]+)\n\};",header)
    if len(match)!=1:raise ValueError("four-frame pixels")
    pixels=bytes(int(x) for x in match[0].split(b",") if x.strip())
    q.exact(pixels,PIXELS_SHA,"four original pixels",3136)
    a,z,first=batch.pilot.inputs(old)
    expected=batch.replace_once(old.decode(),"#define APP_FRAMES 1U\n","#define APP_FRAMES 4U\n")
    expected=batch.replace_once(expected,batch.prep.array("app_pixels","na_u8",first),
                                  batch.prep.array("app_pixels","na_u8",pixels))
    expected_w=json.loads(pkg["workload.json"])
    expected_w.update(frames=4,header_sha256=HEADER_SHA,selected_pixels_sha256=PIXELS_SHA)
    if pixels[:784]!=first or expected.encode()!=header or w!=expected_w:
        raise ValueError("four-frame exact header delta")
    upstream={n[9:]:v for n,v in l.items() if n.startswith("upstream/")}
    if set(upstream)!=set(linux.linux.PINS) or any(native.tfa.blob(v)!=linux.linux.PINS[n] for n,v in upstream.items()):
        raise ValueError("Linux vendor pins")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        for n in ("m08_application_workload.h","workload.json"):
            q.write(path,n,b["workload/"+n])
        files,meta=native.stage.kernel_overlay(path,upstream)
    if files!={n[10:]:v for n,v in l.items() if n.startswith("effective/")}:
        raise ValueError("Linux overlay replay")
    if l["accepted.config"]!=l["resolved.config"] or q.sha(l["resolved.config"])!="723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595":
        raise ValueError("Linux configuration")
    log=l["kernel_build.txt"].decode()
    if not log.endswith("exit=0\n") or not re.search(r"(?m)^\s*CC\s+drivers/misc/nps1_application/m08_application_static_owner\.o$",log) or not re.search(r"(?m)^\s*LD\s+vmlinux$",log):
        raise ValueError("native Linux compile/link")
    image=q.exact(l["linux_Image_padded.bin"],IMAGE_SHA,"four-frame padded Image",5308416)
    if image!=l["Image"]+bytes(len(image)-len(l["Image"])):
        raise ValueError("Image padding")
    q.exact(l["initramfs.cpio"],INITRD_SHA,"four-frame initramfs",3356)
    q.exact(l["application_disabled.dtb"],DISABLED_DT_SHA,"unchanged disabled DT",46070)
    if l["bl33.bin"]!=pkg["payloads/bl33_load0.bin"]:
        raise ValueError("BL33 changed")
    return b,l


def new_binding(l,protected,bit):
    # Same disabled DT and initrd extent allow exact reuse of accepted final DT.
    if (q.sha(l["application_disabled.dtb"])!=DISABLED_DT_SHA or
        len(l["initramfs.cpio"])!=len(protected["initramfs.cpio"]) or
        l["bl33.elf"]!=protected["bl33.elf"] or l["bl33.bin"]!=protected["bl33.bin"]):
        raise ValueError("unchanged DT/BL33 requirements")
    d=dict(protected)
    for n in ("linux_Image_padded.bin","initramfs.cpio","workload.json"):
        d[n]=l[n]
    d["m08_application_workload.h"]=l["effective/drivers/misc/nps1_application/m08_application_workload.h"]
    dt=q.exact(d["application_candidate.dtb"],physical.DT_SHA,"retained final DT",46310)
    memory,reserved=linux.validate_dt(l["application_disabled.dtb"])
    plan=layout(l["Image"],dt,d["initramfs.cpio"])
    used={"kernel":(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
        "dt":plan["dt"],"initrd":plan["initrd"],"bl33":plan["bl33"]}
    validate_ranges(used,memory,reserved)
    if plan["kernel_entry"]!=0x02000000 or plan["image_size"]!=len(d["linux_Image_padded.bin"]):
        raise ValueError("new Image layout")
    plan["dma_reserved"]=list(linux.WINDOW)
    outer={"bitstream":q.sha(bit),"pmu":q.sha(d["accepted_test3_pmufw.elf"]),"fsbl":q.sha(d["protected_fsbl.elf"])}
    hdr,binding,digest=native.prep.package_header(native.prep.fmt.Layout(32,8,True),
        {n:d[k] for n,k in native.PAYLOADS.items()},outer,q.sha(d["m08_application_workload.h"]))
    if digest!=BINDING_SHA:raise ValueError("reviewed four-frame binding identity")
    return d,hdr.encode(),binding,{"plan":plan,"used":used,"memory":memory,"reserved":reserved}


def check_linked(elf,binding):
    segs=native.load_segments(elf,0x1000,0,0x200000)
    if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,57344,5),(0xf000,126976,6)]:
        raise ValueError("BL31 LOAD geometry changed; review before deriving loader")
    ro=segs[0][1]
    boot=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4) for r in binding["boot"])
    desc=bytes.fromhex(BINDING_SHA)+struct.pack("<IIIIQQ",32,8,1,4608,0x7fe00000,0x100000)
    if len(boot)!=192 or ro.count(boot)!=1 or ro.count(desc)!=1:
        raise ValueError("actual linked boot/binding objects")
    return segs


def derive(pkg,m,values):
    # Derive from the physically accepted, already aligned single-image runner.
    old,_,tm=physical.transport(pkg,m)
    s=old.decode("ascii")
    s=pack.once(s,pack.GATE,batch.gate())
    s=pack.once(s,"# M08.5 distinct NPS1 Track A application candidate, XSDB 2025.2.",
                  "# M08.5 distinct NPS1 Track A four-frame application candidate, XSDB 2025.2.")
    rows=[]
    for a in tm["payloads"]:
        n=a["name"];v=values[n]
        row=dict(a,bytes=len(v),sha256=q.sha(v))
        s=pack.once(s,"%s %d %s"%(n,a["bytes"],a["sha256"]),
                       "%s %d %s"%(n,row["bytes"],row["sha256"]))
        if "address" in row and (row["address"]%4 or len(v)%4):raise ValueError("transport alignment")
        rows.append(row)
    spans=sorted((a["address"],a["address"]+a["bytes"]) for a in rows if "address" in a)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("four-frame staging ranges")
    release="mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"
    if s.count(release)!=1 or s.index(release)>s.index("    nps1_wait $uart\n"):
        raise ValueError("single release boundary")
    return s.encode("ascii"),rows


def build(base,out,batch_path,linux_path,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"board_access":False,
        "boot_authorized":False,"arm_authorized":False,"bl31_built":False,
        "fsbl_rebuilt":False,"pmu_rebuilt":False,"bitstream_created":False,
        "linux_rebuilt":False,"loader_created":False,"xsdb_smoke_pass":False}
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for n in INPUTS:
            v=(q.ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n):raise ValueError("uncommitted source "+n)
            q.write(receipt,"inputs/"+n,v)
        br=batch_path.read_bytes();lr=linux_path.read_bytes()
        pilot_path=find_archive(base,physical.ARCHIVE,batch.PILOT_SHA)
        pkg,checked=batch.accepted_pilot(pilot_path.read_bytes(),rev)
        b,l=batch_records(br,lr,rev,pkg,checked)
        for n,v in (("accepted_original_application_track_a_batch_inputs.tar.gz",br),
                    ("accepted_original_application_linux_build.tar.gz",lr)):
            q.write(receipt,n,v)
        old_raw=pkg["accepted_original_application_tfa_native.tar.gz"]
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            old,old_values,_,protected=pack.native_records(old_raw,Path(tmp))
        bit=old_values["nps1_application.bit"]
        d,hdr,binding,plan=new_binding(l,protected,bit)
        q.write(receipt,"binding/m08_application_package.h",hdr)
        q.put_json(receipt,"binding/binding.json",{"binding":binding,"binding_sha256":BINDING_SHA})
        q.put_json(receipt,"boot_layout.json",plan)
        q.write(receipt,"workload.json",d["workload.json"])
        q.write(receipt,"m08_application_workload.h",d["m08_application_workload.h"])
        q.write(receipt,"accepted_original_application_tfa_native.tar.gz",old_raw)
        for tool in ("git","make",cross+"gcc",cross+"readelf",cross+"objdump","tclsh","xsdb"):
            if not shutil.which(tool):raise ValueError("missing native tool "+tool)
        if str(Path(shutil.which("xsdb")).resolve())!=physical.XSDB_PATH:
            raise ValueError("source reviewed Vivado 2025.2 XSDB")
        source,_=native.fs.prior.accepted_tfa(base,receipt)
        src=out/"tfa";tfa=native.tfa
        tfa.command(["git","clone","--no-hardlinks","--no-checkout",source,src],out,receipt/"clone.txt")
        tfa.command(["git","checkout","--detach",tfa.REV],src,receipt/"checkout.txt")
        pins={**tfa.PINS,**native.fs.prior.EXTRA_PINS,native.fs.prior.PLATFORM:native.stage.PLATFORM_PIN}
        upstream=native.stage.check_checkout(src,tfa.REV,pins)
        for n,v in upstream.items():
            if v!=old["upstream/"+n]:raise ValueError("vendor source changed")
            q.write(receipt,"upstream/"+n,v)
        files,meta=native.stage.tfa_overlay(receipt/"binding",upstream)
        previous={n[10:]:v for n,v in old.items() if n.startswith("effective/")}
        changed={n for n,v in files.items() if v!=previous.get(n)}
        if set(files)!=set(previous) or changed!={native.PKG+"/m08_application_package.h"}:
            raise ValueError("only binding header may change")
        for n,v in files.items():
            q.write(receipt,"effective/"+n,v)
            target=src/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(v)
        q.put_json(receipt,"overlay.json",meta)
        env=dict(os.environ)
        for k in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES"):env.pop(k,None)
        tfa.command([cross+"gcc","--version"],out,receipt/"compiler.txt")
        tfa.command(["make","-j2","PLAT=zynqmp","DEBUG=1","SPD=none","ZYNQMP_WDT_RESTART=0",
            "ZYNQMP_CONSOLE=cadence1","CONSOLE_RUNTIME=cadence1","CUSTOM_PKG_PATH="+native.PKG,
            "CROSS_COMPILE="+cross,"bl31"],src,receipt/"build.txt",env)
        builddir=src/"build/zynqmp/debug/bl31"
        for n in ("bl31.elf","bl31.map"):q.write(receipt,n,(builddir/n).read_bytes())
        elf=(receipt/"bl31.elf").read_bytes()
        result.update(bl31_built=True,bl31_sha256=q.sha(elf),bl31_bytes=len(elf))
        if not native.build_log_ok((receipt/"build.txt").read_text()) or any((src/n).read_bytes()!=v for n,v in files.items()):
            raise ValueError("native compile/link or source drift")
        tfa.command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
        tfa.command([cross+"objdump","-d",receipt/"bl31.elf"],out,receipt/"bl31_disassembly.txt")
        check_linked(elf,binding)
        count=native.old.code_words(elf,(receipt/"bl31_disassembly.txt").read_bytes())
        if not count:raise ValueError("linked code words")
        vals,inventory=native.inventory(d,bit,binding,elf)
        # The shared inventory helper labels the historical pilot binding.
        # Explicitly replace that provenance field for this separate package.
        inventory["binding_sha256"]=BINDING_SHA
        q.put_json(receipt,"payload_inventory.json",inventory)
        values={n:vals[k] for n,k in pack.NAMES.items()}
        values["linux.dtb"]=q.exact(values["linux.dtb"]+b"\0\0",physical.PADDED_SHA,"aligned retained DT",46312)
        m=json.loads(pkg["manifest.json"])
        runner,rows=derive(pkg,m,values)
        q.write(receipt,"original_"+q.RUNNER,physical.transport(pkg,m)[0])
        q.write(receipt,q.RUNNER,runner);q.syntax_check(runner,receipt)
        q.write(receipt,"bound_linux.dtb",d["application_candidate.dtb"])
        q.write(receipt,q.BIT,bit)
        for n,v in values.items():q.write(receipt,"payloads/"+n,v)
        manifest={"profile":"NPS1_TRACK_A_FOUR_FRAME_OFFLINE_ONLY","owner_revision":rev,
            "accepted_pilot_sha256":batch.PILOT_SHA,"batch_sha256":BATCH_SHA,"linux_sha256":LINUX_SHA,
            "binding_sha256":BINDING_SHA,"bl31_sha256":q.sha(elf),"bitstream_sha256":q.sha(bit),
            "runner_sha256":q.sha(runner),"original_runner_sha256":physical.TRANSPORT_RUNNER_SHA,
            "payloads":rows,"debugger_staging_bytes":DDR_BYTES,"dt_bound_bytes":46310,
            "dt_bound_sha256":physical.DT_SHA,"capture_bytes":batch.CAPTURE_BYTES,
            "frames":4,"commands":108,"contains_conditional_arm":True,
            "physical_release":False,"boot_authorized":False,"arm_authorized":False}
        q.put_json(receipt,"manifest.json",manifest)
        result.update(loader_created=True,linked_instruction_words=count,binding_sha256=BINDING_SHA,
            runner_sha256=q.sha(runner),manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()))
        with (receipt/"xsdb_smoke.log").open("x") as log,contextlib.redirect_stdout(log):
            if physical.host.check_xsdb()!=0:raise ValueError("offline terminal smoke")
        result.update(status=PASS,xsdb_smoke_pass=True)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        for n in ("bl31.elf","bl31.map"):
            p=out/"tfa/build/zynqmp/debug/bl31"/n
            if p.is_file() and not (receipt/n).exists():q.write(receipt,n,p.read_bytes())
        q.put_json(receipt,"result.json",result)
        q.seal(out,"original_application_track_a_batch_native.tar.gz")
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_batch_native_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh batch native evidence directory required")
    bp=find_archive(base,"original_application_track_a_batch_inputs.tar.gz",BATCH_SHA)
    lp=find_archive(base,"original_application_linux_build.tar.gz",LINUX_SHA)
    return build(base,out,bp,lp,a.cross)


if __name__=="__main__":raise SystemExit(main())
