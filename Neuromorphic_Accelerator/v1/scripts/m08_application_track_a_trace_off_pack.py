#!/usr/bin/env python3
"""Build only BL31 and prepare exact trace-off native package for offline review.
No board access, guard consumption, physical launch, reroute, or Linux rebuild.
"""
import argparse
import contextlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import tempfile

import m08_application_track_a_trace_off_export as ex
from m08_m085_boot_integration_review import find_archive, layout, validate_ranges

q=ex.q
prior=ex.prior
old=prior.native
native=old.native
pack=old.pack
ROOT=q.ROOT
SELF="scripts/m08_application_track_a_trace_off_pack.py"
TEST="tests/test_m08_application_track_a_trace_off_pack.py"
OWNER="cb16c2679c1f52851b6ab8f88cdd440a4e93a4ba"
EXPORT_SHA="0ded061d6a82367a39700f92e73f3281c079f620bb22c2074de722fa69eb576f"
EXPORT_BYTES=2147037
BIT_SHA="ed53ec5e7c137799ae1d17c2af035519e8661cc5d79bd0c079ad94e40e5b3b6c"
XSA_SHA="6529e818f8ca6a905c61d1f55870ec77bd2d83729398fc9299e50398b6f31cba"
BINDING_SHA="f91ff10dcb4d566bad42882f8884cf27347ad143ea0476ee5bdf18083b53d8f0"
ARCHIVE="original_track_a_trace_off_pack.tar.gz"
PASS="M08_TRACK_A_TRACE_OFF_NATIVE_PACKAGE_REVIEW_ONLY"
INPUTS=tuple(dict.fromkeys((*old.INPUTS,*ex.INPUTS,prior.SELF,prior.TEST,
                            SELF,TEST)))


def verify_export(raw,rd,ld,old_route,baseline,rev):
    d=q.records(q.exact(raw,EXPORT_SHA,"accepted trace-off export",EXPORT_BYTES))
    if len(d)!=35 or d["owner_revision.txt"].decode().strip()!=OWNER:
        raise ValueError("export receipt revision/ledger")
    if {n[7:] for n in d if n.startswith("inputs/")}!=set(ex.INPUTS):
        raise ValueError("export source set")
    for n in ex.INPUTS:
        if d["inputs/"+n]!=q.git_bytes(OWNER,n) or d["inputs/"+n]!=q.git_bytes(rev,n) or d["inputs/"+n]!=(ROOT/n).read_bytes():
            raise ValueError("export source drift "+n)
    r=json.loads(d["result.json"])
    if r["status"]!=ex.PASS or r["binding_prepared"] is not True or any(r.get(k) is not False for k in
        ("physical_release","boot_authorized","arm_authorized","board_access","reroute",
         "bl31_built","fsbl_rebuilt","pmu_rebuilt")):
        raise ValueError("export scope")
    if json.loads(d["accepted_inputs.json"])!={"route_sha256":ex.ROUTE_SHA,"linux_sha256":ex.LINUX_SHA,
        "checkpoint_sha256":ex.DCP_SHA,"prior_native_sha256":prior.PACK_SHA}:
        raise ValueError("export provenance")
    if json.loads(d["hardware_compatibility.json"])!=ex.compatible_hardware(rd,old_route):
        raise ValueError("hardware compatibility receipt")
    if d["trace_off_export.tcl"]!=ex.export_tcl((ROOT/ex.ex.TCL).read_bytes()):
        raise ValueError("export Tcl delta")
    bit=q.exact(d["nps1_application.bit"],BIT_SHA,"trace-off bit",7797842)
    xsa=q.exact(d["nps1_application.xsa"],XSA_SHA,"trace-off XSA",1461409)
    if r["bitstream"]!={"bytes":len(bit),"sha256":BIT_SHA,"header":ex.ex.parse_bit(bit)}:
        raise ValueError("bit receipt")
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/"native.xsa";p.write_bytes(xsa)
        ident=ex.ex.inspect_xsa(p,bit,rd)
        with ex.zipfile.ZipFile(p) as z:
            for name,digest in ex.boot.PS_INIT.items():
                q.exact(z.read(name),digest,"export PS init "+name)
    if r["xsa"]!={"bytes":len(xsa),"sha256":XSA_SHA,**ident}:
        raise ValueError("XSA receipt")
    log=d["vivado_stdout.txt"].decode(errors="replace")
    if not log.endswith("exit=0\n") or log.splitlines().count("M08_NPS1_EXACT_EXPORT_COMPLETE")!=1 or "Bitgen Completed Successfully." not in log or "Successfully created Hardware Platform:" not in log:
        raise ValueError("native export log")
    if d["export_checks.txt"]!=b"max=1.597\nmin=0.018\nfan=GND_OBUF_A12\nphysical_release=NO\n":
        raise ValueError("export route checks")
    header,binding=ex.binding_inputs(ld,baseline,bit)
    if (binding["binding_sha256"]!=BINDING_SHA or r["binding_sha256"]!=BINDING_SHA or
        header!=d["binding/m08_application_package.h"] or binding!=json.loads(d["binding/binding.json"])):
        raise ValueError("trace-off binding regeneration")
    for n in ("workload.json","m08_application_workload.h"):
        if d[n]!=ld["candidate/"+n]:
            raise ValueError("bound workload mismatch")
    return d,binding["binding"]


