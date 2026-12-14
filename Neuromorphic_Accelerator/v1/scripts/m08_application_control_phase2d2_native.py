#!/usr/bin/env python3
"""Offline Phase 2D.2 native BL31 review only; no loader or target access."""
import argparse
import json
import os
from pathlib import Path
import shutil
import re

import m08_application_control_phase2d2 as s
from m08_m085_boot_integration_review import find_archive

q=s.q
prior=s.prior
native=prior.candidate.native
pack=prior.candidate.pack
ROOT=q.ROOT
SELF="scripts/m08_application_control_phase2d2_native.py"
TEST="tests/test_m08_application_control_phase2d2_native.py"
ARCHIVE="original_control_phase2d2_bl31.tar.gz"
PASS="M08_PHASE2D2_BL31_NATIVE_REVIEW_ONLY"


def baseline(base,rev):
    phys=s.physical_receipt(find_archive(base,prior.ARCHIVE,s.PHYSICAL_SHA).read_bytes())
    raw=find_archive(base,prior.candidate.ARCHIVE,prior.PACK_SHA).read_bytes()
    if raw!=phys["accepted_"+prior.candidate.ARCHIVE]:
        raise ValueError("accepted Phase 2D.1 native drift")
    old_baseline=prior.baseline_bytes(base,rev)
    d,m,values,reference=prior.validate(raw,rev,old_baseline)
    if (m!=json.loads(phys["manifest.json"]) or phys["binding/binding.json"]!=d["binding/binding.json"]
        or phys[q.RUNNER]!=d[q.RUNNER] or phys["verified_bundle/"+q.BIT]!=d[q.BIT]
        or any(phys["verified_bundle/payloads/"+n]!=v for n,v in values.items())):
        raise ValueError("accepted Phase 2D.1 matched bundle")
    for row in m["payloads"]:
        if "address" in row and phys["ddr_readbacks/"+row["name"]]!=values[row["name"]]:
            raise ValueError("accepted readback "+row["name"])
    guards=dict(old_baseline[-1])
    if len(guards)!=7 or any(phys.get(n)!=v for n,v in guards.items()):
        raise ValueError("prior consumed guard drift")
    g=q.exact((base/prior.ATTEMPT).read_bytes(),s.GUARD_SHA,"consumed Phase 2D.1 guard")
    if g!=phys["attempt.json"]:
        raise ValueError("Phase 2D.1 guard drift")
    guards["consumed_phase2d_attempt.json"]=g
    return phys,raw,d,m,guards


def linked(elf,binding):
    segs=native.load_segments(elf,0x1000,0,0x200000)
    # Retain the same staged geometry for the first candidate. Any growth is
    # preserved as refusal evidence and requires separate memory review.
    if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,61440,5),(0x10000,126976,6)]:
        raise ValueError("Phase 2D.2 LOAD geometry; independent review required")
    desc=pack.previous.descriptor(binding["binding"],prior.BINDING_SHA)
    table=pack.boot_table(binding["binding"])
    if (binding["binding_sha256"]!=prior.BINDING_SHA or len(table)!=192 or
            segs[0][1].count(table)!=1 or segs[0][1].count(desc)!=1):
        raise ValueError("retained linked binding or boot table")
    return segs


