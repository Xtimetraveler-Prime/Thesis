#!/usr/bin/env python3
"""Exact accepted trace-off route export and offline binding input preparation.
No reroute, TF-A build, programming, debugger runner, or physical release.
"""
import argparse
import copy
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
import zipfile

import m08_application_track_a_trace_off_native as n
import m08_application_native_export as ex
import m08_application_boot_inputs as boot
import m08_application_track_a_population_recovery_physical as prior
from m08_m085_boot_integration_review import find_archive

q=n.q
ROOT=q.ROOT
SELF="scripts/m08_application_track_a_trace_off_export.py"
TEST="tests/test_m08_application_track_a_trace_off_export.py"
OWNER="eec8b765be6bed37d1fe9c37e8a2f6ae97b19b01"
ROUTE_SHA="991e54a50d2eb219dc976b5653d6899d7179a14fd0756b3ce914bf0b9c7f2897"
LINUX_SHA="aab7e205c6d961bb615c6e1bfe2578c06ecaa6692e2ff71dfcd8448b5ae7bfcb"
DCP_SHA="8f4cdcd7f70e28b924cf5cc558d46b6d112c35d846f187d6fb3b19547da3e3a7"
DCP_BYTES=8074170
HWH_SHA="ec16ca44b7f243979bd4bbfd63055c1bb7d59f72b5e74db97069cfd33a12dbdb"
IMAGE_SHA="2e2c5b18f89a53c2ba8ef580ca5330563dcc215aa80562c6a049150512d5dc3e"
HEADER_SHA="50d0865a43a7d6d6401a11e35c578942331322a5ce679ab6f576868c227eaf98"
EXPORT_TCL_BLOB="6ffbba4735aa0478a2d8c0590696147e34a21a8f"
ROUTE_ARCHIVE="original_track_a_trace_off_route.tar.gz"
LINUX_ARCHIVE="original_track_a_trace_off_linux.tar.gz"
ARCHIVE="original_track_a_trace_off_export.tar.gz"
PASS="M08_TRACK_A_TRACE_OFF_EXPORT_BINDING_INPUTS_REVIEW_ONLY"
INPUTS=(SELF,TEST,*ex.INPUTS,"scripts/m08_application_boot_inputs.py",
    "scripts/m08_application_prepare_inputs.py",n.SELF,n.TEST,
    "scripts/m08_application_track_a_trace_off.py",
    "scripts/m08_application_track_a_population_recovery_physical.py",
    "scripts/m08_application_track_a_population_recovery_native.py")


def verify_receipts(route_raw,linux_raw,rev):
    rd=q.records(q.exact(route_raw,ROUTE_SHA,"accepted trace-off route",903114))
    ld=q.records(q.exact(linux_raw,LINUX_SHA,"accepted trace-off Linux",7151176))
    for d,count,mode,marker in ((rd,121,"route",n.ROUTE_PASS),(ld,73,"linux",n.LINUX_PASS)):
        if len(d)!=count or d["owner_revision.txt"].decode().strip()!=OWNER:
            raise ValueError("receipt revision/ledger")
        for k,v in d.items():
            if k.startswith("inputs/") and (v!=q.git_bytes(OWNER,k[7:]) or
                    v!=q.git_bytes(rev,k[7:]) or v!=(ROOT/k[7:]).read_bytes()):
                raise ValueError("receipt source drift "+k)
        r=json.loads(d["result.json"])
        if r["mode"]!=mode or r["status"]!=marker or any(r.get(k) is not False for k in
              ("physical_authorized","board_access","bitstream_created","firmware_binding")):
            raise ValueError("receipt status")
        if d["baseline_linux_sha256.txt"].decode().strip()!=n.accepted.LINUX_SHA:
            raise ValueError("baseline identity")
    if {k:v for k,v in rd.items() if k.startswith("candidate/")}!={k:v for k,v in ld.items() if k.startswith("candidate/")} or rd["source_manifest.json"]!=ld["source_manifest.json"]:
        raise ValueError("candidate mismatch")
    meta=json.loads(rd["candidate/workload.json"])
    header=q.exact(rd["candidate/"+n.HEADER],HEADER_SHA,"live workload")
    if (meta["hidden"],meta["lanes"],meta["trace"],meta["window"],meta["frames"],meta["capture_bytes"])!=(32,8,False,4608,1024,86016) or meta["header_sha256"]!=q.sha(header):
        raise ValueError("workload geometry")
    if header!=ld["effective/"+n.HEADER_PATH] or rd["candidate/"+n.profile.OWNER]!=ld["effective/"+n.OWNER]:
        raise ValueError("effective Linux mismatch")
    if n.parse_route(rd["native_route_result.txt"])!=json.loads(rd["result.json"])["native"]:
        raise ValueError("native route metadata")
    if json.loads(rd["routed_checkpoints.json"])!=[{"path":ex.DCP,"bytes":DCP_BYTES,"sha256":DCP_SHA}]:
        raise ValueError("routed DCP receipt")
    q.exact(ld["linux_Image_padded.bin"],IMAGE_SHA,"trace-off Image",6160384)
    if ld["linux_Image_padded.bin"]!=ld["Image"]+bytes(6160384-len(ld["Image"])):
        raise ValueError("Image padding")
    return rd,ld


def unique_project_file(d,filename):
    rows=[v for k,v in d.items() if k.startswith("project/") and Path(k).name==filename]
    if len(rows)!=1:
        raise ValueError("unique project file required: "+filename)
    return rows[0]


def hwh_semantics(raw):
    """Compare the complete hardware handoff, ignoring only root timestamp and indentation."""
    root=ET.fromstring(raw)
    if root.tag!="EDKSYSTEM":
        raise ValueError("HWH root")
    root.attrib.pop("TIMESTAMP",None)
    def node(e):
        return (e.tag,tuple(sorted(e.attrib.items())),(e.text or "").strip(),
                tuple(node(c) for c in e),(e.tail or "").strip())
    return node(root)


