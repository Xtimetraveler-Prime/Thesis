#!/usr/bin/env python3
"""Exact accepted three-image trace-off Linux original -> offline route only.

Preserves the separate trace-one gate; no bitstream, XSA, board access or release.
"""
import argparse
import json
import math
from pathlib import Path
import shutil
import tarfile

import m08_application_track_b_native_route as prior
import m08_application_track_b_trace_off_review as review

l=prior.l
q=prior.q
ROOT=prior.ROOT
sha=q.sha
collect=prior.collect
run=prior.run
SELF="scripts/m08_application_track_b_trace_off_route.py"
TEST="tests/test_m08_application_track_b_trace_off_route.py"
LINUX_REV="cdc2915192ddfd5d0501c768a9d65ec305e89296"
LINUX_SHA="e6ec8294e5e6fc7381d94672857143e276c5874a225b3bb0cc9a0c0ef0ddf811"
LINUX_BYTES=9510289
ARCHIVE="original_application_track_b_trace_off_native_route.tar.gz"
PASS="M08_TRACK_B_TRACE_OFF_NATIVE_ROUTE_REVIEW_ONLY"
SCRIPT=prior.SCRIPT
INPUTS=tuple(dict.fromkeys((*prior.INPUTS,SELF,TEST,
    "scripts/m08_application_track_b_trace_off_review.py",
    "tests/test_m08_application_track_b_trace_off_review.py",
    "scripts/m08_m085_console_review.py")))
PINS={
    "Image":"e648d5308eedec1f2589c2fbf16ad53bb4a1bd43879b701f6a688b3af944cd46",
    "linux_Image_padded.bin":"a674e4bb1de47a09cc2e8783bbed2dc618fcb0af66d0bce145382df124175859",
    "vmlinux":"35e2d2c3936e6e4c1d3f205592290e16753d6d46bfc605556123722fb0c50648",
    "owner.o":"55e60eb5ed41d59c0870beb70178b74ca9fe3c568ddcb275eba9dd4fb4f95ecd",
    "application_disabled.dtb":"cabba2ee6e40b2f8539f3a33a08ebbb4a839d79c0aa704a8e718e640bae36e55",
    "initramfs.cpio":"c4ca67c4caf67bdfefe530591f9c44b47b61049710b1b4df8540874511e1875f",
    "bl33.bin":"e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb",
    SCRIPT:"4428d5b15d49766999271f4b826261f2975a9416189bc261daeca1b37f1db1b7",
}
BOOT=dict(kernel_entry=33554432,image_size=8388608,text_offset=0,flags=10,
    dt=[100663296,100709366],initrd=[102760448,102763796],
    bl33=[134217728,134221824],bl31_reserved=[0,2097152],
    dma_reserved=[2145386496,2146435072])


def verify_observed(d, observed):
    if len(d)!=110 or d["owner_revision.txt"].decode().strip()!=LINUX_REV:
        raise ValueError("accepted trace-off Linux ledger/revision")
    for name,digest in PINS.items():
        q.exact(d[name],digest,"accepted trace-off "+name)
    if (observed.get("status")!=review.REVIEW or observed.get("owner_revision")!=LINUX_REV or
        observed.get("archive_sha256")!=LINUX_SHA or observed.get("ledger_files")!=110 or
        observed.get("profile")!="trace_off" or observed.get("frames")!=3 or
        observed.get("trace") is not False or observed.get("actual_image_and_bl33_replayed") is not True or
        any(observed.get(k) is not False for k in ("native_route_authorized","native_acceptance",
            "physical_authorized","board_access"))):
        raise ValueError("trace-off Linux independent review identity")
    prior.exact_json(observed["boot_layout"],BOOT,"accepted trace-off boot layout")
    prior.exact_json(observed["symbol_bytes"],dict(app_input_weights=3136000,
        app_output_weights=40000,app_records=32320,app_pixels=2352,capture=252),
        "accepted trace-off linked extents")
    workload=observed["workload"]
    if (workload.get("trace") is not False or workload.get("frames")!=3 or
        workload.get("first")!=0 or workload.get("header_sha256")!=l.n.HEADER_SHA or
        workload.get("selected_pixels_sha256")!=l.n.SELECTED_SHA):
        raise ValueError("accepted trace-off workload")


def verify_linux(raw,rev):
    q.exact(raw,LINUX_SHA,"independently reviewed trace-off Linux original",LINUX_BYTES)
    d=q.records(raw)
    observed=review.review_archive(raw,LINUX_SHA,rev,"aarch64-linux-gnu-")
    verify_observed(d,observed)
    files=prior.subset(d,"staged/")
    if files!=l.n.source_files(False) or d[SCRIPT]!=l.route_tcl(False):
        raise ValueError("accepted trace-off staged route identity")
    return observed["workload"],files,d[SCRIPT],observed


