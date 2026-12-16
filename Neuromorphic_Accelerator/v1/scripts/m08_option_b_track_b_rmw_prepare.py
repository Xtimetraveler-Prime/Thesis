#!/usr/bin/env python3
"""Rebuild only BL31 for the repaired Track B binding; offline loader review."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import shutil

import m08_option_b_track_b_rmw_compatibility as c
import m08_option_b_track_b_tfa_native as n
import m08_option_b_track_b_native_pack as p

q=n.q
SELF="scripts/m08_option_b_track_b_rmw_prepare.py"
TEST="tests/test_m08_option_b_track_b_rmw_prepare.py"
INPUTS=tuple(dict.fromkeys((*p.INPUTS,*n.INPUTS,c.SELF,c.TEST,SELF,TEST)))
COMPAT=("9e16312e3ffcac80e805ae0dc168a450cce6bbcf85fbfb91b1c846e02bd35152",8130,4)
BINDING="f0f37dfe48ae05e052b39ad25fe53c699d2117f303ed16bc2bcabfefff4f4e54"
COMPAT_REV="8cdb2bd4b4ea5275aad4bcef3f57a1548dcaf699"
PASS="M08_OPTION_B_TRACK_B_RMW_OFFLINE_PREP_ONLY"
ARCHIVE="original_option_b_track_b_rmw_prepare.tar.gz"


def admission(compat,export,pack,replay,rev):
    observed=c.records(compat,COMPAT)
    c.require(observed["owner_revision.txt"].decode().strip()==COMPAT_REV,"compatibility revision")
    for name in (c.SELF,c.TEST):
        c.require(observed["inputs/"+name]==q.git_bytes(COMPAT_REV,name)==q.git_bytes(rev,name)==(q.ROOT/name).read_bytes(),"compatibility source drift")
    actual=c.audit(export,pack,replay)
    report=json.loads(observed["result.json"])
    c.require(report["status"]==c.PASS and all(report[k]==v for k,v in actual.items())
              and actual["candidate_binding_sha256"]==BINDING,"compatibility replay")
    c.require(all(report[k] is False for k in ("physical_authorized","board_access","boot_authorized","arm_authorized","physical_release","rebuild_performed")),"compatibility scope")
    e=c.records(export,c.EXPORT);pk=c.records(pack,c.PACK)
    cap=c.records(pk["accepted_original_capture_review.tar.gz"],c.CAP)
    native=c.records(cap["accepted_original_tfa_native.tar.gz"],c.NATIVE)
    protected=c.records(native["accepted_original_protected_fsbl.tar.gz"],c.PROTECTED)
    return actual,e,pk,cap,native,protected


def binding_header(actual,native,protected):
    old=json.loads(native["binding/binding.json"])["binding"]
    new=actual["candidate_binding"]
    payloads={key:native["payloads/"+name] for key,name in n.PAYLOADS.items()}
    header,binding,digest=n.package_header(payloads,new["outer_sha256"],c.sha(protected["m08_option_b_workload.h"]))
    old_header,old_binding,old_digest=n.package_header(payloads,old["outer_sha256"],old["workload_header_sha256"])
    c.require(old_header==native["binding/m08_option_b_package.h"] and old_binding==old
              and old_digest==actual["old_binding_sha256"],"old binding reconstruction")
    c.require(binding==new and digest==BINDING and digest!=old_digest,"new binding reconstruction")
    return header,binding,digest


def rebind_runner(old_runner,old_manifest,old_bundle,new_values):
    """Exact accepted runner; change only bit hash and two BL31 rows."""
    text=old_runner.decode("ascii")
    bit=new_values["nbo1_option_b.bit"]
    c.require(c.sha(old_runner)==old_manifest["runner_sha256"] and
              c.sha(old_bundle[q.BIT])==c.OLD_BIT and c.sha(bit)==c.NEW_BIT,"runner/bit identity")
    text=p.once(text,"m085_check_file $bit %d %s"%(len(old_bundle[q.BIT]),c.OLD_BIT),
                "m085_check_file $bit %d %s"%(len(bit),c.NEW_BIT))
    rows=[]
    old_rows={r["name"]:r for r in old_manifest["payloads"]}
    c.require(len(old_manifest["payloads"])==8 and set(old_rows)==set(p.NAMES),"old loader set")
    for name,key in p.NAMES.items():
        old=old_rows[name];raw=new_values[key];prior=old_bundle["payloads/"+name]
        c.require((len(prior),c.sha(prior),old.get("address"))==(old["bytes"],old["sha256"],p.ADDR[name]),"old loader payload identity")
        c.require(len(raw)==len(prior),"staging extent changed: "+name)
        if name.startswith("bl31_load"):
            text=p.once(text,"%s %d %s"%(name,len(prior),c.sha(prior)),
                        "%s %d %s"%(name,len(raw),c.sha(raw)))
        else:
            c.require(raw==prior,"unapproved payload drift: "+name)
        row=dict(old,sha256=c.sha(raw))
        rows.append(row)
    release="mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"
    c.require(text.count(release)==1 and text.index(release)<text.index("    nbo1_wait $uart\n")
              and c.OLD_BIT not in text,"release boundary or stale bit")
    c.require(sum(r["bytes"] for r in rows if "address" in r)==p.DDR_BYTES,"DDR extent")
    return text.encode("ascii"),rows


def build(base,out,args):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",physical_release=False,physical_authorized=False,board_access=False,
        boot_authorized=False,arm_authorized=False,attempt_reserved=False,bl31_built=False,
        fsbl_rebuilt=False,pmu_rebuilt=False,linux_rebuilt=False,bitstream_created=False,
        inventory_created=False,loader_derived=False,xsdb_smoke_pass=False)
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            raw=(q.ROOT/name).read_bytes()
            c.require(raw==q.git_bytes(rev,name),"uncommitted source "+name)
            q.write(receipt,"inputs/"+name,raw)
        raw={key:getattr(args,key).read_bytes() for key in ("compat","export","pack","replay")}
        actual,e,pk,cap,prior,protected=admission(raw["compat"],raw["export"],raw["pack"],raw["replay"],rev)
        for key,value in raw.items():
            q.write(receipt,"originals/"+key+(".json" if key=="replay" else ".tar.gz"),value)
        header,binding,digest=binding_header(actual,prior,protected)
        q.write(receipt,"binding/m08_option_b_package.h",header)
        q.put_json(receipt,"binding/binding.json",dict(binding=binding,binding_sha256=digest))
        q.put_json(receipt,"compatibility_replay.json",actual)
        # Clone the identical accepted vendor Git revision, not a modified build tree.
        source,_=n.fs.prior.accepted_tfa(base,receipt)
        c.require((receipt/"accepted_qualified_tfa.tar.gz").read_bytes()==prior["accepted_qualified_tfa.tar.gz"],"vendor TF-A original drift")
        cross=args.cross
        for tool in ("git","make","cc",cross+"gcc",cross+"readelf",cross+"objdump","tclsh","xsdb"):
            c.require(shutil.which(tool),"missing tool "+tool)
        exe=out/"option_b_lifetime_test"
        n.tfa.command(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic",
            "-I",q.ROOT/n.FW,q.ROOT/n.C_TEST,"-o",exe],out,receipt/"lifetime_compile.txt")
        n.tfa.command([exe],out,receipt/"lifetime_test.txt")
        c.require("M08_OPTION_B_TRACK_B_LIFETIME_PASS live=96 fault_positions=192" in
                  (receipt/"lifetime_test.txt").read_text().splitlines(),"lifetime callback test")
        src=out/"tfa"
        n.tfa.command(["git","clone","--no-hardlinks","--no-checkout",source,src],out,receipt/"clone.txt")
        n.tfa.command(["git","checkout","--detach",n.tfa.REV],src,receipt/"checkout.txt")
        pins={**n.tfa.PINS,**n.fs.prior.EXTRA_PINS,n.fs.prior.PLATFORM:n.stage.PLATFORM_PIN}
        upstream=n.stage.check_checkout(src,n.tfa.REV,pins)
        c.require(upstream=={k[9:]:v for k,v in prior.items() if k.startswith("upstream/")},"vendor source drift")
        for name,value in upstream.items():q.write(receipt,"upstream/"+name,value)
        files,meta=n.tfa_overlay(header,binding,digest,upstream)
        old_files={k[10:]:v for k,v in prior.items() if k.startswith("effective/")}
        c.require(set(files)==set(old_files) and {k for k in files if files[k]!=old_files[k]}==
                  {n.PKG+"/m08_option_b_package.h"},"effective firmware changed beyond binding")
        q.put_json(receipt,"lifetime_scope.json",n.overlay_scope(files))
        q.put_json(receipt,"overlay.json",meta)
        for name,value in files.items():
            q.write(receipt,"effective/"+name,value)
            target=src/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(value)
        env=dict(os.environ)
        for key in ("MAKEFLAGS","MFLAGS","MAKEOVERRIDES"):env.pop(key,None)
        n.tfa.command([cross+"gcc","--version"],out,receipt/"compiler.txt")
        c.require((receipt/"compiler.txt").read_bytes()==prior["compiler.txt"],"compiler differs from accepted build")
        n.tfa.command(["make","-j2","PLAT=zynqmp","DEBUG=1","SPD=none","ZYNQMP_WDT_RESTART=0",
            "ZYNQMP_CONSOLE=cadence1","CONSOLE_RUNTIME=cadence1","CUSTOM_PKG_PATH="+n.PKG,
            "CROSS_COMPILE="+cross,"bl31"],src,receipt/"build.txt",env)
        builddir=src/"build/zynqmp/debug/bl31"
        for name in ("bl31.elf","bl31.map"):q.write(receipt,name,(builddir/name).read_bytes())
        elf=(receipt/"bl31.elf").read_bytes()
        result.update(bl31_built=True,bl31_sha256=c.sha(elf),bl31_bytes=len(elf))
        c.require(n.build_log_ok((receipt/"build.txt").read_text()) and
                  all((src/name).read_bytes()==value for name,value in files.items()),"native build/source evidence")
        n.tfa.command([cross+"readelf","-h","-lW","-sW",receipt/"bl31.elf"],out,receipt/"readelf.txt")
        n.tfa.command([cross+"objdump","-d",receipt/"bl31.elf"],out,receipt/"bl31_disassembly.txt")
        d=dict(protected)
        d["application_candidate.dtb"]=prior["payloads/application_candidate.dtb"]
        values,inventory=n.inventory(d,e["nbo1_option_b.bit"],binding,elf)
        count=n.old.code_words(elf,(receipt/"bl31_disassembly.txt").read_bytes())
        load=b"".join(values[k] for k in ("bl31_load0.bin","bl31_load1.bin"))
        c.require(count>0 and b"NBO1 boot payload hashes verified; ARM not yet attempted" in load and
                  b"NBO1 op=%u rc=%d state=%u seq=%u" in load and
                  bytes.fromhex(actual["old_binding_sha256"]) not in load,"linked code/binding markers")
        q.put_json(receipt,"linked_binding.json",n.linked_tables(values["bl31_load0.bin"],binding))
        for name,value in values.items():q.write(receipt,"payloads/"+name,value)
        q.put_json(receipt,"payload_inventory.json",inventory)
        result.update(inventory_created=True,binding_sha256=digest,linked_instruction_words=count,
                      exchanges_per_live=96)
        aligned=p.aligned_values(values,inventory)
        old_manifest=json.loads(pk["manifest.json"])
        old_bundle={k[17:]:v for k,v in pk.items() if k.startswith("candidate_bundle/")}
        runner,rows=rebind_runner(pk[q.RUNNER],old_manifest,old_bundle,aligned)
        q.write(receipt,q.RUNNER,runner);q.syntax_check(runner,receipt)
        q.write(receipt,"candidate_bundle/"+q.BIT,aligned["nbo1_option_b.bit"])
        for name,key in p.NAMES.items():q.write(receipt,"candidate_bundle/payloads/"+name,aligned[key])
        manifest=dict(old_manifest,profile="NBO1_TRACK_B_RMW_COLD_CORRECTNESS_PILOT_OFFLINE_ONLY",
            owner_revision=rev,compatibility_sha256=COMPAT[0],historical_pack_sha256=c.PACK[0],
            historical_native_sha256=c.NATIVE[0],native_sha256=c.sha(elf),binding_sha256=digest,
            bitstream_sha256=c.NEW_BIT,runner_sha256=c.sha(runner),payloads=rows,
            original_runner_sha256=old_manifest["runner_sha256"],trained_replay_verified=True)
        q.put_json(receipt,"manifest.json",manifest)
        # Oracle is preserved outside the candidate bundle.
        q.write(receipt,"host_only_expected_capture.bin",cap["host_only_expected_capture.bin"])
        result.update(loader_derived=True,runner_sha256=c.sha(runner),debugger_staging_bytes=p.DDR_BYTES)
        with (receipt/"xsdb_smoke.log").open("x") as log,contextlib.redirect_stdout(log):
            c.require(p.host.check_xsdb()==0,"offline XSDB terminal smoke")
        result.update(status=PASS,xsdb_smoke_pass=True,manifest_sha256=c.sha((receipt/"manifest.json").read_bytes()))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        for name in ("bl31.elf","bl31.map"):
            path=out/"tfa/build/zynqmp/debug/bl31"/name
            if path.is_file() and not (receipt/name).exists():q.write(receipt,name,path.read_bytes())
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2));print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("compat","export","pack","replay","out"):ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    args=ap.parse_args();base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=args.out.resolve(strict=True)
    if args.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_option_b_track_b_rmw_prepare_") or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh M08 output required")
    for key in ("compat","export","pack","replay"):
        path=getattr(args,key)
        if path.is_symlink() or not path.is_file():ap.error("original regular file required: "+key)
    return build(base,out,args)


if __name__=="__main__":raise SystemExit(main())
