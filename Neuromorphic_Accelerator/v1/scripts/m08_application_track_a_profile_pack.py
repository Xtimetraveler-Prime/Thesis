#!/usr/bin/env python3
"""Build only BL31 for the exact independently reviewed native timing profile.
Offline package only: no board access, guard consumption or physical release.
"""
import argparse
import contextlib
import copy
import json
import os
from pathlib import Path
import re
import shutil
import struct
import tempfile

import m08_application_track_a_profile_native as pn
import m08_application_track_a_trace_off_pack as previous
from m08_m085_boot_integration_review import find_archive,layout,validate_ranges

q=pn.q
ROOT=q.ROOT
live=pn.live
old=live.native
native=previous.native
pack=previous.pack
SELF="scripts/m08_application_track_a_profile_pack.py"
TEST="tests/test_m08_application_track_a_profile_pack.py"
OWNER="d48ada5f504b4dcc1927c4135cbcd2bade03f470"
NATIVE_SHA="ba0706f9859c37d9cfe144d9ac960ceaaf4004889ffb4f54aaf63781bc7e23cf"
NATIVE_BYTES=7433884
IMAGE_SHA="df0b46cdf69cdf3bb543ed45e7f814d9a8a17b9bd5d40d4478b6c85a3619def4"
IMAGE_BYTES=6356992
INITRD_SHA="0085951b04f44756025d44335cb21bb64412ff3561bbd27e5438915c34f31e55"
BIT_SHA=previous.BIT_SHA
BINDING_SHA="c4d5885dfc4410479abcfa27925d3518e30c748556a016aa64e52868c7eb58e1"
DDR_BYTES=old.DDR_BYTES+IMAGE_BYTES-6160384
ARCHIVE="original_track_a_profile_pack.tar.gz"
PASS="M08_TRACK_A_PROFILE_NATIVE_PACKAGE_REVIEW_ONLY"
machine_delta=previous.machine_delta


def verify_native(raw,baseline,values,rev,receipt):
    d=q.records(q.exact(raw,NATIVE_SHA,"reviewed profile native original",NATIVE_BYTES))
    if len(d)!=187 or d["owner_revision.txt"].decode().strip()!=OWNER:
        raise ValueError("profile receipt revision/ledger")
    sources={n[7:]:v for n,v in d.items() if n.startswith("inputs/")}
    if len(sources)!=126:
        raise ValueError("profile source set")
    for n,v in sources.items():
        if v!=q.git_bytes(OWNER,n) or v!=q.git_bytes(rev,n) or v!=(ROOT/n).read_bytes():
            raise ValueError("profile source drift "+n)
    r=json.loads(d["result.json"])
    if (r["status"]!=pn.PASS or r["binding_sha256"]!=BINDING_SHA or
        r["capture_bytes"]!=pn.CAPTURE_BYTES or r["retained_layout"] is not False or
        any(r.get(k) is not True for k in ("linux_built","binding_prepared")) or
        any(r.get(k) is not False for k in ("physical_authorized","board_access","vivado_run",
            "bitstream_created","bl31_built","fsbl_rebuilt","pmu_rebuilt","loader_created","owner_enabled","dt_enabled"))):
        raise ValueError("profile native result")
    if d["accepted.config"]!=d["resolved.config"]:
        raise ValueError("native config mismatch")
    q.exact(d["resolved.config"],"723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595","accepted Linux config")
    for name in ("kernel_build.txt","init_compile.txt","image_replay.txt","config.txt"):
        if not d[name].endswith(b"exit=0\n"):
            raise ValueError("native compile/link evidence "+name)
    pn.check_owner(d["owner_disassembly.txt"].decode(),d["owner_readelf.txt"].decode(),d["vmlinux_readelf.txt"].decode())
    pn.check_pid1(d["init.elf"],d["init_readelf.txt"].decode())
    if pn.recovery.console.cpio(d["init.elf"])!=d["initramfs.cpio"]:
        raise ValueError("PID1 cpio replay")
    q.exact(d["initramfs.cpio"],INITRD_SHA,"reviewed profile initramfs",3332)
    q.exact(d["linux_Image_padded.bin"],IMAGE_SHA,"reviewed profile Image",IMAGE_BYTES)
    if d["linux_Image_padded.bin"]!=d["Image"]+bytes(IMAGE_BYTES-len(d["Image"])):
        raise ValueError("profile Image padding")
    if d["bound_linux.dtb"]!=baseline["bound_linux.dtb"] or \
       d["retained/bl33.bin"]!=values["bl33_load0.bin"]:
        raise ValueError("retained DT/BL33 drift")
    if json.loads(d["uart_envelope.json"])!=pn.envelope() or \
       d["future_uart_gate.tcl"]!=pn.uart_gate(pn.recovery.recovery_gate()).encode("ascii"):
        raise ValueError("profile UART envelope")
    files={n[10:]:v for n,v in d.items() if n.startswith("candidate/")}
    manifest=json.loads(d["source_manifest.json"])
    if {n:q.sha(v) for n,v in files.items()}!=manifest["candidate_sha256"]:
        raise ValueError("profile candidate identity")
    for n in (pn.profile.OWNER,pn.profile.RUNTIME,pn.profile.ACCOUNT):
        if d["effective/"+str(Path(pn.OWNER).with_name(Path(n).name))]!=files[n]:
            raise ValueError("native overlay identity "+n)
    if files[pn.old.HEADER]!=baseline["m08_application_workload.h"]:
        raise ValueError("retained workload identity")
    # Replay the complete binding from the exact new executable bytes and old package.
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        for n in ("Image","linux_Image_padded.bin","initramfs.cpio","retained/application_disabled.dtb","retained/bl33.bin"):
            q.write(p,n,d[n])
        if pn.binding_inputs(p,baseline,values,files)!=BINDING_SHA:
            raise ValueError("profile binding digest")
        for n in ("binding/binding.json","binding/m08_application_package.h","binding/layout.json","bound_linux.dtb"):
            if (p/n).read_bytes()!=d[n]:
                raise ValueError("binding replay "+n)
    for n,v in sources.items():
        q.write(receipt,"inputs/"+n,v)
    for n in (SELF,TEST):
        q.write(receipt,"inputs/"+n,pn.old.checked_source(n,rev))
    return d,json.loads(d["binding/binding.json"])["binding"]