def parse_route(path):
    rows=path.read_text().splitlines()
    native=dict(x.split("=",1) for x in rows)
    if len(native)!=len(rows):raise ValueError("duplicate route result")
    expected={"status":"OFFLINE_NPS1_APPLICATION_ROUTE_ONLY","profile":"NPS1_TRACK_B_1000_8_LIVE",
        "geometry":"1000,8,0","window_bytes":"97536","pool_base":"0x7fe00000",
        "physical_release":"NO","bitstream":"NOT_CREATED","fan_request":"ACTIVE_LOW_CONSTANT_ZERO",
        "authority":"DOCUMENTED_APU_MID_HYPOTHESIS_NOT_PHYSICAL_ATTESTATION"}
    if any(native.get(k)!=v for k,v in expected.items()):raise ValueError("route result identity")
    period=float(native["pl0_period_ns"])
    if not math.isfinite(period) or abs(period-10)>0.001:raise ValueError("route clock")
    for kind in ("register","global"):
        values=[float(native[kind+"_"+delay+"_slack_ns"]) for delay in ("setup","hold")]
        if not all(map(math.isfinite,values)) or native[kind+"_timing_nonnegative"]!=str(int(min(values)>=0)):
            raise ValueError("timing report consistency")
    return native


def route(out,linux_archive):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","profile":"trace_off","frames":3,"trace":False,
            "physical_release":False,"physical_authorized":False,"native_acceptance":False,"arm_authorized":False,
            "board_access":False,"bitstream_created":False,"route_observed":False}
    try:
        rev=q.current_revision()
        (receipt/"owner_revision.txt").write_text(rev+"\n")
        raw=linux_archive.read_bytes()
        workload,files,script,review=verify_linux(raw,rev)
        (receipt/"accepted_linux_sha256.txt").write_text(LINUX_SHA+"\n")
        (receipt/"linux_review.json").write_text(json.dumps(review,indent=2)+"\n")
        (receipt/"workload.json").write_text(json.dumps(workload,indent=2)+"\n")
        (receipt/"accepted_original_track_b_linux_build.tar.gz").write_bytes(raw)
        snap=out/"rtl_snapshot";snap.mkdir()
        for name in INPUTS:
            data=(ROOT/name).read_bytes()
            if data!=q.git_bytes(rev,name):raise ValueError("uncommitted input "+name)
            dest=receipt/"inputs"/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        for name,data in files.items():
            if name.startswith("rtl/"):
                (snap/Path(name).name).write_bytes(data)
                dest=receipt/"rtl_snapshot"/Path(name).name
                dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
        (receipt/SCRIPT).write_bytes(script)
        vivado=shutil.which("vivado")
        if not vivado:raise ValueError("source Vivado 2025.2 settings")
        run([vivado,"-mode","batch","-source",receipt/SCRIPT,
             "-log",out/"vivado.log","-journal",out/"vivado.jou",
             "-tclargs",out,snap],out,receipt/"vivado_stdout.txt")
        native=parse_route(out/"native_route_result.txt")
        for name in ("route_drc.rpt","route_timing.rpt","route_utilization.rpt","route_clocks.rpt",
                     "route_status.rpt","route_methodology.rpt","clock_interaction.rpt","route_cdc.rpt",
                     "route_io.rpt","route_active.txt","synth_active.txt","validated_interfaces.txt",
                     "fan_routed.txt","console_ps.txt","impl_status.txt"):
            if not (out/name).is_file() or not (out/name).stat().st_size:
                raise ValueError("missing native report "+name)
        result.update(status=PASS,route_observed=True,native=native,
                      timing_nonnegative=native["register_timing_nonnegative"]=="1" and
                                         native["global_timing_nonnegative"]=="1",
                      native_acceptance=False,physical_authorized=False)
    except Exception as exc:result["error"]=str(exc)
    finally:
        forbidden=[p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file() and p.suffix.lower() in (".bit",".pdi",".xsa")]
        if forbidden:
            result.update(status="INCOMPLETE",error="unexpected programming/platform artifact",
                unexpected_outputs=forbidden,bitstream_created=any(x.endswith((".bit",".pdi")) for x in forbidden))
        for path in sorted(out.iterdir()):
            if path.is_file() and path.suffix in (".txt",".rpt",".log",".jou",".tcl",".v",".xdc"):
                shutil.copyfile(path,receipt/path.name)
        collect(out,receipt,"project",lambda p:p.suffix in (".bd",".xci",".hwh",".rpt") or
                p.name in ("psu_init.c","psu_init.h","psu_init.tcl","runme.log"))
        checkpoints=[{"path":p.relative_to(out).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p.read_bytes())}
                     for p in sorted((out/"project").rglob("*_routed.dcp")) if p.is_file()]
        (receipt/"routed_checkpoints.json").write_text(json.dumps(checkpoints,indent=2)+"\n")
        if result["route_observed"] and len(checkpoints)!=1:
            result.update(status="INCOMPLETE",error="unique routed checkpoint absent")
        (receipt/"result.json").write_text(json.dumps(result,indent=2)+"\n")
        rows=[sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix()
              for p in sorted(receipt.rglob("*")) if p.is_file()]
        (receipt/"SHA256SUMS").write_text("\n".join(rows)+"\n")
        with tarfile.open(out/ARCHIVE,"x:gz") as ar:ar.add(receipt,arcname="receipt")
    print(json.dumps(result,indent=2))
    print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--linux-archive",required=True,type=Path)
    a=p.parse_args()
    out=a.out.resolve(strict=True);base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_track_b_trace_off_native_route_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh mktemp M08 route directory required")
    source=a.linux_archive
    if source.is_symlink() or not source.is_file() or source.resolve().parent.parent!=base or source.name!=l.ARCHIVE:
        p.error("existing exact original M08 Linux archive required")
    return route(out,source)


if __name__=="__main__":raise SystemExit(main())
