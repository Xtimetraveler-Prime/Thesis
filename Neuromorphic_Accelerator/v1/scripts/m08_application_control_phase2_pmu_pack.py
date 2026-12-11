#!/usr/bin/env python3
"""Phase 2B PMU-only experiment: rebind exact diagnostic BL31, offline.
No PMU/FSBL/Linux/PL rebuild, target access, guard consumption or release.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import re
import shutil

import m08_application_control_snapshot_physical as snapshot
import m08_application_control_phase2_pmu_native as pmu
from m08_m085_boot_integration_review import find_archive

q=snapshot.q
native=snapshot.candidate.native
pack=snapshot.candidate.pack
ROOT=q.ROOT
PMU_ARCHIVE_SHA="b4f837b1a064eb7d6f398d8faef0c883cd2e255eb6f52724bd84fa41fdc1cb42"
PMU_ARCHIVE_BYTES=27236004
PMU_OWNER="909c2b9a67adfd91db4973900e655cd437b343e4"
PMU_SHA="c6b37f2fd0fb144dae9cb44e6d6abf0ac64d8f8835da33b93eb19ea5c3ee860b"
PMU_BYTES=879200
PHYSICAL_OWNER="40655ffa8f46e27131ef5fa71900ca856838b9d4"
GUARD_SHA="ff9c51adb33f20c27209d08b5bb7ef9c3d280ff9102ee4588024249d7d1923fb"
BINDING_SHA="2b5bebfa27d8c19732c58d96150c78798dd573ace56d783cb08309a2018fda74"
HEADER_SHA="c1e6faaa8b9b0a819320e173bc76ddf66bf6583f589cf475d6f5c895c9aa3df2"
HEADER="binding/m08_application_package.h"
EFFECTIVE_HEADER=native.PKG+"/m08_application_package.h"
ARCHIVE="original_control_phase2_pmu_pack.tar.gz"
PASS="M08_PHASE2_PMU_BOUND_PACKAGE_REVIEW_ONLY"
SELF="scripts/m08_application_control_phase2_pmu_pack.py"
TEST="tests/test_m08_application_control_phase2_pmu_pack.py"


def pmu_original(raw):
    d=q.records(q.exact(raw,PMU_ARCHIVE_SHA,"reviewed exact-read PMU original",PMU_ARCHIVE_BYTES))
    if len(d)!=71 or d["owner_revision.txt"].decode().strip()!=PMU_OWNER:
        raise ValueError("PMU evidence extent or owner")
    r=json.loads(d["result.json"])
    if (r["status"]!=pmu.PASS or r["pmu_built"] is not True or
        r["workspace_variant"]!="accepted_first_fault" or r["pmu_sha256"]!=PMU_SHA or
        r["pmu_bytes"]!=PMU_BYTES or r["config_load_address"]!=0xffdd1e34 or
        any(r.get(k) is not False for k in ("physical_release","arm_enabled","boot_authorized",
            "bitstream_created","loader_created","authorization_changed","coalescing_used"))):
        raise ValueError("PMU native terminal")
    elf=q.exact(d["candidate_pmufw.elf"],PMU_SHA,"reviewed optimized PMU",PMU_BYTES)
    if elf!=d["observed_pmufw.elf"] or not pmu.build_log_ok(d["vitis_stdout.txt"].decode(errors="replace")):
        raise ValueError("PMU native executable/log")
    old=q.records(q.exact(d["accepted_pmu_original.tar.gz"],pmu.prior.PMU_ARCHIVE,"original PMU",pmu.prior.PMU_BYTES))
    expected=json.loads(old["expected_app_hashes.json"])
    if (len(expected)!=155 or expected!=json.loads(d["original_app_hashes.json"]) or
        json.loads(d["candidate_app_hashes.json"])!=dict(expected,**{pmu.PM:pmu.NEW_SHA}) or
        d["original_source/xpfw_mod_pm.c"]!=old["repaired_source/xpfw_mod_pm.c"] or
        pmu.specialize(d["original_source/xpfw_mod_pm.c"])!=d["candidate_source/xpfw_mod_pm.c"] or
        d["accepted_test3_pmufw.elf"]!=old["test3_pmufw.elf"]):
        raise ValueError("PMU exact source replay")
    if (d["reviewed_config.words"]!=old["reviewed_config.words"] or
        pmu.loaded_config(elf,d["reviewed_config.words"])!=0xffdd1e34 or
        pmu.inventory(elf)!=json.loads(d["candidate_inventory.json"])):
        raise ValueError("PMU config or LOAD replay")
    return d,elf


def rebind(old,header):
    """Change only the outer PMU identity and resulting descriptor digest."""
    rec=copy.deepcopy(old)
    m=rec["binding"]
    if (rec["binding_sha256"]!=pack.BINDING_SHA or
        q.sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())!=pack.BINDING_SHA or
        m["outer_sha256"]["pmu"]!=pmu.prior.PMU_SHA or m["physical_authorized"] is not False):
        raise ValueError("old binding")
    m["outer_sha256"]["pmu"]=PMU_SHA
    digest=q.sha(json.dumps(m,sort_keys=True,separators=(",",":")).encode())
    if digest!=BINDING_SHA:raise ValueError("new binding identity")
    rec["binding_sha256"]=digest
    def c_bytes(h):return ",".join("0x"+h[i:i+2] for i in range(0,64,2)).encode()
    q.exact(header,"a5f4b6b8d7d294afbdbaf3aa618a474abd5a31b3bea86560a318f28d506fc91f","old exact header")
    a,b=c_bytes(pack.BINDING_SHA),c_bytes(digest)
    if header.count(a)!=1:raise ValueError("binding header extent")
    return rec,q.exact(header.replace(a,b,1),HEADER_SHA,"new exact header")


def rx_review(before,after,old_binding,new_binding):
    """Require all executable/data bytes unchanged except descriptor and time."""
    if len(before)!=61440 or len(after)!=61440:
        raise ValueError("diagnostic RX geometry")
    a=pack.previous.descriptor(old_binding,pack.BINDING_SHA)
    b=pack.previous.descriptor(new_binding,BINDING_SHA)
    table=pack.boot_table(old_binding)
    if (table!=pack.boot_table(new_binding) or len(table)!=192 or
        before.count(table)!=1 or after.count(table)!=1 or before.count(a)!=1 or
        after.count(b)!=1 or a in after):
        raise ValueError("linked descriptor or boot table")
    normalized=before.replace(a,b,1)
    pat=rb"Built : [0-9]{2}:[0-9]{2}:[0-9]{2}, [A-Z][a-z]{2} [ 0-9][0-9] [0-9]{4}"
    x=list(re.finditer(pat,normalized));y=list(re.finditer(pat,after))
    if len(x)!=1 or len(y)!=1 or x[0].span()!=y[0].span():
        raise ValueError("build timestamp extent")
    lo,hi=x[0].span()
    normalized=normalized[:lo]+y[0].group()+normalized[hi:]
    if normalized!=after:raise ValueError("unexpected RX bytes beyond binding/timestamp")
    return {"changed_bytes":sum(x!=y for x,y in zip(before,after)),
        "unexpected_bytes":0,"old_sha256":q.sha(before),"new_sha256":q.sha(after)}


def derive(old_runner,manifest,values,elf_sha,rev):
    s=q.exact(old_runner,snapshot.RUNNER_SHA,"accepted snapshot runner").decode("ascii")
    once=snapshot.snap.source.once
    s=once(s,"# M08.5 distinct NPS1 Track A full1024 control snapshot, XSDB 2025.2.",
           "# M08.5 distinct NPS1 Track A full1024 exact-read PMU snapshot, XSDB 2025.2.")
    rows=[]
    if set(values)!={r["name"] for r in manifest["payloads"]} or len(values)!=8:
        raise ValueError("transport set")
    for row in manifest["payloads"]:
        r=dict(row);n=r["name"];v=values[n]
        if n in ("pmufw.elf","bl31_load0.bin"):
            if len(v)!=(PMU_BYTES if n=="pmufw.elf" else 61440):
                raise ValueError("changed transport extent "+n)
            if n=="pmufw.elf":q.exact(v,PMU_SHA,"optimized PMU")
            s=once(s,"%s %d %s"%(n,r["bytes"],r["sha256"]),
                   "%s %d %s"%(n,len(v),q.sha(v)))
            r.update(bytes=len(v),sha256=q.sha(v))
        else:q.exact(v,r["sha256"],"retained "+n,r["bytes"])
        rows.append(r)
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows if "address" in r)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=snapshot.DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("staging extent")
    runner=s.encode("ascii")
    result=dict(manifest,payloads=rows,owner_revision=rev,
        profile="NPS1_TRACK_A_FULL1024_PHASE2_EXACT_READ_PMU_OFFLINE_ONLY",
        binding_sha256=BINDING_SHA,bl31_sha256=elf_sha,runner_sha256=q.sha(runner),
        original_runner_sha256=snapshot.RUNNER_SHA,optimized_pmu_sha256=PMU_SHA,
        optimized_pmu_native_sha256=PMU_ARCHIVE_SHA)
    return runner,result


def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","bl31_built":False,"loader_created":False,
        "physical_release":False,"boot_authorized":False,"arm_authorized":False,
        "board_access":False,"pmu_rebuilt":False,"fsbl_rebuilt":False,
        "linux_rebuilt":False,"bitstream_created":False,"coalescing_used":False}
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        opt_raw=find_archive(base,pmu.ARCHIVE,PMU_ARCHIVE_SHA).read_bytes()
        opt,pmu_elf=pmu_original(opt_raw)
        physical_raw=find_archive(base,snapshot.ARCHIVE,pmu.phase2.PHYSICAL_SHA).read_bytes()
        phys=q.records(q.exact(physical_raw,pmu.phase2.PHYSICAL_SHA,"accepted snapshot physical",18054267))
        if (len(phys)!=186 or phys["owner_revision.txt"].decode().strip()!=PHYSICAL_OWNER or
            json.loads(phys["application_session_result.json"])["status"]!=snapshot.SUCCESS):
            raise ValueError("accepted physical evidence")
        baseline=snapshot.baseline_bytes(base)
        raw=find_archive(base,snapshot.candidate.ARCHIVE,snapshot.PACK_SHA).read_bytes()
        if raw!=phys["accepted_"+snapshot.candidate.ARCHIVE]:
            raise ValueError("accepted snapshot package")
        old,m,values,_=snapshot.validate(raw,rev,baseline)
        if values["pmufw.elf"]!=opt["accepted_test3_pmufw.elf"] or m!=json.loads(phys["manifest.json"]):
            raise ValueError("matched baseline")
        guards=snapshot.prior_guard(base,baseline)
        for n,v in guards.items():
            if phys[n]!=v:raise ValueError("retained guard "+n)
            q.write(receipt,n,v)
        guard=q.exact((base/snapshot.ATTEMPT).read_bytes(),GUARD_SHA,"consumed snapshot guard")
        if guard!=phys["attempt.json"]:raise ValueError("snapshot guard drift")
        q.write(receipt,"consumed_snapshot_attempt.json",guard)
        # Preserve all exact physical and optimized-native source inputs.
        sources={n[7:]:v for n,v in phys.items() if n.startswith("inputs/")}
        if len(sources)!=142:raise ValueError("snapshot physical source set")
        for n,v in sources.items():
            if v!=q.git_bytes(PHYSICAL_OWNER,n):raise ValueError("physical source drift "+n)
        for n,v in opt.items():
            if not n.startswith("inputs/"):continue
            key=n[7:]
            if v!=q.git_bytes(PMU_OWNER,key) or (key in sources and v!=sources[key]):
                raise ValueError("optimized PMU source drift "+key)
            sources[key]=v
        for n in (SELF,TEST):sources[n]=(ROOT/n).read_bytes()
        for n,v in sources.items():
            if v!=q.git_bytes(rev,n) or v!=(ROOT/n).read_bytes():raise ValueError("current source drift "+n)
            q.write(receipt,"inputs/"+n,v)
        q.write(receipt,"accepted_"+pmu.ARCHIVE,opt_raw)
        q.write(receipt,"accepted_"+snapshot.candidate.ARCHIVE,raw)
        q.put_json(receipt,"accepted_inputs.json",{"pmu_original_sha256":PMU_ARCHIVE_SHA,
            "physical_sha256":pmu.phase2.PHYSICAL_SHA,"physical_guard_sha256":GUARD_SHA})
        old_rec=json.loads(old["binding/binding.json"])
        binding,header=rebind(old_rec,old[HEADER])
        q.put_json(receipt,"binding/binding.json",binding);q.write(receipt,HEADER,header)
        q.write(receipt,"boot_layout.json",old["boot_layout.json"])
        for tool in ("git","make",cross+"gcc",cross+"readelf",cross+"objdump","tclsh"):
            if not shutil.which(tool):raise ValueError("missing native tool "+tool)
        source,_=native.fs.prior.accepted_tfa(base,receipt)
        src=out/"tfa";tfa=native.tfa
        tfa.command(["git","clone","--no-hardlinks","--no-checkout",source,src],out,receipt/"clone.txt")
        tfa.command(["git","checkout","--detach",tfa.REV],src,receipt/"checkout.txt")
        pins={**tfa.PINS,**native.fs.prior.EXTRA_PINS,native.fs.prior.PLATFORM:native.stage.PLATFORM_PIN}
        upstream=native.stage.check_checkout(src,tfa.REV,pins)
        if upstream!={n[9:]:v for n,v in old.items() if n.startswith("upstream/")}:
            raise ValueError("vendor source drift")
        for n,v in upstream.items():q.write(receipt,"upstream/"+n,v)
        # Reconstruct unchanged diagnostic sources from accepted full snapshot.
        files={n[10:]:v for n,v in old.items() if n.startswith("effective/")}
        if files[EFFECTIVE_HEADER]!=old[HEADER]:raise ValueError("effective binding header")
        files[EFFECTIVE_HEADER]=header
        for n,v in files.items():
            q.write(receipt,"effective/"+n,v)
            target=src/n;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(v)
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
            raise ValueError("native compile or effective source drift")
        tfa.command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
        tfa.command([cross+"objdump","-d",receipt/"bl31.elf"],out,receipt/"bl31_disassembly.txt")
        segs=native.load_segments(elf,0x1000,0,0x200000)
        if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,61440,5),(0x10000,126976,6)] or segs[1][1]!=values["bl31_load1.bin"]:
            raise ValueError("BL31 LOAD geometry or RW delta")
        delta=pack.machine_delta(elf,(receipt/"bl31_disassembly.txt").read_bytes(),old)
        q.put_json(receipt,"instruction_delta.json",delta)
        if delta["old_words"]!=10915 or delta["new_words"]!=10915 or delta["changed_words"]:
            raise ValueError("unexpected executable instruction change")
        review=rx_review(values["bl31_load0.bin"],segs[0][1],old_rec["binding"],binding["binding"])
        q.put_json(receipt,"rx_delta.json",review)
        values["bl31_load0.bin"]=segs[0][1];values["pmufw.elf"]=pmu_elf
        runner,manifest=derive(old[q.RUNNER],m,values,q.sha(elf),rev)
        q.write(receipt,"original_"+q.RUNNER,old[q.RUNNER]);q.write(receipt,q.RUNNER,runner)
        q.syntax_check(runner,receipt)
        for n,v in values.items():q.write(receipt,"payloads/"+n,v)
        q.write(receipt,q.BIT,old[q.BIT]);q.write(receipt,"bound_linux.dtb",old["bound_linux.dtb"])
        q.put_json(receipt,"manifest.json",manifest)
        result.update(status=PASS,loader_created=True,binding_sha256=BINDING_SHA,
            linked_instruction_words=delta["new_words"],changed_instruction_words=0,
            pmu_sha256=PMU_SHA,runner_sha256=q.sha(runner),
            manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        for n in ("bl31.elf","bl31.map"):
            p=out/"tfa/build/zynqmp/debug/bl31"/n
            if p.is_file() and not (receipt/n).exists():q.write(receipt,n,p.read_bytes())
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
    if out.parent!=base or not out.name.startswith("m08_control_phase2_pmu_pack_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh PMU pack evidence directory required")
    return build(base,out,a.cross)


if __name__=="__main__":raise SystemExit(main())