def descriptor(binding,digest):
    if (binding["hidden"],binding["lanes"],binding["trace"],binding["window"],binding["base"],binding["reservation"])!=(32,8,0,4608,0x7fe00000,0x100000):
        raise ValueError("live descriptor geometry")
    if q.sha(json.dumps(binding,sort_keys=True,separators=(",",":")).encode())!=digest:
        raise ValueError("binding digest")
    if binding.get("physical_authorized") is not False:
        raise ValueError("binding scope")
    return bytes.fromhex(digest)+struct.pack("<IIIIQQ",32,8,0,4608,0x7fe00000,0x100000)


def linked(elf,binding):
    desc=descriptor(binding,BINDING_SHA)
    segs=native.load_segments(elf,0x1000,0,0x200000)
    if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,57344,5),(0xf000,126976,6)]:
        raise ValueError("BL31 LOAD geometry; preserve for review")
    boot=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4)
                  for r in binding["boot"])
    if len(boot)!=192 or segs[0][1].count(boot)!=1 or segs[0][1].count(desc)!=1:
        raise ValueError("actual linked boot/live binding")
    stale=bytes.fromhex(old.BINDING_SHA)+struct.pack("<IIIIQQ",32,8,1,4608,0x7fe00000,0x100000)
    if stale in segs[0][1]:
        raise ValueError("stale trace-on descriptor")
    return segs


def machine_delta(elf,listing,baseline):
    # A changed compile-time trace constant may legitimately change instructions.
    # Record actual word differences; independent review is mandatory before release.
    def words(raw):
        pairs=re.findall(rb"(?m)^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+",raw)
        vals={int(a,16):w.decode() for a,w in pairs}
        if not vals or len(vals)!=len(pairs):
            raise ValueError("empty/duplicate instruction listing")
        return vals
    before=words(baseline["bl31_disassembly.txt"])
    after=words(listing)
    if native.old.code_words(baseline["bl31.elf"],baseline["bl31_disassembly.txt"])!=len(before) or native.old.code_words(elf,listing)!=len(after):
        raise ValueError("instruction listing/ELF mismatch")
    delta=[{"address":hex(a),"before":before.get(a),"after":after.get(a)}
           for a in sorted(set(before)|set(after)) if before.get(a)!=after.get(a)]
    return {"old_words":len(before),"new_words":len(after),"changed_words":len(delta),
            "differences":delta,"independent_review_required":True}


