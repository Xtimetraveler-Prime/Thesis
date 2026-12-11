#!/usr/bin/env python3
"""Bind the independently reviewed singleton-IPI0 PMU to the exact Phase 2B control.

Offline only. No PMU, PL, FSBL or Linux rebuild; no target access or new guard.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import re
import shutil

import m08_application_control_phase2_pmu_physical as prior
import m08_application_control_phase2_pmu_pack as previous
import m08_application_control_phase2c_irq as irq
import m08_application_control_phase2c_irq_native as irq_native
from m08_m085_boot_integration_review import find_archive

q = prior.q
native = previous.native
pack = previous.pack
NATIVE_ARCHIVE = irq_native.ARCHIVE
NATIVE_SHA = "d701751716fd4a2b0a55e3b52069f613534d3fddbf1269eda8b89ba23cc6113a"
NATIVE_BYTES = 28843386
NATIVE_OWNER = "9cd8955899ec9bbe409dd9b92ec46e7bc4dae3ed"
PMU_SHA = "4148ed6a52f5ff7d8b1843cce5c6c6b9e0f81808edb4d47cf4fd61ff082839c7"
PMU_BYTES = 879420
PHYSICAL_SHA = "6827596600cb8ccb09c49673eca313d8267bd895fca8dac41fd31494222966e1"
PHYSICAL_BYTES = 49246118
PHYSICAL_OWNER = "f229f5e81916f009549363f6773d1501c4c5c0d2"
GUARD_SHA = "4a3b14f18d86420b141b185a1cea644c8b9c414f6b84e250c0fcb71d20f8a4c7"
ARCHIVE = "original_control_phase2c_irq_pack.tar.gz"
PASS = "M08_PHASE2C_IRQ_BOUND_PACKAGE_REVIEW_ONLY"
SELF = "scripts/m08_application_control_phase2c_irq_pack.py"
TEST = "tests/test_m08_application_control_phase2c_irq_pack.py"
HEADER = previous.HEADER
EFFECTIVE_HEADER = previous.EFFECTIVE_HEADER


def irq_original(raw):
    """Replay exact native receipt; never accept an arbitrary successful ELF."""
    d = q.records(q.exact(raw, NATIVE_SHA, "reviewed IRQ original", NATIVE_BYTES))
    if len(d) != 27 or d["owner_revision.txt"].decode().strip() != NATIVE_OWNER:
        raise ValueError("IRQ native evidence identity")
    r = json.loads(d["result.json"])
    if (r["status"] != irq_native.PASS or r["workspace_modified"] is not True or
            r["pmu_built"] is not True or r["pmu_sha256"] != PMU_SHA or
            r["pmu_bytes"] != PMU_BYTES or r["config_load_address"] != 0xffdd1e6c or
            r["exchanges_per_live"] != 96 or
            any(r.get(k) is not False for k in ("physical_release", "arm_enabled",
                "boot_authorized", "bitstream_created", "loader_created",
                "board_access", "authorization_changed", "coalescing_used"))):
        raise ValueError("IRQ native terminal")
    elf = q.exact(d["candidate_pmufw.elf"], PMU_SHA, "reviewed IRQ PMU", PMU_BYTES)
    accepted, old_elf = previous.pmu_original(d["accepted_optimized_pmu_original.tar.gz"])
    files = irq.read_capture(d["accepted_source_capture.tar.gz"])
    expected = irq_native.source_admission(files, accepted)
    if (elf != d["observed_pmufw.elf"] or old_elf != d["original_pmufw.elf"] or
            not irq_native.build_log_ok(d["vitis_stdout.txt"].decode(errors="replace")) or
            expected != json.loads(d["original_app_hashes.json"]) or
            json.loads(d["candidate_app_hashes.json"]) != dict(expected, **{irq.SOURCE: irq.NEW_SHA}) or
            d["original_source/xpfw_interrupts.c"] != files[irq.SOURCE] or
            irq.specialize(files[irq.SOURCE]) != d["candidate_source/xpfw_interrupts.c"] or
            d["source_differential.txt"] != b"M08_IRQ_FAST_DIFFERENTIAL_PASS ready_cases=8388608 not_ready_cases=1\n"):
        raise ValueError("IRQ native source/log/executable replay")
    for key in ("build_inputs/compile_commands.json", "build_inputs/CMakeCache.txt", "reviewed_config.words"):
        if d[key] != accepted[key]:
            raise ValueError("IRQ retained native input " + key)
    if (previous.pmu.loaded_config(elf, d["reviewed_config.words"]) != 0xffdd1e6c or
            previous.pmu.inventory(elf) != json.loads(d["candidate_inventory.json"]) or
            previous.pmu.inventory(old_elf) != json.loads(d["original_inventory.json"])):
        raise ValueError("IRQ native LOAD/config replay")
    return d, elf


def digest(binding):
    return q.sha(json.dumps(binding, sort_keys=True, separators=(",", ":")).encode())


def c_bytes(h):
    return ",".join("0x"+h[i:i+2] for i in range(0,64,2)).encode()


def rebind(old, header):
    rec = copy.deepcopy(old)
    m = rec["binding"]
    if (rec["binding_sha256"] != previous.BINDING_SHA or
            digest(m) != previous.BINDING_SHA or
            m["outer_sha256"]["pmu"] != previous.PMU_SHA or
            m["physical_authorized"] is not False):
        raise ValueError("accepted Phase 2B binding")
    q.exact(header, previous.HEADER_SHA, "accepted Phase 2B header")
    m["outer_sha256"]["pmu"] = PMU_SHA
    rec["binding_sha256"] = digest(m)
    a,b = c_bytes(previous.BINDING_SHA),c_bytes(rec["binding_sha256"])
    if header.count(a)!=1 or a==b or b in header:
        raise ValueError("binding header extent")
    return rec, header.replace(a,b,1)


def rx_review(before, after, old, new):
    if len(before)!=61440 or len(after)!=61440:
        raise ValueError("BL31 RX geometry")
    a = pack.previous.descriptor(old["binding"], old["binding_sha256"])
    b = pack.previous.descriptor(new["binding"], new["binding_sha256"])
    table = pack.boot_table(old["binding"])
    if (table!=pack.boot_table(new["binding"]) or len(table)!=192 or
            before.count(table)!=1 or after.count(table)!=1 or
            before.count(a)!=1 or after.count(b)!=1 or a in after):
        raise ValueError("linked descriptor or boot table")
    normalized = before.replace(a,b,1)
    pat = rb"Built : [0-9]{2}:[0-9]{2}:[0-9]{2}, [A-Z][a-z]{2} [ 0-9][0-9] [0-9]{4}"
    x,y = list(re.finditer(pat,normalized)),list(re.finditer(pat,after))
    if len(x)!=1 or len(y)!=1 or x[0].span()!=y[0].span():
        raise ValueError("build timestamp extent")
    lo,hi=x[0].span()
    normalized=normalized[:lo]+y[0].group()+normalized[hi:]
    if normalized!=after:
        raise ValueError("unexpected RX bytes beyond descriptor/timestamp")
    return dict(changed_bytes=sum(x!=y for x,y in zip(before,after)),unexpected_bytes=0,
                old_sha256=q.sha(before),new_sha256=q.sha(after))


def derive(old_runner, manifest, values, elf_sha, rev, binding_sha):
    s=q.exact(old_runner,prior.RUNNER_SHA,"accepted Phase 2B runner").decode("ascii")
    once=prior.snap.source.once
    s=once(s,"# M08.5 distinct NPS1 Track A full1024 exact-read PMU snapshot, XSDB 2025.2.",
           "# M08.5 distinct NPS1 Track A full1024 singleton IPI0 PMU snapshot, XSDB 2025.2.")
    rows=[]
    if set(values)!={r["name"] for r in manifest["payloads"]} or len(values)!=8 or len(manifest["payloads"])!=8:
        raise ValueError("transport set")
    for row in manifest["payloads"]:
        r=dict(row);n=r["name"];v=values[n]
        if n in ("pmufw.elf","bl31_load0.bin"):
            if len(v)!=(PMU_BYTES if n=="pmufw.elf" else 61440):
                raise ValueError("changed transport extent "+n)
            if n=="pmufw.elf":
                q.exact(v,PMU_SHA,"IRQ PMU")
            s=once(s,"%s %d %s"%(n,r["bytes"],r["sha256"]),
                   "%s %d %s"%(n,len(v),q.sha(v)))
            r.update(bytes=len(v),sha256=q.sha(v))
        else:
            q.exact(v,r["sha256"],"retained "+n,r["bytes"])
        rows.append(r)
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows if "address" in r)
    if (len(spans)!=6 or sum(z-a for a,z in spans)!=prior.DDR_BYTES or
            any(a[1]>b[0] for a,b in zip(spans,spans[1:]))):
        raise ValueError("staging extent")
    runner=s.encode("ascii")
    return runner,dict(manifest,payloads=rows,owner_revision=rev,
        profile="NPS1_TRACK_A_FULL1024_PHASE2C_IRQ_OFFLINE_ONLY",
        binding_sha256=binding_sha,bl31_sha256=elf_sha,runner_sha256=q.sha(runner),
        original_runner_sha256=prior.RUNNER_SHA,optimized_pmu_sha256=PMU_SHA,
        optimized_pmu_native_sha256=NATIVE_SHA)


def accepted_baseline(base, rev):
    phys_raw=find_archive(base,prior.ARCHIVE,PHYSICAL_SHA).read_bytes()
    phys=q.records(q.exact(phys_raw,PHYSICAL_SHA,"accepted Phase 2B physical",PHYSICAL_BYTES))
    if (len(phys)!=203 or phys["owner_revision.txt"].decode().strip()!=PHYSICAL_OWNER or
            json.loads(phys["application_session_result.json"])["status"]!=prior.SUCCESS):
        raise ValueError("Phase 2B physical terminal")
    raw=find_archive(base,previous.ARCHIVE,prior.PACK_SHA).read_bytes()
    if raw!=phys["accepted_"+previous.ARCHIVE]:
        raise ValueError("accepted Phase 2B package drift")
    baseline=prior.baseline_bytes(base)
    old,m,values,_=prior.validate(raw,rev,baseline)
    if (m!=json.loads(phys["manifest.json"]) or
            phys["binding/binding.json"]!=old["binding/binding.json"] or
            phys[q.RUNNER]!=old[q.RUNNER]):
        raise ValueError("matched Phase 2B control")
    guards=prior.prior_guard(base,baseline)
    for n,v in guards.items():
        if phys[n]!=v:
            raise ValueError("prior consumed guard drift "+n)
    guard=q.exact((base/prior.ATTEMPT).read_bytes(),GUARD_SHA,"consumed Phase 2B guard")
    if guard!=phys["attempt.json"]:
        raise ValueError("Phase 2B guard drift")
    guards["consumed_phase2_pmu_attempt.json"]=guard
    if len(guards)!=6:
        raise ValueError("six consumed guards required")
    return phys,raw,old,m,values,guards


def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",bl31_built=False,loader_created=False,
        physical_release=False,boot_authorized=False,arm_authorized=False,board_access=False,
        pmu_rebuilt=False,fsbl_rebuilt=False,linux_rebuilt=False,bitstream_created=False,
        coalescing_used=False,exchanges_per_live=96)
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        opt_raw=find_archive(base,NATIVE_ARCHIVE,NATIVE_SHA).read_bytes()
        opt,pmu_elf=irq_original(opt_raw)
        phys,raw,old,m,values,guards=accepted_baseline(base,rev)
        if values["pmufw.elf"]!=opt["original_pmufw.elf"]:
            raise ValueError("matched previous PMU identity")
        for n,v in guards.items():
            q.write(receipt,n,v)
        sources={n[7:]:v for n,v in phys.items() if n.startswith("inputs/")}
        if len(sources)!=158:
            raise ValueError("Phase 2B physical source extent")
        for n,v in sources.items():
            if v!=q.git_bytes(PHYSICAL_OWNER,n):
                raise ValueError("Phase 2B physical source drift "+n)
        for n,v in opt.items():
            if not n.startswith("inputs/"):
                continue
            key=n[7:]
            if v!=q.git_bytes(NATIVE_OWNER,key) or (key in sources and v!=sources[key]):
                raise ValueError("IRQ native source drift "+key)
            sources[key]=v
        for n in (SELF,TEST):
            sources[n]=(q.ROOT/n).read_bytes()
        for n,v in sources.items():
            if v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
                raise ValueError("current source drift "+n)
            q.write(receipt,"inputs/"+n,v)
        q.write(receipt,"accepted_"+NATIVE_ARCHIVE,opt_raw)
        q.write(receipt,"accepted_"+previous.ARCHIVE,raw)
        q.put_json(receipt,"accepted_inputs.json",dict(pmu_original_sha256=NATIVE_SHA,
            physical_sha256=PHYSICAL_SHA,physical_guard_sha256=GUARD_SHA))
        old_rec=json.loads(old["binding/binding.json"])
        binding,header=rebind(old_rec,old[HEADER])
        q.put_json(receipt,"binding/binding.json",binding)
        q.write(receipt,HEADER,header)
        q.write(receipt,"boot_layout.json",old["boot_layout.json"])
        for tool in ("git","make",cross+"gcc",cross+"readelf",cross+"objdump","tclsh"):
            if not shutil.which(tool):
                raise ValueError("missing native tool "+tool)
        source,_=native.fs.prior.accepted_tfa(base,receipt)
        src=out/"tfa";tfa=native.tfa
        tfa.command(["git","clone","--no-hardlinks","--no-checkout",source,src],out,receipt/"clone.txt")
        tfa.command(["git","checkout","--detach",tfa.REV],src,receipt/"checkout.txt")
        pins={**tfa.PINS,**native.fs.prior.EXTRA_PINS,native.fs.prior.PLATFORM:native.stage.PLATFORM_PIN}
        upstream=native.stage.check_checkout(src,tfa.REV,pins)
        if upstream!={n[9:]:v for n,v in old.items() if n.startswith("upstream/")}:
            raise ValueError("vendor source drift")
        for n,v in upstream.items():
            q.write(receipt,"upstream/"+n,v)
        files={n[10:]:v for n,v in old.items() if n.startswith("effective/")}
        if files[EFFECTIVE_HEADER]!=old[HEADER]:
            raise ValueError("effective binding header")
        files[EFFECTIVE_HEADER]=header
        for n,v in files.items():
            q.write(receipt,"effective/"+n,v)
            target=src/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(v)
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
            raise ValueError("native compile or effective source drift")
        tfa.command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
        tfa.command([cross+"objdump","-d",receipt/"bl31.elf"],out,receipt/"bl31_disassembly.txt")
        segs=native.load_segments(elf,0x1000,0,0x200000)
        if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,61440,5),(0x10000,126976,6)] or segs[1][1]!=values["bl31_load1.bin"]:
            raise ValueError("BL31 LOAD geometry or RW delta")
        delta=pack.machine_delta(elf,(receipt/"bl31_disassembly.txt").read_bytes(),old)
        q.put_json(receipt,"instruction_delta.json",delta)
        if delta["old_words"]!=10915 or delta["new_words"]!=10915 or delta["changed_words"]:
            raise ValueError("unexpected BL31 executable instruction change")
        review=rx_review(values["bl31_load0.bin"],segs[0][1],old_rec,binding)
        q.put_json(receipt,"rx_delta.json",review)
        values["bl31_load0.bin"]=segs[0][1];values["pmufw.elf"]=pmu_elf
        runner,manifest=derive(old[q.RUNNER],m,values,q.sha(elf),rev,binding["binding_sha256"])
        q.write(receipt,"original_"+q.RUNNER,old[q.RUNNER])
        q.write(receipt,q.RUNNER,runner);q.syntax_check(runner,receipt)
        for n,v in values.items():
            q.write(receipt,"payloads/"+n,v)
        q.write(receipt,q.BIT,old[q.BIT])
        q.write(receipt,"bound_linux.dtb",old["bound_linux.dtb"])
        q.put_json(receipt,"manifest.json",manifest)
        result.update(status=PASS,loader_created=True,binding_sha256=binding["binding_sha256"],
            linked_instruction_words=delta["new_words"],changed_instruction_words=0,
            pmu_sha256=PMU_SHA,runner_sha256=q.sha(runner),
            manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        for n in ("bl31.elf","bl31.map"):
            p=out/"tfa/build/zynqmp/debug/bl31"/n
            if p.is_file() and not (receipt/n).exists():
                q.write(receipt,n,p.read_bytes())
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2));print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_control_phase2c_irq_pack_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh offline IRQ package output required")
    return build(base,out,a.cross)


if __name__=="__main__":
    raise SystemExit(main())
