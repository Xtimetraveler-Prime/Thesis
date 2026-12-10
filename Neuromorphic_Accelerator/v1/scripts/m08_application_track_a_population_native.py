#!/usr/bin/env python3
"""Exact accepted full1024 inputs/Linux -> native BL31 and offline package only."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import tempfile

import m08_application_track_a_population as pop
import m08_application_track_a_batch as batch
import m08_application_track_a_batch_native as prior_native
import m08_application_track_a_batch_physical as prior_physical
import m08_application_physical as physical
import m08_application_native_pack as pack
import m08_application_tfa_native as native
import m08_application_build_linux as linux
import m08_m085_qualified_physical_session as q
from m08_m085_boot_integration_review import find_archive,layout,validate_ranges
from m08_m085_protected_dtb_review import parse

POP_SHA="a3a66e0ab4e382e3cc5f9f20e5054480cd68e17935ca1509d989a7d508ae04a7"
LINUX_SHA="932dc72b14c0944ac88bd0b331ffdcf0aed2785b7b56646ca3e58c50987cb890"
OWNER="34e015a729e8aa83c98033f70f6669ad76a0b6eb"
HEADER_SHA="887de8b010a78cdc51b7a47b62b272ff127174fefaac55bdeea58afd405ccb33"
IMAGE_SHA="ab82f5ee9b0c2fc0f5fdd362e9e70763001971fc64a93c34bc175c9b1c0a9d1c"
INITRD_SHA="b0a24c7b850bcbaf1352bce0b14861e2f6ad661e9a8a4fe2033a33ddc6bdde6a"
DT_SHA="ace39c90b15717bb0879a66a39b28be38151cee0f3a342bde6e4e70df55192cb"
PADDED_DT_SHA="97d4b7a2a088a281cb8941fa090f3fa56bc416710c6168e0bd50351ffd231c81"
BINDING_SHA="294760da1ea943cfcf29973fd60c7bd741853a3c4cb9aad1c33b22a1a5363a0c"
DDR_BYTES=6394500
OBSERVATION_MS=300000
UART_LIMIT=262144
SELF="scripts/m08_application_track_a_population_native.py"
TEST="tests/test_m08_application_track_a_population_native.py"
PASS="NPS1_TRACK_A_FULL1024_NATIVE_PACKAGE_REVIEW_ONLY"
POP_INPUTS=(pop.SELF,pop.TEST,pop.BUILD)
LINUX_INPUTS=(*prior_native.LINUX_INPUTS,*POP_INPUTS)
INPUTS=tuple(dict.fromkeys((*prior_native.INPUTS,prior_physical.SELF,prior_physical.TEST,*POP_INPUTS,SELF,TEST)))


def receipt_sources(d,names,rev):
    if {n[7:] for n in d if n.startswith("inputs/")}!=set(names):raise ValueError("original source set")
    for n in names:
        v=d["inputs/"+n]
        if v!=q.git_bytes(OWNER,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("original source drift "+n)


def population_records(br,lr,rev,old,checked):
    b=q.records(q.exact(br,POP_SHA,"accepted population inputs",285095))
    l=q.records(q.exact(lr,LINUX_SHA,"accepted population Linux",6871523))
    if len(b)!=8 or len(l)!=73 or any(d["owner_revision.txt"].decode().strip()!=OWNER for d in (b,l)):
        raise ValueError("population receipt identity")
    receipt_sources(b,POP_INPUTS,rev);receipt_sources(l,LINUX_INPUTS,rev)
    a=json.loads(b["result.json"]);r=json.loads(l["result.json"])
    if (a["status"]!=pop.PASS or a["frames"]!=1024 or a["capture_bytes"]!=pop.CAPTURE_BYTES or a["header_sha256"]!=HEADER_SHA or
        any(a.get(k) is not False for k in ("board_access","physical_authorized","golden_outputs_staged")) or
        r["status"]!="M08_APPLICATION_POPULATION_LINUX_BUILD_ONLY_PASS" or r["linux_built"] is not True or
        any(r.get(k) is not False for k in ("board_access","physical_authorized","vivado_run","owner_enabled","dt_enabled","console_route_final","bl31_built"))):
        raise ValueError("population result scope")
    if json.loads(b["accepted_four_frame_review.json"])!={"archive_sha256":pop.ORIGINAL_SHA,"capture":checked}:
        raise ValueError("accepted four-frame replay")
    header=q.exact(b["workload/m08_application_workload.h"],HEADER_SHA,"population header")
    expected,w=pop.full_header(old["m08_application_workload.h"],old["workload.json"],pop.pixels_from(header))
    if expected!=header or w!=json.loads(b["workload/workload.json"]) or l["workload.json"]!=b["workload/workload.json"]:
        raise ValueError("population workload replay")
    upstream={n[9:]:v for n,v in l.items() if n.startswith("upstream/")}
    if set(upstream)!=set(linux.linux.PINS) or any(native.tfa.blob(v)!=linux.linux.PINS[n] for n,v in upstream.items()):
        raise ValueError("Linux vendor pins")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        for n in ("m08_application_workload.h","workload.json"):q.write(path,n,b["workload/"+n])
        files,meta=pop.population_overlay(path,upstream)
    if files!={n[10:]:v for n,v in l.items() if n.startswith("effective/")} or meta!=r["layout"]:
        raise ValueError("Linux overlay replay")
    if l["accepted.config"]!=l["resolved.config"] or q.sha(l["resolved.config"])!="723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595":
        raise ValueError("closed Linux config")
    log=l["kernel_build.txt"].decode()
    if not log.endswith("exit=0\n") or not re.search(r"(?m)^\s*CC\s+drivers/misc/nps1_application/m08_application_static_owner\.o$",log) or not re.search(r"(?m)^\s*LD\s+vmlinux$",log):
        raise ValueError("native Linux build")
    if len(re.findall(r"R_AARCH64_CALL26\s+ktime_get_raw(?:_ns)?\b",l["owner_disassembly.txt"].decode()))!=2:
        raise ValueError("two raw timing call relocations")
    image=q.exact(l["linux_Image_padded.bin"],IMAGE_SHA,"population padded Image",6160384)
    if image!=l["Image"]+bytes(len(image)-len(l["Image"])):raise ValueError("Image padding")
    q.exact(l["initramfs.cpio"],INITRD_SHA,"population initramfs",3332)
    q.exact(l["application_disabled.dtb"],prior_native.DISABLED_DT_SHA,"unchanged disabled DT",46070)
    if l["bl33.bin"]!=old["payloads/bl33_load0.bin"]:raise ValueError("BL33 changed")
    return b,l


def update_dt(raw):
    # Exact original FDT structure, one known property value; do not
    # regenerate unrelated bytes or change the protected reservation.
    q.exact(raw,physical.DT_SHA,"prior bound DT",46310)
    nodes,res,cpu=parse(raw)
    before=struct.pack(">Q",0x06200d1c);after=struct.pack(">Q",0x06200d04)
    if nodes["/chosen"]["linux,initrd-end"]!=before or raw[35736:35744]!=before:
        raise ValueError("prior initrd end property")
    updated=raw[:35736]+after+raw[35744:]
    nodes["/chosen"]["linux,initrd-end"]=after
    if parse(updated)!=(nodes,res,cpu):raise ValueError("unexpected DT semantic delta")
    return q.exact(updated,DT_SHA,"updated bound DT",46310)


def new_binding(l,old,bit):
    q.exact(l["application_disabled.dtb"],prior_native.DISABLED_DT_SHA,"disabled DT",46070)
    q.exact(l["bl33.elf"],"8d95d7daf923fd70f3a1bdf3f67fe774b8f8247fe53ca881fa58cc809d4169b2","BL33 ELF",66248)
    if l["bl33.bin"]!=old["payloads/bl33_load0.bin"] or len(l["initramfs.cpio"])!=3332:
        raise ValueError("BL33/initramfs extent")
    dt=update_dt(old["bound_linux.dtb"])
    d={n:l[n] for n in ("linux_Image_padded.bin","initramfs.cpio","bl33.bin","bl33.elf","workload.json")}
    d.update(application_candidate_dtb=dt)
    d["application_candidate.dtb"]=d.pop("application_candidate_dtb")
    d["protected_fsbl.elf"]=old["payloads/fsbl.elf"]
    d["accepted_test3_pmufw.elf"]=old["payloads/pmufw.elf"]
    d["m08_application_workload.h"]=l["effective/drivers/misc/nps1_application/m08_application_workload.h"]
    memory,reserved=linux.validate_dt(l["application_disabled.dtb"])
    plan=layout(l["Image"],dt,d["initramfs.cpio"])
    used={"kernel":(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
        "dt":plan["dt"],"initrd":plan["initrd"],"bl33":plan["bl33"]}
    validate_ranges(used,memory,reserved)
    if plan["kernel_entry"]!=0x02000000 or plan["image_size"]!=6160384:raise ValueError("Image footprint")
    plan["dma_reserved"]=list(linux.WINDOW)
    outer={"bitstream":q.sha(bit),"pmu":q.sha(d["accepted_test3_pmufw.elf"]),"fsbl":q.sha(d["protected_fsbl.elf"])}
    hdr,binding,digest=native.prep.package_header(native.prep.fmt.Layout(32,8,True),
        {n:d[k] for n,k in native.PAYLOADS.items()},outer,q.sha(d["m08_application_workload.h"]))
    if digest!=BINDING_SHA:raise ValueError("population binding identity")
    return d,hdr.encode(),binding,{"plan":plan,"used":used,"memory":memory,"reserved":reserved}


def check_linked(elf,binding):
    segs=native.load_segments(elf,0x1000,0,0x200000)
    if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,57344,5),(0xf000,126976,6)]:
        raise ValueError("BL31 LOAD geometry changed")
    boot=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4) for r in binding["boot"])
    desc=bytes.fromhex(BINDING_SHA)+struct.pack("<IIIIQQ",32,8,1,4608,0x7fe00000,0x100000)
    if len(boot)!=192 or segs[0][1].count(boot)!=1 or segs[0][1].count(desc)!=1:
        raise ValueError("linked boot/binding objects")
    return segs


def gate():
    s=batch.gate()
    for a,b in (("terminal rc=0 frames=4 capture=1 retained=1","terminal rc=0 frames=1024 capture=1 retained=1"),
                ("$end-$begin!=825","$end-$begin!=1345"),("105376-$count","172032-$count"),
                ("$count!=105376","$count!=172032"),("+90000","+%d"%OBSERVATION_MS),
                ("        set text [m085_uart $uart]","        if {[file size $uart]>%d} {error \"NPS1 UART extent exceeded; power off\"}\n        set text [m085_uart $uart]"%UART_LIMIT)):
        s=pack.once(s,a,b)
    return s


def derive(old,m,values):
    s=q.exact(old[q.RUNNER],prior_physical.RUNNER_SHA,"accepted four-frame Tcl").decode("ascii")
    s=pack.once(s,batch.gate(),gate())
    s=pack.once(s,"# M08.5 distinct NPS1 Track A four-frame application candidate, XSDB 2025.2.",
                  "# M08.5 distinct NPS1 Track A full1024 compact timed candidate, XSDB 2025.2.")
    rows=[]
    if set(values)!=set(pack.NAMES) or len(m["payloads"])!=8:raise ValueError("payload set")
    for a in m["payloads"]:
        n=a["name"];v=values[n];row=dict(a,bytes=len(v),sha256=q.sha(v))
        if a.get("address")!=pack.ADDR[n]:raise ValueError("address drift")
        s=pack.once(s,"%s %d %s"%(n,a["bytes"],a["sha256"]),
                    "%s %d %s"%(n,row["bytes"],row["sha256"]))
        if "address" in row and (row["address"]%4 or len(v)%4):raise ValueError("transport alignment")
        rows.append(row)
    spans=sorted((a["address"],a["address"]+a["bytes"]) for a in rows if "address" in a)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("population staging ranges")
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
        prior_path=find_archive(base,pop.ORIGINAL,pop.ORIGINAL_SHA)
        old,checked=pop.accepted(prior_path.read_bytes(),rev)
        b,l=population_records(br,lr,rev,old,checked)
        for n,v in (("accepted_original_application_track_a_population_inputs.tar.gz",br),
                    ("accepted_original_application_track_a_population_linux.tar.gz",lr)):
            q.write(receipt,n,v)
        prior_raw=prior_path.read_bytes()
        prior=q.records(q.exact(prior_raw,pop.ORIGINAL_SHA,"accepted prior physical",pop.ORIGINAL_BYTES))
        old_raw=prior["accepted_original_application_track_a_population_native.tar.gz"]
        bit=old[q.BIT]
        d,hdr,binding,plan=new_binding(l,old,bit)
        q.write(receipt,"binding/m08_application_package.h",hdr)
        q.put_json(receipt,"binding/binding.json",{"binding":binding,"binding_sha256":BINDING_SHA})
        q.put_json(receipt,"boot_layout.json",plan)
        q.write(receipt,"workload.json",d["workload.json"])
        q.write(receipt,"m08_application_workload.h",d["m08_application_workload.h"])
        q.write(receipt,"accepted_original_application_track_a_batch_native.tar.gz",old_raw)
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
        if count!=10584:raise ValueError("linked code word count changed; review")
        vals,inventory=native.inventory(d,bit,binding,elf)
        # The shared inventory helper labels the historical pilot binding.
        # Explicitly replace that provenance field for this separate package.
        inventory["binding_sha256"]=BINDING_SHA
        q.put_json(receipt,"payload_inventory.json",inventory)
        values={n:vals[k] for n,k in pack.NAMES.items()}
        values["linux.dtb"]=q.exact(values["linux.dtb"]+b"\0\0",PADDED_DT_SHA,"aligned updated DT",46312)
        m=json.loads(old["manifest.json"])
        runner,rows=derive(old,m,values)
        q.write(receipt,"original_"+q.RUNNER,old[q.RUNNER])
        q.write(receipt,q.RUNNER,runner);q.syntax_check(runner,receipt)
        q.write(receipt,"bound_linux.dtb",d["application_candidate.dtb"])
        q.write(receipt,q.BIT,bit)
        for n,v in values.items():q.write(receipt,"payloads/"+n,v)
        manifest={"profile":"NPS1_TRACK_A_FULL1024_COMPACT_TIMED_OFFLINE_ONLY","owner_revision":rev,
            "accepted_four_frame_sha256":pop.ORIGINAL_SHA,"population_sha256":POP_SHA,"linux_sha256":LINUX_SHA,
            "binding_sha256":BINDING_SHA,"bl31_sha256":q.sha(elf),"bitstream_sha256":q.sha(bit),
            "runner_sha256":q.sha(runner),"original_runner_sha256":prior_physical.RUNNER_SHA,
            "payloads":rows,"debugger_staging_bytes":DDR_BYTES,"dt_bound_bytes":46310,
            "dt_bound_sha256":DT_SHA,"capture_bytes":pop.CAPTURE_BYTES,
            "frames":1024,"commands":27648,"contains_conditional_arm":True,
            "hardware_trace":True,"capture_trace":False,"clock":pop.CLOCK,"uart_observation_ms":OBSERVATION_MS,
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
        q.seal(out,"original_application_track_a_population_native.tar.gz")
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_population_native_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh population native evidence directory required")
    bp=find_archive(base,pop.ARCHIVE,POP_SHA)
    lp=find_archive(base,"original_application_track_a_population_linux.tar.gz",LINUX_SHA)
    return build(base,out,bp,lp,a.cross)


if __name__=="__main__":raise SystemExit(main())