def derive(baseline,values,bit):
    s=q.exact(baseline[q.RUNNER],prior.RUNNER_SHA,"accepted scheduled loader").decode("ascii")
    m=json.loads(baseline["manifest.json"])
    old_bit=q.exact(baseline[q.BIT],ex.boot.BIT_SHA,"old bit",7797842)
    q.exact(bit,BIT_SHA,"live bit",7797842)
    s=pack.once(s,"m085_check_file $bit %d %s"%(len(old_bit),q.sha(old_bit)),
                 "m085_check_file $bit %d %s"%(len(bit),q.sha(bit)))
    s=pack.once(s,"# M08.5 distinct NPS1 Track A full1024 scheduled recovery, XSDB 2025.2.",
                  "# M08.5 distinct NPS1 Track A full1024 trace-off, XSDB 2025.2.")
    if set(values)!=set(pack.NAMES) or len(m["payloads"])!=8 or {a["name"] for a in m["payloads"]}!=set(values):
        raise ValueError("transport set")
    rows=[]
    for a in m["payloads"]:
        n=a["name"];v=values[n]
        if a.get("address")!=pack.ADDR[n] or len(v)!=a["bytes"]:
            raise ValueError("transport extent "+n)
        if n not in ("bl31_load0.bin","linux_Image.bin") and q.sha(v)!=a["sha256"]:
            raise ValueError("retained transport change "+n)
        if "address" in a and (a["address"]%4 or len(v)%4):
            raise ValueError("transport alignment")
        row=dict(a,sha256=q.sha(v))
        s=pack.once(s,"%s %d %s"%(n,a["bytes"],a["sha256"]),
                    "%s %d %s"%(n,row["bytes"],row["sha256"]))
        rows.append(row)
    spans=sorted((a["address"],a["address"]+a["bytes"]) for a in rows if "address" in a)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=old.DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("staging bounds")
    release="mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"
    if s.count(release)!=1 or s.index(release)>s.index("    nps1_wait $uart\n"):
        raise ValueError("single release boundary")
    if q.sha(old_bit) in s or old.recovery.recovery_gate() not in s:
        raise ValueError("old bit or changed UART gate")
    return s.encode("ascii"),rows


