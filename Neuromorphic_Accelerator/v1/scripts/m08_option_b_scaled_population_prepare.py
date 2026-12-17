#!/usr/bin/env python3
"""Rebuild BL31 and derive timed scaled population loader; offline only."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import m08_option_b_track_b_rmw_preflight as f
import m08_option_b_stage_scaled_population as stage
import m08_option_b_timed_capture as timed
import m08_option_b_population_loader as loader

import m08_option_b_track_b_rmw_compatibility as c
import m08_option_b_track_b_tfa_native as n
import m08_option_b_track_b_native_pack as p

q=n.q
SELF="scripts/m08_option_b_scaled_population_prepare.py"
TEST="tests/test_m08_option_b_scaled_population_prepare.py"
INPUTS=tuple(dict.fromkeys((*f.INPUTS,*stage.INPUTS,SELF,TEST,
    "scripts/m08_option_b_build_scaled_population_linux.py",
    "scripts/m08_option_b_track_b_population_oracle.py",
    "scripts/m08_option_b_timed_capture.py","scripts/m08_option_b_population_loader.py")))
LINUX=("e70af1384798004c11b886495eed90d8422ed67804326561f8d912f6e71edc80",11193061,84)
LINUX_REV="47e5607b31a582fc42a79ac722dc7712b8df7c2f"
ORACLE="46946fa4b3f4b339f6df2df9da8f947fd94bfa5fe223aeb8f99978828a986906"
COMPACT="9ae08e7f08e3361970a80808f6cbeb6126885e9fbe54184b49d2e51fd2f7cb97"
HEADER="4a0b2e54579d14187d2408f43404889b28224261919e8f2d92e419338a16f54e"
PASS="M08_OPTION_B_SCALED_POPULATION_OFFLINE_PREP_ONLY"
ARCHIVE="original_option_b_scaled_population_prepare.tar.gz"
DDR_BYTES=7901812


def accepted_linux(raw,rev):
    d=c.records(raw,LINUX)
    c.require(d["owner_revision.txt"].decode().strip()==LINUX_REV,"Linux revision")
    names=("scripts/m08_option_b_build_scaled_population_linux.py",*stage.INPUTS)
    c.require({k[7:] for k in d if k.startswith("inputs/")}==set(names),"Linux source set")
    for name in names:
        c.require(d["inputs/"+name]==q.git_bytes(LINUX_REV,name)==q.git_bytes(rev,name)==(q.ROOT/name).read_bytes(),"Linux source drift "+name)
    r=json.loads(d["result.json"])
    c.require(r["status"]=="M08_OPTION_B_SCALED_POPULATION_LINUX_BUILD_ONLY_PASS" and r["linux_built"] is True
              and all(r[k] is False for k in ("physical_authorized","board_access","vivado_run","owner_enabled","dt_enabled","console_route_final","bl31_built")),"Linux scope")
    c.require(stage.check_symbols(d["owner_readelf.txt"].decode(),1000)==json.loads(d["owner_symbols.json"])
              and b"trace_rows" not in d["vmlinux_readelf.txt"],"linked population extent")
    c.require(d["linux_Image_padded.bin"]==d["Image"]+bytes(7667712-len(d["Image"])),"Image padding")
    c.require(c.sha(d["effective/drivers/misc/nbo1_option_b/m08_option_b_workload.h"])==HEADER,"workload header")
    return d


def oracle_compact(raw):
    c.require(c.sha(raw)==ORACLE,"exact independently computed population oracle required")
    report=json.loads(raw)
    rows=report["rows"]
    compact=b"".join(struct.pack("<17I",r["frame"],r["prediction"],*r["counts"],1,r["read_bursts"],r["write_bursts"],r["axi_bytes"],0) for r in rows)
    c.require(len(compact)==69632 and c.sha(compact)==COMPACT,"compact oracle identity")
    return compact


def derive_runner(prior,values,inv):
    m=json.loads(prior["manifest.json"])
    text=prior[q.RUNNER].decode("ascii")
    c.require(c.sha(text.encode())==f.RUNNER and c.sha(values["nbo1_option_b.bit"])==c.NEW_BIT,"runner/bit")
    dt=values["application_candidate.dtb"]
    c.require(struct.unpack_from(">II",dt)==(0xd00dfeed,len(dt)),"FDT extent")
    aligned=dict(values,**{"application_candidate.dtb":dt+bytes((-len(dt))%4)})
    old={r["name"]:r for r in m["payloads"]}
    rows=[];spans=[]
    for name,key in p.NAMES.items():
        a=old[name];v=aligned[key];raw=values[key]
        c.require(a.get("address")==p.ADDR[name] and inv["artifacts"][key]==dict(bytes=len(raw),sha256=c.sha(raw)),"payload identity")
        if p.ADDR[name] is not None:
            matches=[r for r in inv["staged_extents"] if r["name"]==key]
            c.require(len(matches)==1 and all(matches[0][k]==v for k,v in dict(address=p.ADDR[name],bytes=len(raw),sha256=c.sha(raw)).items()) and len(v)%4==0,"DDR extent")
            spans.append((p.ADDR[name],p.ADDR[name]+len(v)))
        if name in ("pmufw.elf","fsbl.elf","bl33_load0.bin"):
            c.require(v==prior["candidate_bundle/payloads/"+name],"reused binary drift")
        text=p.once(text,f'{name} {a["bytes"]} {a["sha256"]}',f"{name} {len(v)} {c.sha(v)}")
        rows.append(dict(a,bytes=len(v),sha256=c.sha(v)))
    spans.sort()
    c.require(len(spans)==6 and all(a[1]<=b[0] for a,b in zip(spans,spans[1:])) and all(b<=0x7fe00000 for a,b in spans),"DDR span policy")
    c.require(sum(b-a for a,b in spans)==DDR_BYTES,"DDR staging bytes")
    a=text.index("# NBO1 UART-only gate.");b=text.index("proc m085_run {} {",a)
    g=text[a:b]
    for old,new in (
        ("{M08_OPTION_B_OWNER terminal rc=0 frames=1 capture=1 retained=1}","{"+loader.TIMING+"} {M08_OPTION_B_OWNER terminal rc=0 frames=1024 capture=1 retained=1}"),
        ("$b >= [string first {M08_OPTION_B_OWNER terminal} $text]","$b >= [string first {"+loader.TIMING+"} $text]"),
        ("$end-$begin!=9850","$end-$begin!=1345"),("1260616-$count","172032-$count"),("$count!=1260616","$count!=172032"),
        ("+240000","+1200000"),("    set text [string map",'    if {[string length $text]>524288} {error "NBO1 UART extent"}\n    set text [string map'),
        ("        set text [m085_uart $uart]",'        if {[file size $uart]>524288} {error "NBO1 UART extent; power off"}\n        set text [m085_uart $uart]')):
        g=p.once(g,old,new)
    text=text[:a]+g+text[b:]
    text=p.once(text,"# M08.6 distinct NBO1 Track B correctness-only candidate, XSDB 2025.2.","# M08.6 scaled timed population candidate; offline qualification only.")
    release="mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"
    c.require(text.count(release)==1 and text.index(release)<text.index("    nbo1_wait $uart\n"),"single release")
    return text.encode(),rows,g,aligned


def population_binding(prior,linux,receipt):
    # Exact old protected receipt, new disabled DT has the same vendor layout.
    old=c.records(prior["originals/pack.tar.gz"],c.PACK)
    cap=c.records(old["accepted_original_capture_review.tar.gz"],c.CAP)
    native=c.records(cap["accepted_original_tfa_native.tar.gz"],c.NATIVE)
    protected=c.records(native["accepted_original_protected_fsbl.tar.gz"],c.PROTECTED)
    base=c.records(protected["accepted_original_boot_inputs.tar.gz"],c.BASELINE)
    c.require(linux["application_disabled.dtb"]==base["application_disabled.dtb"],"disabled DT drift")
    original=prior["payloads/application_candidate.dtb"]
    parse=n.fs.b.a.parse
    nodes,res,cpu=parse(original)
    nodes["/chosen"]["linux,initrd-end"]=struct.pack(">II",0,0x06200000+len(linux["initramfs.cpio"]))
    path=receipt/"application_candidate.dtb";q.write(receipt,path.name,original)
    subprocess.run(["fdtput","-t","x",str(path),"/chosen","linux,initrd-end","0",format(0x06200000+len(linux["initramfs.cpio"]),"x")],check=True)
    dt=path.read_bytes()
    c.require(parse(dt)==(nodes,res,cpu) and len(dt)==len(original),"DT semantic delta")
    mem,reserved=n.fs.b.linux.validate_dt(linux["application_disabled.dtb"])
    plan=n.fs.b.a.layout(linux["Image"],dt,linux["initramfs.cpio"])
    c.require(plan["kernel_entry"]==0x02000000 and plan["image_size"]==len(linux["linux_Image_padded.bin"]),"kernel extent")
    used=dict(kernel=(plan["kernel_entry"],plan["kernel_entry"]+plan["image_size"]),dt=plan["dt"],initrd=plan["initrd"],bl33=plan["bl33"])
    n.fs.b.a.validate_ranges(used,mem,reserved)
    n.fs.b.a.validate_ranges({k:(lo,(hi+4095)&~4095) for k,(lo,hi) in used.items()},mem,reserved)
    d=dict(protected)
    for k in ("Image","linux_Image_padded.bin","initramfs.cpio","bl33.bin","bl33.elf"):
        d[k]=linux[k]
    d["application_candidate.dtb"]=dt
    old_binding=json.loads(prior["binding/binding.json"])["binding"]
    header,binding,digest=n.package_header({k:d[v] for k,v in n.PAYLOADS.items()},old_binding["outer_sha256"],HEADER)
    c.require(binding["hidden"]==1000 and binding["trace"]==1 and digest!=f.prep.BINDING,"population binding")
    q.put_json(receipt,"candidate_boot_layout.json",dict(plan=plan,used=used,memory=mem,reserved=reserved))
    return d,header,binding,digest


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
        prior_raw=args.prepare.read_bytes()
        prior,*_=f.validate(prior_raw,rev)
        linux_raw=args.linux.read_bytes();linux=accepted_linux(linux_raw,rev)
        oracle_raw=args.oracle.read_bytes();compact=oracle_compact(oracle_raw)
        q.write(receipt,"accepted_pilot_prepare.tar.gz",prior_raw)
        q.write(receipt,"accepted_population_linux.tar.gz",linux_raw)
        q.write(receipt,"host_only_population_oracle.json",oracle_raw)
        q.write(receipt,"host_only_expected_compact.bin",compact)
        d,header,binding,digest=population_binding(prior,linux,receipt)
        q.write(receipt,"binding/m08_option_b_package.h",header)
        q.put_json(receipt,"binding/binding.json",dict(binding=binding,binding_sha256=digest))
        # Clone the identical accepted vendor Git revision, not a modified build tree.
        source,_=n.fs.prior.accepted_tfa(base,receipt)
        c.require((receipt/"accepted_qualified_tfa.tar.gz").read_bytes()==prior["accepted_qualified_tfa.tar.gz"],"vendor TF-A original drift")
        cross=args.cross
        for tool in ("git","make","cc",cross+"gcc",cross+"readelf",cross+"objdump","tclsh","xsdb","fdtput"):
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
        values,inventory=n.inventory(d,prior["payloads/nbo1_option_b.bit"],binding,elf)
        count=n.old.code_words(elf,(receipt/"bl31_disassembly.txt").read_bytes())
        load=b"".join(values[k] for k in ("bl31_load0.bin","bl31_load1.bin"))
        c.require(count>0 and b"NBO1 boot payload hashes verified; ARM not yet attempted" in load and
                  b"NBO1 op=%u rc=%d state=%u seq=%u" in load and
                  bytes.fromhex(f.prep.BINDING) not in load,"linked code/binding markers")
        q.put_json(receipt,"linked_binding.json",n.linked_tables(values["bl31_load0.bin"],binding))
        for name,value in values.items():q.write(receipt,"payloads/"+name,value)
        q.put_json(receipt,"payload_inventory.json",inventory)
        result.update(inventory_created=True,binding_sha256=digest,linked_instruction_words=count,
                      exchanges_per_live=96)
        runner,rows,gate,aligned=derive_runner(prior,values,inventory)
        q.write(receipt,q.RUNNER,runner);q.syntax_check(runner,receipt)
        q.write(receipt,"population_uart_gate.tcl",gate.encode())
        q.write(receipt,"candidate_bundle/"+q.BIT,aligned["nbo1_option_b.bit"])
        for name,key in p.NAMES.items():q.write(receipt,"candidate_bundle/payloads/"+name,aligned[key])
        manifest=dict(profile="NBO1_TRACK_B_SCALED_TIMED_POPULATION_OFFLINE_ONLY",owner_revision=rev,
            pilot_prepare_sha256=f.PIN[0],linux_sha256=LINUX[0],oracle_sha256=ORACLE,compact_sha256=COMPACT,
            native_sha256=c.sha(elf),binding_sha256=digest,bitstream_sha256=c.NEW_BIT,runner_sha256=c.sha(runner),
            payloads=rows,debugger_staging_bytes=DDR_BYTES,capture_bytes=86016,frames=1024,trace_cap=1,trace_mode=0,
            physical_release=False,physical_authorized=False,boot_authorized=False,arm_authorized=False,
            expected_outputs_staged=False,timing_measured=False)
        q.put_json(receipt,"manifest.json",manifest)
        result.update(loader_derived=True,runner_sha256=c.sha(runner),debugger_staging_bytes=DDR_BYTES)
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
    for name in ("prepare","linux","oracle","out"):ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--cross",default="aarch64-linux-gnu-")
    args=ap.parse_args();base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=args.out.resolve(strict=True)
    if args.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_option_b_scaled_population_prepare_") or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh M08 output required")
    for key in ("prepare","linux","oracle"):
        path=getattr(args,key)
        if path.is_symlink() or not path.is_file():ap.error("original regular file required: "+key)
    return build(base,out,args)


if __name__=="__main__":raise SystemExit(main())