def boot_table(binding):
    return b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4)
                  for r in binding["boot"])


def linked(elf,binding):
    desc=previous.descriptor(binding,BINDING_SHA)
    segs=native.load_segments(elf,0x1000,0,0x200000)
    if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,57344,5),(0xf000,126976,6)]:
        raise ValueError("BL31 LOAD geometry; preserve build for review")
    boot=boot_table(binding)
    if len(boot)!=192 or segs[0][1].count(boot)!=1 or segs[0][1].count(desc)!=1:
        raise ValueError("actual linked boot/profile binding")
    if any(bytes.fromhex(x) in segs[0][1] for x in (old.BINDING_SHA,previous.BINDING_SHA)):
        raise ValueError("stale prior descriptor")
    return segs


def rx_review(before,after,binding):
    """Only exact old/new descriptor and boot table plus same-size build timestamp."""
    if len(before)!=57344 or len(after)!=57344:
        raise ValueError("RX extent")
    expected=copy.deepcopy(binding)
    for row in expected["boot"]:
        if row["name"]=="image":
            row.update(bytes=6160384,sha256=pn.ex.IMAGE_SHA)
        elif row["name"]=="initrd":
            row["sha256"]=old.previous.INITRD_SHA
    pairs=((previous.descriptor(expected,previous.BINDING_SHA),previous.descriptor(binding,BINDING_SHA)),
           (boot_table(expected),boot_table(binding)))
    normalized=before
    for a,b in pairs:
        if len(a)!=len(b) or normalized.count(a)!=1 or after.count(b)!=1:
            raise ValueError("unique complete binding object")
        normalized=normalized.replace(a,b,1)
    pat=rb"Built : [0-9]{2}:[0-9]{2}:[0-9]{2}, [A-Z][a-z]{2} [ 0-9][0-9] [0-9]{4}"
    a=list(re.finditer(pat,normalized));b=list(re.finditer(pat,after))
    if len(a)!=1 or len(b)!=1 or a[0].span()!=b[0].span():
        raise ValueError("build timestamp extent")
    start,end=a[0].span()
    normalized=normalized[:start]+b[0].group()+normalized[end:]
    return {"bytes":len(before),"changed_bytes":sum(x!=y for x,y in zip(before,after)),
        "unexpected_bytes":sum(x!=y for x,y in zip(normalized,after)),
        "old_sha256":q.sha(before),"new_sha256":q.sha(after),
        "old_build_timestamp":a[0].group().decode(),"new_build_timestamp":b[0].group().decode()}