def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"boot_authorized":False,
            "arm_authorized":False,"board_access":False,"bl31_built":False,
            "fsbl_rebuilt":False,"pmu_rebuilt":False,"bitstream_created":False,
            "linux_rebuilt":False,"loader_created":False,"xsdb_smoke_pass":False}
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for n in INPUTS:
            v=ex.n.checked_source(n,rev)
            if n not in (SELF,TEST) and v!=q.git_bytes(OWNER,n):
                raise ValueError("dependency drift "+n)
            q.write(receipt,"inputs/"+n,v)
        def archive(name,digest):
            return find_archive(base,name,digest).read_bytes()
        route_raw=archive(ex.ROUTE_ARCHIVE,ex.ROUTE_SHA)
        linux_raw=archive(ex.LINUX_ARCHIVE,ex.LINUX_SHA)
        rd,ld=ex.verify_receipts(route_raw,linux_raw,rev)
        old_route=q.records(q.exact(archive("original_application_native_route.tar.gz",ex.ex.ROUTE_SHA),
                                    ex.ex.ROUTE_SHA,"old route",538095))
        baseline_raw=q.exact(archive(old.ARCHIVE,prior.PACK_SHA),prior.PACK_SHA,"accepted native pack",prior.PACK_BYTES)
        baseline=q.records(baseline_raw)
        if len(baseline)!=173 or baseline["owner_revision.txt"].decode().strip()!=prior.OWNER:
            raise ValueError("baseline native identity")
        export_raw=archive(ex.ARCHIVE,EXPORT_SHA)
        d,binding=verify_export(export_raw,rd,ld,old_route,baseline,rev)
        q.put_json(receipt,"accepted_inputs.json",{"export_sha256":EXPORT_SHA,
            "route_sha256":ex.ROUTE_SHA,"linux_sha256":ex.LINUX_SHA,"prior_native_sha256":prior.PACK_SHA})
        for n in ("binding/m08_application_package.h","binding/binding.json","workload.json","m08_application_workload.h"):
            q.write(receipt,n,d[n])
        # Preserve exact new export in the native receipt; large unchanged old original stays on owner's PC.
        q.write(receipt,"accepted_"+ex.ARCHIVE,export_raw)
        bit=d["nps1_application.bit"]
        data={"linux_Image_padded.bin":ld["linux_Image_padded.bin"],
            "initramfs.cpio":ld["retained/initramfs.cpio"],"bl33.bin":ld["retained/bl33.bin"],
            "bl33.elf":ld["retained/bl33.elf"],"application_candidate.dtb":baseline["bound_linux.dtb"],
            "protected_fsbl.elf":baseline["payloads/fsbl.elf"],
            "accepted_test3_pmufw.elf":baseline["payloads/pmufw.elf"]}
        memory,reserved=ex.n.recovery.validate_dt(ld["retained/application_disabled.dtb"])
        plan=layout(ld["Image"],data["application_candidate.dtb"],data["initramfs.cpio"])
        used={"kernel":(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),
              "dt":plan["dt"],"initrd":plan["initrd"],"bl33":plan["bl33"]}
        validate_ranges(used,memory,reserved)
        if plan["kernel_entry"]!=0x02000000 or plan["image_size"]!=6160384:
            raise ValueError("boot layout")
        plan["dma_reserved"]=list(old.linux.WINDOW)
        q.put_json(receipt,"boot_layout.json",{"plan":plan,"used":used,"memory":memory,"reserved":reserved})
        for tool in ("git","make",cross+"gcc",cross+"readelf",cross+"objdump","tclsh","xsdb"):
            if not shutil.which(tool):
                raise ValueError("missing native tool "+tool)
        if str(Path(shutil.which("xsdb")).resolve())!=old.physical.XSDB_PATH:
            raise ValueError("source reviewed Vivado 2025.2 XSDB")
        source,_=native.fs.prior.accepted_tfa(base,receipt)
        src=out/"tfa";tfa=native.tfa
        tfa.command(["git","clone","--no-hardlinks","--no-checkout",source,src],out,receipt/"clone.txt")
        tfa.command(["git","checkout","--detach",tfa.REV],src,receipt/"checkout.txt")
        pins={**tfa.PINS,**native.fs.prior.EXTRA_PINS,native.fs.prior.PLATFORM:native.stage.PLATFORM_PIN}
        upstream=native.stage.check_checkout(src,tfa.REV,pins)
        if upstream!={n[9:]:v for n,v in baseline.items() if n.startswith("upstream/")}:
            raise ValueError("vendor source drift")
        for n,v in upstream.items():
            q.write(receipt,"upstream/"+n,v)
        files,meta=native.stage.tfa_overlay(receipt/"binding",upstream)
        previous={n[10:]:v for n,v in baseline.items() if n.startswith("effective/")}
        if set(files)!=set(previous) or {n for n,v in files.items() if v!=previous[n]}!={native.PKG+"/m08_application_package.h"}:
            raise ValueError("only binding header may change")
        for n,v in files.items():
            q.write(receipt,"effective/"+n,v)
            target=src/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(v)
        q.put_json(receipt,"overlay.json",meta)
        env=dict(os.environ)
        for k in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES"):
            env.pop(k,None)
        tfa.command([cross+"gcc","--version"],out,receipt/"compiler.txt")
        tfa.command(["make","-j2","PLAT=zynqmp","DEBUG=1","SPD=none","ZYNQMP_WDT_RESTART=0",
            "ZYNQMP_CONSOLE=cadence1","CONSOLE_RUNTIME=cadence1","CUSTOM_PKG_PATH="+native.PKG,
            "CROSS_COMPILE="+cross,"bl31"],src,receipt/"build.txt",env)
        builddir=src/"build/zynqmp/debug/bl31"
        for n in ("bl31.elf","bl31.map"):
            q.write(receipt,n,(builddir/n).read_bytes())
        elf=(receipt/"bl31.elf").read_bytes()
        result.update(bl31_built=True,bl31_sha256=q.sha(elf),bl31_bytes=len(elf))
        if not native.build_log_ok((receipt/"build.txt").read_text()) or any((src/n).read_bytes()!=v for n,v in files.items()):
            raise ValueError("native compile/link or source drift")
        tfa.command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
        tfa.command([cross+"objdump","-d",receipt/"bl31.elf"],out,receipt/"bl31_disassembly.txt")
        segs=linked(elf,binding)
        if segs[1][1]!=baseline["payloads/bl31_load1.bin"]:
            raise ValueError("BL31 RW changed; preserve build for review")
        delta=machine_delta(elf,(receipt/"bl31_disassembly.txt").read_bytes(),baseline)
        q.put_json(receipt,"instruction_delta.json",delta)
        # Compare actual executable bytes, including non-instruction data.
        rx=baseline["payloads/bl31_load0.bin"]
        q.put_json(receipt,"rx_delta.json",{"bytes":len(rx),"changed_bytes":sum(a!=b for a,b in zip(rx,segs[0][1])),
            "old_sha256":q.sha(rx),"new_sha256":q.sha(segs[0][1])})
        vals,inventory=native.inventory(data,bit,binding,elf)
        inventory["binding_sha256"]=BINDING_SHA
        q.put_json(receipt,"payload_inventory.json",inventory)
        values={n:vals[k] for n,k in pack.NAMES.items()}
        values["linux.dtb"]=q.exact(values["linux.dtb"]+b"\0\0",old.PADDED_DT_SHA,"aligned bound DT",46312)
        runner,rows=derive(baseline,values,bit)
        q.write(receipt,"original_"+q.RUNNER,baseline[q.RUNNER])
        q.write(receipt,q.RUNNER,runner);q.syntax_check(runner,receipt)
        q.write(receipt,"bound_linux.dtb",data["application_candidate.dtb"])
        q.write(receipt,q.BIT,bit)
        for n,v in values.items():
            q.write(receipt,"payloads/"+n,v)
        manifest={"profile":"NPS1_TRACK_A_FULL1024_TRACE_OFF_OFFLINE_ONLY","owner_revision":rev,
            "export_sha256":EXPORT_SHA,"route_sha256":ex.ROUTE_SHA,"linux_sha256":ex.LINUX_SHA,
            "prior_native_sha256":prior.PACK_SHA,"binding_sha256":BINDING_SHA,
            "bl31_sha256":q.sha(elf),"bitstream_sha256":BIT_SHA,"runner_sha256":q.sha(runner),
            "original_runner_sha256":prior.RUNNER_SHA,"payloads":rows,
            "debugger_staging_bytes":old.DDR_BYTES,"dt_bound_bytes":46310,"dt_bound_sha256":old.DT_SHA,
            "capture_bytes":old.pop.CAPTURE_BYTES,"frames":1024,"commands":27648,
            "contains_conditional_arm":True,"hardware_trace":False,"capture_trace":False,
            "clock":old.pop.CLOCK,"uart_observation_ms":old.OBSERVATION_MS,
            "host_backstop_seconds":old.recovery.HOST_BACKSTOP_SECONDS,"inter_frame_cond_resched":True,
            "physical_release":False,"boot_authorized":False,"arm_authorized":False}
        q.put_json(receipt,"manifest.json",manifest)
        result.update(loader_created=True,linked_instruction_words=delta["new_words"],
            changed_instruction_words=delta["changed_words"],binding_sha256=BINDING_SHA,
            runner_sha256=q.sha(runner),manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()))
        with (receipt/"xsdb_smoke.log").open("x") as log,contextlib.redirect_stdout(log):
            if old.physical.host.check_xsdb()!=0:
                raise ValueError("offline terminal smoke")
        result.update(status=PASS,xsdb_smoke_pass=True)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        for n in ("bl31.elf","bl31.map"):
            p=out/"tfa/build/zynqmp/debug/bl31"/n
            if p.is_file() and not (receipt/n).exists():
                q.write(receipt,n,p.read_bytes())
        q.put_json(receipt,"result.json",result)
        q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_trace_off_pack_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh trace-off package evidence directory required")
    return build(base,out,a.cross)


if __name__=="__main__":
    raise SystemExit(main())
