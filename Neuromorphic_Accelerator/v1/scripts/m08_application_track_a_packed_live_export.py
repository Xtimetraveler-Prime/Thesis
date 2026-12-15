#!/usr/bin/env python3
"""Export exact accepted packed-live checkpoint and prepare binding inputs.
No synthesis, reroute, Linux/firmware build or physical authorization.
"""
import argparse
import copy
import json
from pathlib import Path
import shutil
import zipfile

import m08_application_track_a_packed_live_native as packed
import m08_application_track_a_trace_off_export as previous
import m08_application_track_a_trace_off_physical as live
from m08_m085_boot_integration_review import find_archive

n=previous.n
ex=previous.ex
boot=previous.boot
prior=previous.prior
q=previous.q
ROOT=q.ROOT
SELF="scripts/m08_application_track_a_packed_live_export.py"
TEST="tests/test_m08_application_track_a_packed_live_export.py"
OWNER="eb4f1b29321a901fc735009492bfbf973d6d9991"
ROUTE_SHA="4ae26fbc319d6a392abe03ca7b315bc77d7eee96e2d548d49473b341b5f00e20"
LINUX_SHA="01acfdc73eb9ebb707b2a2d2121a7e4f34c099d6b28b6257de09105dbb60efb7"
DCP_SHA="47fc0be1b4c8264d885eed627d92034004237fa1a6520c7d58da35c3b355d4d7"
DCP_BYTES=10299695
HWH_SHA="c8d059eb07c3463fc0c4bdd9b4de501b56f64c9b6df7060fb1768e36204e31b3"
IMAGE_SHA="77db12c00083f9dd51406d8c50343ab628f13d244a81d6e4604781b921d28f6e"
HEADER_SHA=previous.HEADER_SHA
EXPORT_TCL_BLOB=previous.EXPORT_TCL_BLOB
ROUTE_ARCHIVE="original_track_a_packed_live_route.tar.gz"
LINUX_ARCHIVE="original_track_a_packed_live_linux.tar.gz"
ARCHIVE="original_track_a_packed_live_export.tar.gz"
PASS="M08_TRACK_A_PACKED_LIVE_EXPORT_BINDING_INPUTS_REVIEW_ONLY"
INPUTS=tuple(dict.fromkeys((SELF,TEST,*previous.INPUTS,packed.SELF,packed.TEST,
    "scripts/m08_application_track_a_packed_live.py","tests/test_m08_application_track_a_packed_live.py",
    previous.SELF,previous.TEST,live.SELF,live.TEST,"scripts/m08_application_track_a_trace_off_pack.py")))


def verify_receipts(route_raw,linux_raw,rev):
    rd=q.records(q.exact(route_raw,ROUTE_SHA,"accepted packed-live route",923890))
    ld=q.records(q.exact(linux_raw,LINUX_SHA,"accepted packed-live Linux",7203539))
    for d,count,mode,marker in ((rd,129,"route",packed.ROUTE_PASS),(ld,94,"linux",packed.LINUX_PASS)):
        if len(d)!=count or d["owner_revision.txt"].decode().strip()!=OWNER:
            raise ValueError("receipt identity")
        inputs={k[7:]:v for k,v in d.items() if k.startswith("inputs/")}
        if len(inputs)!=43:
            raise ValueError("source set")
        for k,v in inputs.items():
            if v!=q.git_bytes(OWNER,k) or v!=q.git_bytes(rev,k) or v!=(ROOT/k).read_bytes():
                raise ValueError("receipt source drift "+k)
        r=json.loads(d["result.json"])
        if r["mode"]!=mode or r["status"]!=marker or any(r.get(k) is not False for k in
            ("physical_authorized","board_access","bitstream_created","firmware_binding")):
            raise ValueError("receipt status")
        expected={"physical_sha256":packed.opt.BASELINE_PHYSICAL_SHA,
            "physical_guard_sha256":packed.GUARD_SHA,"route_sha256":previous.ROUTE_SHA,
            "linux_sha256":previous.LINUX_SHA,"source_revision":packed.SOURCE_REV}
        if json.loads(d["accepted_inputs.json"])!=expected:
            raise ValueError("receipt provenance")
    for prefix in ("inputs/","candidate/"):
        if {k:v for k,v in rd.items() if k.startswith(prefix)}!={k:v for k,v in ld.items() if k.startswith(prefix)}:
            raise ValueError("cross-receipt mismatch "+prefix)
    if rd["source_manifest.json"]!=ld["source_manifest.json"]:
        raise ValueError("source manifest mismatch")
    meta=json.loads(rd["source_manifest.json"])
    if (meta["profile"]!=packed.PROFILE or meta["normal_abi"]!=packed.opt.NORMAL_ABI or
        meta["traffic"]!=packed.opt.traffic() or meta["capture_bytes"]!=86016 or
        any(meta.get(k) is not False for k in ("hardware_trace","capture_trace","physical_authorized","timing_instrumentation_changed"))):
        raise ValueError("source profile")
    if meta["candidate_sha256"]!={k[10:]:q.sha(v) for k,v in rd.items() if k.startswith("candidate/")}:
        raise ValueError("candidate hashes")
    for name in packed.opt.PINS:
        if rd["candidate/"+name]!=packed.opt.derive(name,rd["inputs/"+name]):
            raise ValueError("candidate replay "+name)
    header=q.exact(ld["candidate/"+n.HEADER],HEADER_SHA,"unchanged trace-off workload")
    if header!=ld["effective/"+n.HEADER_PATH] or ld["candidate/"+packed.opt.RUNTIME]!=ld["effective/"+packed.RUNTIME_PATH]:
        raise ValueError("effective kernel")
    if packed.parse_route(rd["native_route_result.txt"])!=json.loads(rd["result.json"])["native"]:
        raise ValueError("route metadata")
    if json.loads(rd["routed_checkpoints.json"])!=[{"path":ex.DCP,"bytes":DCP_BYTES,"sha256":DCP_SHA}]:
        raise ValueError("DCP receipt")
    q.exact(ld["linux_Image_padded.bin"],IMAGE_SHA,"packed Image",6160384)
    if ld["linux_Image_padded.bin"]!=ld["Image"]+bytes(6160384-len(ld["Image"])):
        raise ValueError("Image padding")
    r=json.loads(ld["result.json"])
    if r["retained_layout"] is not True or r["capture_bytes"]!=86016 or any(r.get(k) is not False for k in
        ("owner_enabled","dt_enabled","bl31_built")):
        raise ValueError("Linux scope")
    return rd,ld


