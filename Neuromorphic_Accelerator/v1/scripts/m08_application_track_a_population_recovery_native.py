#!/usr/bin/env python3
"""Offline BL31-only continuation of the exact reviewed scheduled Linux build."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import struct

import m08_application_track_a_population_recovery_linux as recovery
import m08_application_track_a_population_native as previous
import m08_application_track_a_population_physical as prior
import m08_application_track_a_population as pop
import m08_application_physical as physical
import m08_application_native_pack as pack
import m08_application_tfa_native as native
import m08_application_build_linux as linux
import m08_m085_qualified_physical_session as q
from m08_m085_boot_integration_review import find_archive,layout,validate_ranges

LINUX_SHA="a8843710099056c983ef60996e5ca13f65ad0e55a145f9cf2e4ffffde60eb53a"
LINUX_BYTES=6891821
OWNER="0a658051326ee4e2f9ff0288f957d46032bf1145"
IMAGE_SHA="2d0d2296670f167094b9bcae308b3f4d3a64f65a5fe4154e28d04ec8489bae44"
BINDING_SHA="4b057c90f329ac1013c8f64a79fd0394cd5ffb3f178d6a3b8df77d7ba7b3e337"
DT_SHA=previous.DT_SHA
PADDED_DT_SHA=previous.PADDED_DT_SHA
DDR_BYTES=previous.DDR_BYTES
OBSERVATION_MS=recovery.OBSERVATION_MS
SELF="scripts/m08_application_track_a_population_recovery_native.py"
TEST="tests/test_m08_application_track_a_population_recovery_native.py"
ARCHIVE="original_application_track_a_population_recovery_native.tar.gz"
PASS="NPS1_TRACK_A_FULL1024_RECOVERY_NATIVE_PACKAGE_REVIEW_ONLY"
LINUX_INPUTS=(*previous.LINUX_INPUTS,previous.SELF,previous.TEST,prior.SELF,prior.TEST,recovery.SELF,recovery.TEST)
INPUTS=tuple(dict.fromkeys((*previous.INPUTS,previous.SELF,previous.TEST,prior.SELF,prior.TEST,
                            recovery.SELF,recovery.TEST,SELF,TEST)))


def check_calls(text):
    calls=re.findall(r"(?m)^\s*([0-9a-f]+): R_AARCH64_CALL26\s+(ktime_get_raw(?:_ns)?|__cond_resched)\s*$",text)
    if [name for _,name in calls]!=["ktime_get_raw","ktime_get_raw","__cond_resched"] or not (
            int(calls[0][0],16)<int(calls[1][0],16)<int(calls[2][0],16)):
        raise ValueError("linked owner timing/scheduling relocations")


def linux_records(raw,rev,old,evidence):
    l=q.records(q.exact(raw,LINUX_SHA,"accepted recovery Linux original",LINUX_BYTES))
    if len(l)!=81 or l["owner_revision.txt"].decode().strip()!=OWNER:
        raise ValueError("recovery Linux receipt identity")
    if {n[7:] for n in l if n.startswith("inputs/")}!=set(LINUX_INPUTS):
        raise ValueError("recovery Linux source set")
    for n in LINUX_INPUTS:
        if l["inputs/"+n]!=q.git_bytes(OWNER,n) or l["inputs/"+n]!=q.git_bytes(rev,n) or l["inputs/"+n]!=(q.ROOT/n).read_bytes():
            raise ValueError("recovery Linux source drift "+n)
    r=json.loads(l["result.json"])
    if (r["status"]!=recovery.PASS or r["linux_built"] is not True or
        any(r.get(k) is not False for k in ("physical_authorized","board_access","vivado_run","owner_enabled","dt_enabled","console_route_final","bl31_built"))):
        raise ValueError("recovery Linux outcome")
    if json.loads(l["failure_review.json"])!=evidence or l["recovery_uart_gate.tcl"]!=recovery.recovery_gate().encode():
        raise ValueError("recovery provenance/gate")
    old_l=q.records(q.exact(old["accepted_original_application_track_a_population_linux.tar.gz"],previous.LINUX_SHA,"previous Linux original",6871523))
    a={n:v for n,v in old_l.items() if n.startswith("effective/")}
    a["effective/"+recovery.OWNER_PATH]=recovery.scheduled_owner(a["effective/"+recovery.OWNER_PATH])
    if a!={n:v for n,v in l.items() if n.startswith("effective/")}:
        raise ValueError("only scheduled owner may change")
    for n in ("workload.json","accepted.config","resolved.config","initramfs.cpio","init.elf",
              "application_disabled.dtb","bl33.bin","bl33.elf"):
        if l[n]!=old_l[n]:raise ValueError("retained Linux artifact "+n)
    if {n:v for n,v in l.items() if n.startswith("upstream/")}!={n:v for n,v in old_l.items() if n.startswith("upstream/")}:
        raise ValueError("Linux vendor drift")
    if r["layout"]!=dict(json.loads(old_l["result.json"])["layout"],inter_frame_cond_resched=True,
                         uart_observation_ms=OBSERVATION_MS,host_backstop_seconds=recovery.HOST_BACKSTOP_SECONDS):
        raise ValueError("recovery timing layout")
    check_calls(l["owner_disassembly.txt"].decode())
    log=l["kernel_build.txt"].decode()
    if not log.endswith("exit=0\n") or not re.search(r"(?m)^\s*CC\s+drivers/misc/nps1_application/m08_application_static_owner\.o$",log) or not re.search(r"(?m)^\s*LD\s+vmlinux$",log):
        raise ValueError("native Linux compile/link")
    image=q.exact(l["linux_Image_padded.bin"],IMAGE_SHA,"recovery padded Image",6160384)
    if image!=l["Image"]+bytes(len(image)-len(l["Image"])):
        raise ValueError("Image padding")
    return l


def new_binding(l,old,bit):
    # Reuse the already corrected DT and all other measured payloads.
    if (l["initramfs.cpio"]!=old["payloads/initramfs.cpio"] or
        l["bl33.bin"]!=old["payloads/bl33_load0.bin"]):
        raise ValueError("unchanged initramfs/BL33 requirements")
    dt=q.exact(old["bound_linux.dtb"],DT_SHA,"retained corrected DT",46310)
    d={n:l[n] for n in ("linux_Image_padded.bin","initramfs.cpio","bl33.bin","bl33.elf","workload.json")}
    d["application_candidate.dtb"]=dt
    d["protected_fsbl.elf"]=old["payloads/fsbl.elf"]
    d["accepted_test3_pmufw.elf"]=old["payloads/pmufw.elf"]
    d["m08_application_workload.h"]=l["effective/drivers/misc/nps1_application/m08_application_workload.h"]
    if d["m08_application_workload.h"]!=old["m08_application_workload.h"]:
        raise ValueError("frozen workload")
    memory,reserved=linux.validate_dt(l["application_disabled.dtb"])
    plan=layout(l["Image"],dt,d["initramfs.cpio"])
    used={"kernel":(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
        "dt":plan["dt"],"initrd":plan["initrd"],"bl33":plan["bl33"]}
    validate_ranges(used,memory,reserved)
    if plan["kernel_entry"]!=0x02000000 or plan["image_size"]!=6160384:raise ValueError("Image layout")
    plan["dma_reserved"]=list(linux.WINDOW)
    outer={"bitstream":q.sha(bit),"pmu":q.sha(d["accepted_test3_pmufw.elf"]),"fsbl":q.sha(d["protected_fsbl.elf"])}
    hdr,binding,digest=native.prep.package_header(native.prep.fmt.Layout(32,8,True),
        {n:d[k] for n,k in native.PAYLOADS.items()},outer,q.sha(d["m08_application_workload.h"]))
    if digest!=BINDING_SHA:raise ValueError("scheduled recovery binding identity")
    expected=json.loads(old["binding/binding.json"])["binding"]
    for row in expected["boot"]:
        if row["name"]=="image":row["sha256"]=IMAGE_SHA
    if binding!=expected:raise ValueError("only Image binding may change")
    return d,hdr.encode(),binding,{"plan":plan,"used":used,"memory":memory,"reserved":reserved}


def check_linked(elf,binding):
    segs=native.load_segments(elf,0x1000,0,0x200000)
    if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,57344,5),(0xf000,126976,6)]:
        raise ValueError("BL31 LOAD geometry")
    boot=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4) for r in binding["boot"])
    desc=bytes.fromhex(BINDING_SHA)+struct.pack("<IIIIQQ",32,8,1,4608,0x7fe00000,0x100000)
    if len(boot)!=192 or segs[0][1].count(boot)!=1 or segs[0][1].count(desc)!=1:
        raise ValueError("actual linked boot/binding")
    return segs


def instruction_words(raw):
    words=re.findall(rb"(?m)^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+",raw)
    if len(words)!=10584 or len({a for a,_ in words})!=10584:
        raise ValueError("BL31 instruction list")
    return words


def derive(old,m,values):
    s=q.exact(old[q.RUNNER],prior.RUNNER_SHA,"accepted full1024 Tcl").decode("ascii")
    s=pack.once(s,previous.gate(),recovery.recovery_gate())
    s=pack.once(s,"# M08.5 distinct NPS1 Track A full1024 compact timed candidate, XSDB 2025.2.",
                  "# M08.5 distinct NPS1 Track A full1024 scheduled recovery, XSDB 2025.2.")
    rows=[]
    if set(values)!=set(pack.NAMES) or len(m["payloads"])!=8:raise ValueError("payload set")
    for a in m["payloads"]:
        n=a["name"];v=values[n]
        if a.get("address")!=pack.ADDR[n] or len(v)!=a["bytes"]:raise ValueError("transport geometry")
        if n not in ("bl31_load0.bin","linux_Image.bin") and q.sha(v)!=a["sha256"]:
            raise ValueError("unexpected payload change "+n)
        row=dict(a,sha256=q.sha(v))
        s=pack.once(s,"%s %d %s"%(n,a["bytes"],a["sha256"]),
                    "%s %d %s"%(n,row["bytes"],row["sha256"]))
        if "address" in row and (row["address"]%4 or len(v)%4):raise ValueError("transport alignment")
        rows.append(row)
    spans=sorted((a["address"],a["address"]+a["bytes"]) for a in rows if "address" in a)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("staging ranges")
    release="mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"
    if s.count(release)!=1 or s.index(release)>s.index("    nps1_wait $uart\n"):
        raise ValueError("single release boundary")
    return s.encode("ascii"),rows


def build(base,out,linux_path,cross):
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
        lr=linux_path.read_bytes()
        old,evidence=recovery.failure_evidence(base,rev)
        l=linux_records(lr,rev,old,evidence)
        q.write(receipt,"accepted_original_application_track_a_population_recovery_linux.tar.gz",lr)
        failure_path=find_archive(base,prior.ARCHIVE,recovery.FAILURE_SHA)
        failure_raw=q.exact(failure_path.read_bytes(),recovery.FAILURE_SHA,"original consumed timeout",recovery.FAILURE_BYTES)
        failed=q.records(failure_raw)
        old_raw=q.exact(failed["accepted_original_application_track_a_population_native.tar.gz"],prior.PACK_SHA,"prior accepted native package",prior.PACK_BYTES)
        q.write(receipt,"accepted_original_population_timeout.tar.gz",failure_raw)
        bit=old[q.BIT]
        d,hdr,binding,plan=new_binding(l,old,bit)
        q.write(receipt,"binding/m08_application_package.h",hdr)
        q.put_json(receipt,"binding/binding.json",{"binding":binding,"binding_sha256":BINDING_SHA})
        q.put_json(receipt,"boot_layout.json",plan)
        q.write(receipt,"workload.json",d["workload.json"])
        q.write(receipt,"m08_application_workload.h",d["m08_application_workload.h"])
        q.write(receipt,"accepted_original_application_track_a_population_native.tar.gz",old_raw)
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
        segs=check_linked(elf,binding)
        if segs[1][1]!=old["payloads/bl31_load1.bin"]:raise ValueError("BL31 RW changed")
        count=native.old.code_words(elf,(receipt/"bl31_disassembly.txt").read_bytes())
        if count!=10584:raise ValueError("linked code word count changed; review")
        if instruction_words((receipt/"bl31_disassembly.txt").read_bytes())!=instruction_words(old["bl31_disassembly.txt"]):raise ValueError("BL31 instruction changes")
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
        manifest={"profile":"NPS1_TRACK_A_FULL1024_SCHEDULED_RECOVERY_OFFLINE_ONLY","owner_revision":rev,
            "failed_original_sha256":recovery.FAILURE_SHA,"failed_guard_sha256":recovery.FAILURE_GUARD_SHA,"prior_native_sha256":prior.PACK_SHA,"linux_sha256":LINUX_SHA,
            "binding_sha256":BINDING_SHA,"bl31_sha256":q.sha(elf),"bitstream_sha256":q.sha(bit),
            "runner_sha256":q.sha(runner),"original_runner_sha256":prior.RUNNER_SHA,
            "payloads":rows,"debugger_staging_bytes":DDR_BYTES,"dt_bound_bytes":46310,
            "dt_bound_sha256":DT_SHA,"capture_bytes":pop.CAPTURE_BYTES,
            "frames":1024,"commands":27648,"contains_conditional_arm":True,
            "hardware_trace":True,"capture_trace":False,"clock":pop.CLOCK,"uart_observation_ms":OBSERVATION_MS,
            "host_backstop_seconds":recovery.HOST_BACKSTOP_SECONDS,"inter_frame_cond_resched":True,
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
        q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_population_recovery_native_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh population native evidence directory required")
    lp=find_archive(base,recovery.ARCHIVE,LINUX_SHA)
    return build(base,out,lp,a.cross)


if __name__=="__main__":raise SystemExit(main())