def compatible_hardware(rd,old):
    for name,digest in boot.PS_INIT.items():
        q.exact(unique_project_file(rd,name),digest,"new PS init "+name)
        q.exact(unique_project_file(old,name),digest,"old PS init "+name)
    live=q.exact(unique_project_file(rd,boot.HWH),HWH_SHA,"live HWH")
    baseline=q.exact(unique_project_file(old,boot.HWH),boot.HWH_SHA,"accepted HWH")
    if hwh_semantics(live)!=hwh_semantics(baseline):
        raise ValueError("HWH semantic change; review firmware compatibility before binding")
    return {"hwh_sha256":HWH_SHA,"baseline_hwh_sha256":boot.HWH_SHA,
            "comparison":"complete XML tree except root TIMESTAMP and indentation",
            "ps_init_sha256":boot.PS_INIT}


def export_tcl(raw):
    if n.linux.blob(raw)!=EXPORT_TCL_BLOB:
        raise ValueError("original export Tcl identity")
    s=raw.decode("ascii")
    # Two route counts and the exact expected timing tuple; all other guards intact.
    if s.count("15664")!=2:
        raise ValueError("export route count anchors")
    s=s.replace("15664","13070")
    return n.profile.replace(s,"expected {1.219 0.015}","expected {1.597 0.018}").encode("ascii")


def verify_project(root,d):
    p=ex.checked_file(root,ex.DCP)
    q.exact(p.read_bytes(),DCP_SHA,"original trace-off DCP",DCP_BYTES)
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
    """Only trace, workload, image and bit identity may change in the old binding."""
    if q.sha(bit)==boot.BIT_SHA:
        raise ValueError("old trace-on bit cannot bind live geometry")
    header=q.exact(ld["candidate/"+n.HEADER],HEADER_SHA,"trace-off workload")
    dt=q.exact(old["bound_linux.dtb"],prior.native.DT_SHA,"retained bound DT",46310)
    if old["payloads/linux.dtb"]!=dt+b"\0\0":
        raise ValueError("DT transport")
    for key,name in (("initramfs.cpio","initramfs.cpio"),("bl33.bin","bl33_load0.bin")):
        if ld["retained/"+key]!=old["payloads/"+name]:
            raise ValueError("retained boot input "+key)
    pmu=old["payloads/pmufw.elf"];fsbl=old["payloads/fsbl.elf"]
    q.exact(pmu,prior.native.native.fs.prior.PMU_SHA,"retained PMU")
    q.exact(fsbl,prior.native.native.FSBL_SHA,"retained protected FSBL")
    image=q.exact(ld["linux_Image_padded.bin"],IMAGE_SHA,"new padded Image",6160384)
    payloads={"image":image,"dtb":dt,"initrd":ld["retained/initramfs.cpio"],
              "bl33":ld["retained/bl33.bin"]}
    outer={"bitstream":q.sha(bit),"pmu":q.sha(pmu),"fsbl":q.sha(fsbl)}
    prep=prior.native.native.prep
    text,binding,digest=prep.package_header(prep.fmt.Layout(32,8,False),payloads,outer,q.sha(header))
    original=json.loads(old["binding/binding.json"])
    if original["binding_sha256"]!=prior.native.BINDING_SHA or q.sha(json.dumps(
        original["binding"],sort_keys=True,separators=(",",":")).encode())!=prior.native.BINDING_SHA:
        raise ValueError("old binding identity")
    expected=copy.deepcopy(original["binding"])
    expected["trace"]=0
    expected["workload_header_sha256"]=HEADER_SHA
    expected["outer_sha256"]["bitstream"]=q.sha(bit)
    for row in expected["boot"]:
        if row["name"]=="image":
            row["sha256"]=IMAGE_SHA
    if binding!=expected or digest==prior.native.BINDING_SHA:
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
        q.put_json(receipt,"accepted_inputs.json",{"route_sha256":ROUTE_SHA,"linux_sha256":LINUX_SHA,
            "checkpoint_sha256":DCP_SHA,"prior_native_sha256":prior.PACK_SHA})
        old_route=q.records(q.exact(find_archive(base,"original_application_native_route.tar.gz",ex.ROUTE_SHA).read_bytes(),
                                    ex.ROUTE_SHA,"old accepted route",538095))
        q.put_json(receipt,"hardware_compatibility.json",compatible_hardware(rd,old_route))
        old=q.records(q.exact(find_archive(base,prior.native.ARCHIVE,prior.PACK_SHA).read_bytes(),
                              prior.PACK_SHA,"accepted trace-on native pack",prior.PACK_BYTES))
        if len(old)!=173 or old["owner_revision.txt"].decode().strip()!=prior.OWNER:
            raise ValueError("prior native receipt identity")
        work=out/"workspace";work.mkdir()
        copy_project(original,work,rd)
        tcl=export_tcl((ROOT/ex.TCL).read_bytes())
        q.write(receipt,"trace_off_export.tcl",tcl)
        vivado=shutil.which("vivado")
        if not vivado:
            raise ValueError("source Vivado 2025.2 settings")
        n.linux.run([vivado,"-mode","batch","-source",receipt/"trace_off_export.tcl",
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
    if out.parent!=base or not out.name.startswith("m08_application_track_a_trace_off_export_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh trace-off export directory required")
    original=find_archive(base,ROUTE_ARCHIVE,ROUTE_SHA).parent
    lp=find_archive(base,LINUX_ARCHIVE,LINUX_SHA)
    return build(out,base,original,lp)


if __name__=="__main__":
    raise SystemExit(main())