def compare_native(rd,ld,old_route,old_linux):
    expected={k:v for k,v in old_route.items() if k.startswith("route_snapshot/")}
    for name in (packed.opt.BULK,packed.opt.CONTROL):
        expected["route_snapshot/"+Path(name).name]=rd["candidate/"+name]
    expected["route_snapshot/route.tcl"]=packed.route_tcl(rd["inputs/"+n.route.SCRIPT])
    if expected!={k:v for k,v in rd.items() if k.startswith("route_snapshot/")}:
        raise ValueError("route snapshot delta")
    if packed.linux_overlay(old_linux,{packed.opt.RUNTIME:ld["candidate/"+packed.opt.RUNTIME]})!={k[10:]:v for k,v in ld.items() if k.startswith("effective/")}:
        raise ValueError("Linux overlay delta")
    for prefix in ("retained/","upstream/"):
        if {k:v for k,v in ld.items() if k.startswith(prefix)}!={k:v for k,v in old_linux.items() if k.startswith(prefix)}:
            raise ValueError("retained Linux drift "+prefix)
    for name in ("accepted.config","resolved.config"):
        if ld[name]!=old_linux[name]:
            raise ValueError("config drift")
    for name in ("workload.json",n.HEADER):
        if ld["candidate/"+name]!=old_linux["candidate/"+name]:
            raise ValueError("frozen workload drift")
    if json.loads(ld["result.json"])["boot_spans"]!=json.loads(old_linux["result.json"])["boot_spans"]:
        raise ValueError("boot extents drift")


def compatible_hardware(rd,old):
    for name,digest in boot.PS_INIT.items():
        q.exact(previous.unique_project_file(rd,name),digest,"packed PS init "+name)
        q.exact(previous.unique_project_file(old,name),digest,"trace-off PS init "+name)
    new=q.exact(previous.unique_project_file(rd,boot.HWH),HWH_SHA,"packed HWH")
    baseline=q.exact(previous.unique_project_file(old,boot.HWH),previous.HWH_SHA,"trace-off HWH")
    if previous.hwh_semantics(new)!=previous.hwh_semantics(baseline):
        raise ValueError("HWH semantic change")
    return {"hwh_sha256":HWH_SHA,"baseline_hwh_sha256":previous.HWH_SHA,
        "comparison":"complete XML tree except root TIMESTAMP and indentation",
        "ps_init_sha256":boot.PS_INIT}