def derive(baseline,values,bit,gate):
    s=q.exact(baseline[q.RUNNER],live.RUNNER_SHA,"accepted trace-off loader").decode("ascii")
    m=json.loads(baseline["manifest.json"])
    q.exact(bit,BIT_SHA,"retained trace-off bit",7797842)
    if bit!=baseline[q.BIT] or gate!=pn.uart_gate(pn.recovery.recovery_gate()).encode("ascii"):
        raise ValueError("bit or UART gate identity")
    s=pack.once(s,pn.recovery.recovery_gate(),gate.decode("ascii"))
    s=pack.once(s,"# M08.5 distinct NPS1 Track A full1024 trace-off, XSDB 2025.2.",
                  "# M08.5 distinct NPS1 Track A full1024 exclusive profile, XSDB 2025.2.")
    if set(values)!=set(pack.NAMES) or len(m["payloads"])!=8 or {a["name"] for a in m["payloads"]}!=set(values):
        raise ValueError("transport set")
    rows=[]
    for a in m["payloads"]:
        n=a["name"];v=values[n]
        want=IMAGE_BYTES if n=="linux_Image.bin" else a["bytes"]
        if a.get("address")!=pack.ADDR[n] or len(v)!=want:
            raise ValueError("transport extent "+n)
        if n=="linux_Image.bin":
            q.exact(v,IMAGE_SHA,"reviewed profile Image")
        elif n=="initramfs.cpio":
            q.exact(v,INITRD_SHA,"reviewed profile initramfs")
        elif n!="bl31_load0.bin" and q.sha(v)!=a["sha256"]:
            raise ValueError("retained transport change "+n)
        if "address" in a and (a["address"]%4 or len(v)%4):
            raise ValueError("transport alignment")
        row=dict(a,bytes=len(v),sha256=q.sha(v))
        s=pack.once(s,"%s %d %s"%(n,a["bytes"],a["sha256"]),
                    "%s %d %s"%(n,row["bytes"],row["sha256"]))
        rows.append(row)
    spans=sorted((a["address"],a["address"]+a["bytes"]) for a in rows if "address" in a)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("staging bounds")
    release="mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"
    if s.count(release)!=1 or s.index(release)>s.index("    nps1_wait $uart\n"):
        raise ValueError("single release boundary")
    if pn.recovery.recovery_gate() in s or gate.decode("ascii") not in s:
        raise ValueError("old or changed UART gate")
    return s.encode("ascii"),rows


