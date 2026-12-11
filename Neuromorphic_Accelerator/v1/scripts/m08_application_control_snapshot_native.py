#!/usr/bin/env python3
"""Build only diagnostic BL31 against exact accepted profile, offline.
No loader, Linux/PMU/PL change, board connection, guard consumption or release.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import re

import m08_application_control_snapshot as snap
import m08_application_track_a_profile_physical as prior
from m08_m085_boot_integration_review import find_archive

q=prior.q
pack=prior.candidate
native=pack.native
ROOT=q.ROOT
PHYSICAL_SHA="6ee109a425fe4ca7daa8f97716408639b21935c9e8cc74f27b1196d4878ac358"
PHYSICAL_BYTES=16839883
PHYSICAL_OWNER="6a561a81da23e186ec7a18eb6ebb687702771dd1"
GUARD_SHA="5ccede514868f843b4f5704937d5d54ef48b18a9a1cf442cb950e0603fd706f2"
PHASE1="915f7bb254f319318fc79238827f55bf2938e344"
PHASE1_FILES=("firmware/tfa2025_2/m08_application_control_profile.h",
              "scripts/m08_application_control_profile_source.py",
              "tests/m08_application_control_audit_test.c","tests/test_m08_application_control_profile.py")
NEW_FILES=("firmware/tfa2025_2/m08_application_control_snapshot.h",
           "scripts/m08_application_control_snapshot.py",
           "tests/m08_application_control_snapshot_test.c",
           "tests/test_m08_application_control_snapshot.py",
           "scripts/m08_application_control_snapshot_native.py",
           "tests/test_m08_application_control_snapshot_native.py")
ARCHIVE="original_control_snapshot_bl31.tar.gz"
PASS="M08_CONTROL_SNAPSHOT_BL31_REVIEW_ONLY"


def physical_receipt(raw):
    d=q.records(q.exact(raw,PHYSICAL_SHA,"accepted physical profile original",PHYSICAL_BYTES))
    if len(d)!=172 or d["owner_revision.txt"].decode().strip()!=PHYSICAL_OWNER:
        raise ValueError("accepted physical profile identity")
    q.exact(d["attempt.json"],GUARD_SHA,"consumed profile attempt")
    q.exact(d["accepted_"+pack.ARCHIVE],prior.PACK_SHA,"accepted profile pack",prior.PACK_BYTES)
    if json.loads(d["application_session_result.json"])["status"]!=prior.SUCCESS:
        raise ValueError("physical profile terminal")
    return d


def verify_overlay(base,delta):
    expected={snap.source.SERVICE,snap.source.IPI}
    added={str(Path(snap.source.SERVICE).with_name(h)) for h in (snap.source.HEADER,snap.HEADER)}
    if set(delta)!=expected|added or set(delta)&set(base)!=expected:
        raise ValueError("diagnostic overlay extent")
    if any(base[n]==delta[n] for n in expected):
        raise ValueError("missing diagnostic change")
    return dict(base,**delta)


def linked(elf,binding):
    segs=native.load_segments(elf,0x1000,0,0x200000)
    if len(segs)!=2 or [f for _,_,f in segs]!=[5,6] or segs[0][0]!=0x1000 or any(a%4 or len(v)%4 for a,v,_ in segs):
        raise ValueError("BL31 LOAD geometry")
    desc=pack.previous.descriptor(binding,pack.BINDING_SHA)
    table=pack.boot_table(binding)
    if len(table)!=192 or segs[0][1].count(table)!=1 or segs[0][1].count(desc)!=1:
        raise ValueError("linked retained boot binding")
    return segs


def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","bl31_built":False,"loader_created":False,
            "board_access":False,"physical_release":False,"boot_authorized":False,
            "arm_authorized":False,"linux_rebuilt":False,"bitstream_created":False,
            "pmu_rebuilt":False,"fsbl_rebuilt":False}
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        original=find_archive(base,prior.ARCHIVE,PHYSICAL_SHA)
        phys=physical_receipt(original.read_bytes())
        path=find_archive(base,pack.ARCHIVE,prior.PACK_SHA)
        raw=path.read_bytes()
        if phys["accepted_"+pack.ARCHIVE]!=raw:raise ValueError("profile package drift")
        baseline=prior.baseline_bytes(base)
        d,m,_,_=prior.validate(raw,rev,baseline)
        guards=prior.prior_guard(base,baseline)
        if q.exact((base/prior.ATTEMPT).read_bytes(),GUARD_SHA,"consumed profile guard")!=phys["attempt.json"]:
            raise ValueError("profile guard drift")
        for n,v in guards.items():
            if phys[n]!=v:raise ValueError("prior physical guard drift "+n)
            q.write(receipt,n,v)
        q.write(receipt,"consumed_profile_attempt.json",phys["attempt.json"])
        sources={n[7:]:v for n,v in phys.items() if n.startswith("inputs/")}
        if len(sources)!=130:raise ValueError("physical source set")
        for n,v in sources.items():
            if v!=q.git_bytes(PHYSICAL_OWNER,n) or v!=q.git_bytes(rev,n) or v!=(ROOT/n).read_bytes():
                raise ValueError("accepted source drift "+n)
        for n in (*PHASE1_FILES,*NEW_FILES):
            if n in sources:raise ValueError("duplicate new source "+n)
            v=(ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n) or (n in PHASE1_FILES and v!=q.git_bytes(PHASE1,n)):
                raise ValueError("diagnostic source drift "+n)
            sources[n]=v
        for n,v in sources.items():q.write(receipt,"inputs/"+n,v)
        q.write(receipt,"accepted_"+pack.ARCHIVE,raw)
        q.put_json(receipt,"accepted_inputs.json",{"profile_physical_sha256":PHYSICAL_SHA,
            "profile_guard_sha256":GUARD_SHA,"profile_pack_sha256":prior.PACK_SHA})
        for n in ("binding/binding.json","binding/m08_application_package.h","boot_layout.json"):
            q.write(receipt,n,d[n])
        binding=json.loads(d["binding/binding.json"])["binding"]
        delta=snap.candidate(path)
        q.put_json(receipt,"diagnostic_sources.json",{
            "modified":[snap.source.SERVICE,snap.source.IPI],
            "added":[str(Path(snap.source.SERVICE).with_name(h)) for h in (snap.source.HEADER,snap.HEADER)],
            "sha256":{n:q.sha(v) for n,v in delta.items()},
            "new_smc_opcode":False,"authorization_changed":False})
        for n,v in delta.items():q.write(receipt,"diagnostic/"+n,v)
        for tool in ("git","make",cross+"gcc",cross+"readelf",cross+"objdump"):
            if not shutil.which(tool):raise ValueError("missing native tool "+tool)
        source,_=native.fs.prior.accepted_tfa(base,receipt)
        src=out/"tfa";tfa=native.tfa
        tfa.command(["git","clone","--no-hardlinks","--no-checkout",source,src],out,receipt/"clone.txt")
        tfa.command(["git","checkout","--detach",tfa.REV],src,receipt/"checkout.txt")
        pins={**tfa.PINS,**native.fs.prior.EXTRA_PINS,native.fs.prior.PLATFORM:native.stage.PLATFORM_PIN}
        upstream=native.stage.check_checkout(src,tfa.REV,pins)
        if upstream!={n[9:]:v for n,v in d.items() if n.startswith("upstream/")}:
            raise ValueError("vendor source drift")
        for n,v in upstream.items():q.write(receipt,"upstream/"+n,v)
        old,meta=native.stage.tfa_overlay(receipt/"binding",upstream)
        if old!={n[10:]:v for n,v in d.items() if n.startswith("effective/")}:
            raise ValueError("accepted effective TF-A drift")
        files=verify_overlay(old,delta)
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
        segs=linked(elf,binding)
        rx=segs[0][1]
        for literal in (b"NPS1_CONTROL_PROFILE v=1 freq=%u lives=%u seq=%u",b"NPS1_CONTROL_TICKS %s",
                        b"NPS1_CONTROL_PROFILE_INVALID"):
            if rx.count(literal)!=1:raise ValueError("linked diagnostic format absent")
        if not re.search(r"(?m)^\s*\d+:\s+[0-9a-f]+\s+\S+\s+OBJECT\s+GLOBAL\s+\S+\s+\d+\s+nps_control_stats$", (receipt/"readelf.txt").read_text()):
            raise ValueError("linked diagnostic accountant absent")
        rows=[]
        for i,(addr,v,flags) in enumerate(segs):
            name="bl31_load%d.bin"%i;q.write(receipt,"bl31_loads/"+name,v)
            rows.append({"name":name,"address":addr,"bytes":len(v),"flags":flags,"sha256":q.sha(v)})
        q.put_json(receipt,"bl31_inventory.json",{"loads":rows,"binding_sha256":pack.BINDING_SHA,
            "retained_boot_payloads":m["payloads"],"physical_authorized":False})
        delta_words=pack.machine_delta(elf,(receipt/"bl31_disassembly.txt").read_bytes(),d)
        q.put_json(receipt,"instruction_delta.json",delta_words)
        result.update(status=PASS,linked_instruction_words=delta_words["new_words"],
                      changed_instruction_words=delta_words["changed_words"],
                      binding_sha256=pack.BINDING_SHA)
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
    if out.parent!=base or not out.name.startswith("m08_control_snapshot_bl31_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh diagnostic BL31 evidence directory required")
    return build(base,out,a.cross)


if __name__=="__main__":raise SystemExit(main())