def export_tcl(raw):
    if n.linux.blob(raw)!=EXPORT_TCL_BLOB:
        raise ValueError("original export Tcl identity")
    s=raw.decode("ascii")
    # Two route counts and the exact expected timing tuple; all other guards intact.
    if s.count("15664")!=2:
        raise ValueError("export route count anchors")
    s=s.replace("15664","17702")
    return n.profile.replace(s,"expected {1.219 0.015}","expected {1.091 0.013}").encode("ascii")


def verify_project(root,d):
    p=ex.checked_file(root,ex.DCP)
    q.exact(p.read_bytes(),DCP_SHA,"original packed-live DCP",DCP_BYTES)
    ex.checked_file(root,ex.XPR)
    pins={k:v for k,v in d.items() if k.startswith("project/")}
    for name in n.route.SOURCES:
        leaf=Path(name).name
        pins["rtl_snapshot/"+leaf]=d["route_snapshot/"+leaf]
    for name in ("fan.xdc","generated_wrapper.v"):
        pins[name]=d[name]
    for k,v in pins.items():
        if ex.checked_file(root,k).read_bytes()!=v:
            raise ValueError("project identity "+k)
    return pins


def copy_project(original,work,d):
    verify_project(original,d)
    for name in ("project","rtl_snapshot"):
        src=original/name
        if src.is_symlink() or not src.is_dir() or any(
            p.is_symlink() or not (p.is_file() or p.is_dir()) for p in src.rglob("*")):
            raise ValueError("unsafe project tree "+name)
        shutil.copytree(src,work/name)
    for name in ("fan.xdc","generated_wrapper.v"):
        shutil.copyfile(ex.checked_file(original,name),work/name)
    verify_project(work,d)


def binding_inputs(ld,old,bit):
    """Only bitstream and Image hashes may change from accepted trace-off."""
    if q.sha(bit) in (boot.BIT_SHA,live.candidate.BIT_SHA):
        raise ValueError("old bitstream cannot bind packed ABI")
    header=q.exact(ld["candidate/"+n.HEADER],HEADER_SHA,"retained workload")
    if header!=old["m08_application_workload.h"]:
        raise ValueError("workload mismatch")
    dt=q.exact(old["bound_linux.dtb"],prior.native.DT_SHA,"retained bound DT",46310)
    if old["payloads/linux.dtb"]!=dt+b"\0\0":
        raise ValueError("DT transport")
    for key,name in (("initramfs.cpio","initramfs.cpio"),("bl33.bin","bl33_load0.bin")):
        if ld["retained/"+key]!=old["payloads/"+name]:
            raise ValueError("retained boot input "+key)
    pmu=old["payloads/pmufw.elf"];fsbl=old["payloads/fsbl.elf"]
    q.exact(pmu,prior.native.native.fs.prior.PMU_SHA,"retained PMU")
    q.exact(fsbl,prior.native.native.FSBL_SHA,"retained protected FSBL")
    image=q.exact(ld["linux_Image_padded.bin"],IMAGE_SHA,"packed padded Image",6160384)
    payloads={"image":image,"dtb":dt,"initrd":ld["retained/initramfs.cpio"],"bl33":ld["retained/bl33.bin"]}
    outer={"bitstream":q.sha(bit),"pmu":q.sha(pmu),"fsbl":q.sha(fsbl)}
    prep=prior.native.native.prep
    text,binding,digest=prep.package_header(prep.fmt.Layout(32,8,False),payloads,outer,q.sha(header))
    original=json.loads(old["binding/binding.json"])
    if original["binding_sha256"]!=live.candidate.BINDING_SHA or q.sha(json.dumps(
        original["binding"],sort_keys=True,separators=(",",":")).encode())!=live.candidate.BINDING_SHA:
        raise ValueError("prior binding identity")
    if original["binding"]["outer_sha256"]["bitstream"]!=live.candidate.BIT_SHA:
        raise ValueError("prior bit identity")
    q.exact(old["payloads/linux_Image.bin"],previous.IMAGE_SHA,"prior padded Image",6160384)
    expected=copy.deepcopy(original["binding"])
    expected["outer_sha256"]["bitstream"]=q.sha(bit)
    for row in expected["boot"]:
        if row["name"]=="image":
            if row["sha256"]!=previous.IMAGE_SHA:
                raise ValueError("prior Image binding")
            row["sha256"]=IMAGE_SHA
    if IMAGE_SHA==previous.IMAGE_SHA or binding!=expected or digest==original["binding_sha256"]:
        raise ValueError("unexpected binding delta")
    return text.encode(),{"binding":binding,"binding_sha256":digest}