def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"boot_authorized":False,
            "arm_authorized":False,"board_access":False,"bl31_built":False,
            "fsbl_rebuilt":False,"pmu_rebuilt":False,"bitstream_created":False,
            "linux_rebuilt":False,"loader_created":False,"xsdb_smoke_pass":False}
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        trace_on=live.baseline_bytes(base)
        control=pn.control.physical_control(find_archive(base,live.ARCHIVE,pn.control.opt.BASELINE_PHYSICAL_SHA).read_bytes())
        baseline,_,prior_values,_=live.validate(control["accepted_original_track_a_trace_off_pack.tar.gz"],rev,trace_on)
        live.prior_guard(base,trace_on)
        if (base/live.ATTEMPT).read_bytes()!=control["attempt.json"]:
            raise ValueError("preserve consumed trace-off guard")
        q.exact((base/pn.packed.ATTEMPT).read_bytes(),pn.PACKED_GUARD_SHA,"preserve packed guard")
        raw=find_archive(base,pn.ARCHIVE,NATIVE_SHA).read_bytes()
        d,binding=verify_native(raw,baseline,prior_values,rev,receipt)
        q.put_json(receipt,"accepted_inputs.json",{"profile_native_sha256":NATIVE_SHA,
            "prior_native_sha256":live.PACK_SHA,"trace_off_physical_sha256":pn.control.opt.BASELINE_PHYSICAL_SHA,
            "trace_off_guard_sha256":pn.control.GUARD_SHA,"packed_guard_sha256":pn.PACKED_GUARD_SHA})
        q.write(receipt,"accepted_"+pn.ARCHIVE,raw)
        for n in ("binding/m08_application_package.h","binding/binding.json","future_uart_gate.tcl","uart_envelope.json"):
            q.write(receipt,n,d[n])
        for n in ("workload.json","m08_application_workload.h"):
            q.write(receipt,n,d["candidate/"+n])
        bit=baseline[q.BIT]
        data={"linux_Image_padded.bin":d["linux_Image_padded.bin"],
            "initramfs.cpio":d["initramfs.cpio"],"bl33.bin":d["retained/bl33.bin"],
            "bl33.elf":d["retained/bl33.elf"],"application_candidate.dtb":d["bound_linux.dtb"],
            "protected_fsbl.elf":prior_values["fsbl.elf"],"accepted_test3_pmufw.elf":prior_values["pmufw.elf"]}
        memory,reserved=pn.recovery.validate_dt(d["retained/application_disabled.dtb"])
        plan=layout(d["Image"],data["application_candidate.dtb"],data["initramfs.cpio"])
        used=pn.spans(plan);validate_ranges(used,memory,reserved)
        if plan["kernel_entry"]!=0x02000000 or plan["image_size"]!=IMAGE_BYTES:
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
        review=rx_review(rx,segs[0][1],binding)
        q.put_json(receipt,"rx_delta.json",review)
        if delta["old_words"]!=10583 or delta["new_words"]!=10583 or delta["changed_words"]!=0 or review["unexpected_bytes"]:
            raise ValueError("BL31 exceeds binding table/build timestamp delta; preserve build for review")
        vals,inventory=native.inventory(data,bit,binding,elf)
        inventory["binding_sha256"]=BINDING_SHA
        q.put_json(receipt,"payload_inventory.json",inventory)
        values={n:vals[k] for n,k in pack.NAMES.items()}
        values["linux.dtb"]=q.exact(values["linux.dtb"]+b"\0\0",old.PADDED_DT_SHA,"aligned bound DT",46312)
        runner,rows=derive(baseline,values,bit,d["future_uart_gate.tcl"])
        q.write(receipt,"original_"+q.RUNNER,baseline[q.RUNNER])
        q.write(receipt,q.RUNNER,runner);q.syntax_check(runner,receipt)
        q.write(receipt,"bound_linux.dtb",data["application_candidate.dtb"])
        q.write(receipt,q.BIT,bit)
        for n,v in values.items():
            q.write(receipt,"payloads/"+n,v)
        manifest={"profile":"NPS1_TRACK_A_FULL1024_EXCLUSIVE_PROFILE_OFFLINE_ONLY","owner_revision":rev,
            "profile_native_sha256":NATIVE_SHA,"route_sha256":pn.ex.ROUTE_SHA,
            "prior_native_sha256":live.PACK_SHA,"binding_sha256":BINDING_SHA,
            "bl31_sha256":q.sha(elf),"bitstream_sha256":BIT_SHA,"runner_sha256":q.sha(runner),
            "original_runner_sha256":live.RUNNER_SHA,"payloads":rows,
            "debugger_staging_bytes":DDR_BYTES,"dt_bound_bytes":46310,"dt_bound_sha256":old.DT_SHA,
            "capture_bytes":pn.CAPTURE_BYTES,"frames":1024,"commands":27648,
            "contains_conditional_arm":True,"hardware_trace":False,"capture_trace":False,
            "frame_bytes":pn.profile.FRAME_BYTES,"buckets":list(pn.profile.BUCKETS),
            "profile_calibration_pairs":pn.profile.CAL_PAIRS,
            "reads_per_frame":329,"writes_per_frame":162,"axi_bytes_per_frame":125696,
            "clock":old.pop.CLOCK,"uart_observation_ms":pn.OBSERVATION_MS,
            "host_backstop_seconds":pn.HOST_BACKSTOP_SECONDS,"uart_limit":pn.UART_LIMIT,
            "inter_frame_cond_resched":True,"physical_release":False,
            "boot_authorized":False,"arm_authorized":False}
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
    print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_profile_pack_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh profile package evidence directory required")
    return build(base,out,a.cross)


if __name__=="__main__":raise SystemExit(main())