def build(base,out,cross):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",bl31_built=False,loader_created=False,board_access=False,
        physical_release=False,boot_authorized=False,arm_authorized=False,linux_rebuilt=False,
        bitstream_created=False,pmu_rebuilt=False,fsbl_rebuilt=False,coalescing_used=False,
        exchanges_per_live=96,ordered_reads_per_poll=1)
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        phys,raw,d,m,guards=baseline(base,rev)
        sources={n[7:]:v for n,v in phys.items() if n.startswith("inputs/")}
        if len(sources)!=171:
            raise ValueError("accepted physical input extent")
        for n,v in sources.items():
            if v!=q.git_bytes(s.PHYSICAL_OWNER,n) or v!=q.git_bytes(rev,n) or v!=(ROOT/n).read_bytes():
                raise ValueError("accepted physical source drift "+n)
        for n in (s.SELF,s.TEST,SELF,TEST):
            if n in sources:
                raise ValueError("duplicate source "+n)
            v=(ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n):
                raise ValueError("uncommitted source "+n)
            sources[n]=v
        for n,v in sources.items():q.write(receipt,"inputs/"+n,v)
        for n,v in guards.items():q.write(receipt,n,v)
        q.write(receipt,"accepted_"+prior.candidate.ARCHIVE,raw)
        q.put_json(receipt,"accepted_inputs.json",dict(physical_sha256=s.PHYSICAL_SHA,
            physical_guard_sha256=s.GUARD_SHA,prior_package_sha256=prior.PACK_SHA))
        for n in ("binding/binding.json","binding/m08_application_package.h","boot_layout.json"):
            q.write(receipt,n,d[n])
        original=d["effective/"+s.IPI];candidate=s.specialize(original)
        q.write(receipt,"source_original/"+s.IPI,original)
        q.write(receipt,"source_candidate/"+s.IPI,candidate)
        q.write(receipt,"source_differential.txt",s.differential(original,candidate))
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
        # The immutable vendor revision is also the authority for the volatile
        # MMIO read implementation; preserve actual bytes for native review.
        mmio=(src/"include/lib/mmio.h").read_bytes()
        q.write(receipt,"review/mmio.h",mmio)
        if not re.search(rb"mmio_read_32\s*\([^)]*\)\s*\{[^}]*volatile[^}]*\}",mmio,re.S):
            raise ValueError("volatile MMIO implementation not established")
        files={n[10:]:v for n,v in d.items() if n.startswith("effective/")}
        if files[s.IPI]!=original:
            raise ValueError("accepted effective IPI drift")
        files[s.IPI]=candidate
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
            raise ValueError("native build or effective source drift")
        tfa.command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
        tfa.command([cross+"objdump","-d",receipt/"bl31.elf"],out,receipt/"bl31_disassembly.txt")
        segs=linked(elf,json.loads(d["binding/binding.json"]))
        if segs[1][1]!=d["bl31_loads/bl31_load1.bin"]:
            raise ValueError("Phase 2D.2 RW drift; independent review required")
        rows=[]
        for i,(addr,v,flags) in enumerate(segs):
            name="bl31_load%d.bin"%i;q.write(receipt,"bl31_loads/"+name,v)
            rows.append(dict(name=name,address=addr,bytes=len(v),flags=flags,sha256=q.sha(v)))
        q.put_json(receipt,"bl31_inventory.json",dict(loads=rows,binding_sha256=prior.BINDING_SHA,
            retained_boot_payloads=m["payloads"],physical_authorized=False))
        listing=(receipt/"bl31_disassembly.txt").read_bytes()
        delta=pack.machine_delta(elf,listing,d)
        q.put_json(receipt,"instruction_delta.json",delta)
        if delta["old_words"]!=10919 or not delta["changed_words"]:
            raise ValueError("no actual instruction delta or baseline mismatch")
        # Require the actual exchange symbol and no generic poll call in its body.
        fn=re.search(rb"(?ms)^[0-9a-f]+ <m085_test3_exchange_fixed>:\n(.*?)(?=^[0-9a-f]+ <|\Z)",listing)
        if not fn or b"<ipi_mb_enquire_status>" in fn.group(1):
            raise ValueError("native polling specialization not visible")
        q.write(receipt,"review/exchange_disassembly.txt",fn.group())
        result.update(status=PASS,linked_instruction_words=delta["new_words"],
            changed_instruction_words=delta["changed_words"],binding_sha256=prior.BINDING_SHA)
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
    p.add_argument("--out",type=Path,required=True);p.add_argument("--cross",default="aarch64-linux-gnu-")
    a=p.parse_args();base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_control_phase2d2_bl31_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh Phase 2D.2 BL31 evidence directory required")
    return build(base,out,a.cross)


if __name__=="__main__":raise SystemExit(main())