def build(out,base,original,linux_path):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"boot_authorized":False,
            "arm_authorized":False,"board_access":False,"reroute":False,"bl31_built":False,
            "fsbl_rebuilt":False,"pmu_rebuilt":False,"binding_prepared":False}
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in dict.fromkeys(INPUTS):
            raw=n.checked_source(name,rev)
            if name not in (SELF,TEST) and raw!=q.git_bytes(OWNER,name):
                raise ValueError("export dependency drift "+name)
            q.write(receipt,"inputs/"+name,raw)
        rd,ld=verify_receipts((original/ROUTE_ARCHIVE).read_bytes(),linux_path.read_bytes(),rev)
        old_route_raw=find_archive(base,previous.ROUTE_ARCHIVE,previous.ROUTE_SHA).read_bytes()
        old_linux_raw=find_archive(base,previous.LINUX_ARCHIVE,previous.LINUX_SHA).read_bytes()
        old_route,old_linux=previous.verify_receipts(old_route_raw,old_linux_raw,rev)
        compare_native(rd,ld,old_route,old_linux)
        control=packed.physical_control(find_archive(base,live.ARCHIVE,packed.opt.BASELINE_PHYSICAL_SHA).read_bytes())
        if (base/live.ATTEMPT).read_bytes()!=control["attempt.json"] or (base/prior.ATTEMPT).read_bytes()!=control["original_consumed_attempt.json"]:
            raise ValueError("consumed physical guard drift")
        q.put_json(receipt,"accepted_inputs.json",{"route_sha256":ROUTE_SHA,"linux_sha256":LINUX_SHA,
            "checkpoint_sha256":DCP_SHA,"prior_native_sha256":live.PACK_SHA,"physical_sha256":packed.opt.BASELINE_PHYSICAL_SHA})
        q.put_json(receipt,"hardware_compatibility.json",compatible_hardware(rd,old_route))
        raw_pack=q.exact(control["accepted_original_track_a_trace_off_pack.tar.gz"],live.PACK_SHA,
                         "accepted trace-off native package",live.PACK_BYTES)
        old=q.records(raw_pack)
        if len(old)!=183 or old["owner_revision.txt"].decode().strip()!=live.OWNER:
            raise ValueError("prior native receipt identity")
        work=out/"workspace";work.mkdir()
        copy_project(original,work,rd)
        tcl=export_tcl((ROOT/ex.TCL).read_bytes())
        q.write(receipt,"packed_live_export.tcl",tcl)
        vivado=shutil.which("vivado")
        if not vivado:
            raise ValueError("source Vivado 2025.2 settings")
        n.linux.run([vivado,"-mode","batch","-source",receipt/"packed_live_export.tcl",
            "-log",receipt/"vivado.log","-journal",receipt/"vivado.jou","-tclargs",work,receipt],
            work,receipt/"vivado_stdout.txt")
        log=(receipt/"vivado_stdout.txt").read_text(errors="replace")
        if log.splitlines().count("M08_NPS1_EXACT_EXPORT_COMPLETE")!=1 or not log.endswith("exit=0\n") or "Bitgen Completed Successfully." not in log or "Successfully created Hardware Platform:" not in log:
            raise ValueError("native export completion absent")
        verify_project(original,rd);verify_project(work,rd)
        bit=(receipt/"nps1_application.bit").read_bytes()
        header=ex.parse_bit(bit)
        if header["design"].split(";")[0]!=ex.TOP:
            raise ValueError("bit design identity")
        xsa=receipt/"nps1_application.xsa"
        identity=ex.inspect_xsa(xsa,bit,rd)
        with zipfile.ZipFile(xsa) as z:
            for name,digest in boot.PS_INIT.items():
                q.exact(z.read(name),digest,"export PS init "+name)
        result.update(bitstream={"bytes":len(bit),"sha256":q.sha(bit),"header":header},
                      xsa={"bytes":xsa.stat().st_size,"sha256":q.sha(xsa.read_bytes()),**identity})
        text,binding=binding_inputs(ld,old,bit)
        q.write(receipt,"binding/m08_application_package.h",text)
        q.put_json(receipt,"binding/binding.json",binding)
        q.write(receipt,"workload.json",ld["candidate/workload.json"])
        q.write(receipt,"m08_application_workload.h",ld["candidate/"+n.HEADER])
        result.update(status=PASS,binding_prepared=True,binding_sha256=binding["binding_sha256"])
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(receipt,"result.json",result)
        q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_packed_live_export_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh packed-live export directory required")
    original=find_archive(base,ROUTE_ARCHIVE,ROUTE_SHA).parent
    lp=find_archive(base,LINUX_ARCHIVE,LINUX_SHA)
    return build(out,base,original,lp)


if __name__=="__main__":
    raise SystemExit(main())
