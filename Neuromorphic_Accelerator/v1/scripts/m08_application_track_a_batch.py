#!/usr/bin/env python3
"""Four-frame Track A continuation: exact accepted pilot + original input pool.

Offline input preparation and independent capture review only. No target IO,
new hardware authorization, golden outputs in device inputs, or pilot replay.
"""
import argparse
import json
from pathlib import Path
import re
import struct

import m08_application_physical as physical
import m08_application_prepare_inputs as prep
import m08_application_uart_review as pilot
import m08_m085_qualified_physical_session as q
from m08_m085_boot_integration_review import find_archive

PILOT_SHA="4941ee2c9399bfe9a63fba10e25a4185a1482d791e63d58d8d30d879f9cf80f3"
PILOT_BYTES=72582449
PILOT_REV="1908c725828bfc7113fa9785db3af7023735b77e"
PILOT_GUARD_SHA="22e74f553d8345d95ce807bedde425966622848f2e87777a82e8fb15013d7805"
CAPTURE_SHA="edaec8048a9c000b86269525971048c5b28168ef222b9008607b6704b364f03a"
FRAMES=4
FRAME_BYTES=pilot.CAPTURE_BYTES
CAPTURE_BYTES=FRAMES*FRAME_BYTES
HEX_LINES=(CAPTURE_BYTES+63)//64
SELF="scripts/m08_application_track_a_batch.py"
TEST="tests/test_m08_application_track_a_batch.py"
PASS="NPS1_TRACK_A_FOUR_FRAME_INPUTS_PREPARED_ONLY"


def accepted_pilot(raw,rev):
    d=q.records(q.exact(raw,PILOT_SHA,"accepted original physical Track A pilot",PILOT_BYTES))
    if len(d)!=106 or d["owner_revision.txt"].decode().strip()!=PILOT_REV:
        raise ValueError("accepted pilot receipt identity")
    names=set((*physical.pack.INPUTS,physical.SELF,physical.TEST))
    if {n[7:] for n in d if n.startswith("inputs/")}!=names:
        raise ValueError("pilot source set")
    for n in names:
        v=d["inputs/"+n]
        if v!=q.git_bytes(PILOT_REV,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("pilot source drift "+n)
    package_raw=d["accepted_original_application_native_pack.tar.gz"]
    pkg,m=physical.validate(package_raw,rev)
    runner,values,tm=physical.transport(pkg,m)
    if (d[q.RUNNER]!=runner or json.loads(d["transport_manifest.json"])!=tm or
        d["manifest.json"]!=pkg["manifest.json"] or d["bound_linux.dtb"]!=pkg["payloads/linux.dtb"] or
        d["verified_bundle/"+q.BIT]!=pkg[q.BIT]):
        raise ValueError("pilot transport identity")
    for n,v in values.items():
        if d["verified_bundle/payloads/"+n]!=v:raise ValueError("pilot staged input "+n)
    staged={r["name"] for r in tm["payloads"] if "address" in r}
    if {n[14:] for n in d if n.startswith("ddr_readbacks/")}!=staged:
        raise ValueError("pilot readback set")
    if any(d["ddr_readbacks/"+n]!=values[n] for n in staged):
        raise ValueError("pilot physical readbacks")
    if any(d["stage_"+n+".bin"]!=physical.STAGE for n in ("before","observed","after")):
        raise ValueError("pilot M08W snapshots")
    guard=json.loads(q.exact(d["attempt.json"],PILOT_GUARD_SHA,"accepted pilot attempt"))
    prior=q.exact(d["original_uart_nul_failure.tar.gz"],physical.NUL_ARCHIVE_SHA,"prior no-launch original",physical.NUL_ARCHIVE_BYTES)
    if (guard["owner_revision"]!=PILOT_REV or guard["pack_sha256"]!=physical.PACK_SHA or
        guard["runner_sha256"]!=physical.TRANSPORT_RUNNER_SHA or
        guard["uart_nul_recovery"]!=json.loads(d["uart_nul_recovery.json"]) or
        guard["uart_nul_recovery"]["prior_archive_sha256"]!=q.sha(prior)):
        raise ValueError("pilot guard provenance")
    host=json.loads(d["host_session_result.json"]);result=json.loads(d["application_session_result.json"])
    if (host["status"]!="HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED" or
        host["xsdb_started"] is not True or host["xsdb_exit_code"]!=0 or
        host["exclusive_uart"] is not True or host["prelaunch_quiet_pass"] is not True or
        host["prelaunch_bytes"]!=0 or d["prelaunch_uart.bin"] or
        d["xsdb_exit_code.txt"]!=b"0\n" or host["uart_bytes"]!=len(d["uart.log"]) or
        result["status"]!=physical.SUCCESS or
        any(result.get(k) is not True for k in ("host_complete","physical_ddr_verified","arm_observed","attempt_reserved")) or
        result["allocation_release_authorized"] is not False):
        raise ValueError("pilot host outcome")
    log=d["xsdb.log"]
    markers=(b"BOOT_MODE_USER=00000000 BOOT_MODE_POR=00000000",
        b"STAGE_VALIDATED",b"FPGA is configured",b"CSU PCAP_STATUS=a0002fde",
        b"All six DDR payloads verified by direct readback; releasing FSBL once",
        b"Release written; observing UART, no further target writes",
        b"NPS1 structural capture complete; independent numerical review required")
    pos=[log.find(x) for x in markers]
    if pos!=sorted(set(pos)) or any(i<0 or log.count(x)!=1 for i,x in zip(pos,markers)):
        raise ValueError("pilot debugger sequence")
    for row in tm["payloads"]:
        if "address" in row:
            marker=("READBACK_SHA256 "+row["name"]+" "+row["sha256"]).encode()
            if log.count(marker)!=1:raise ValueError("pilot readback log")
    checked,cap=pilot.review(d["uart.log"],pkg["m08_application_workload.h"],pkg["workload.json"])
    if (cap!=q.exact(d["inference_capture.bin"],CAPTURE_SHA,"accepted physical capture",FRAME_BYTES) or
        checked!=json.loads(d["uart_numeric_review.json"]) or
        result["prediction"]!=checked["prediction"] or result["counts"]!=checked["counts"] or
        result["trace_fields"]!=checked["trace_fields"] or result["commands"]!=checked["commands"]):
        raise ValueError("pilot numerical replay")
    return pkg,checked


def replace_once(text,old,new):
    if text.count(old)!=1:raise ValueError("unexpected source anchor "+old[:80])
    return text.replace(old,new,1)


def batch_inputs(header,record,pool):
    """Preserve exact accepted weights/records, change only frame count/pixels."""
    q.exact(header,pilot.HEADER_SHA,"accepted original pilot workload")
    q.exact(pool,prep.POOL_SHA,"frozen 1024 TRAIN-derived input pool",1024*784)
    w=json.loads(record)
    a,b,first=pilot.inputs(header)
    if (first!=pool[:784] or q.sha(first)!=pilot.PIXELS_SHA or
        w.get("profile")!="NPS1_TRACK_A_ORIGINAL_INPUTS_ONLY" or
        (w.get("hidden"),w.get("lanes"),w.get("trace"),w.get("window"),w.get("first"),w.get("frames"))!=(32,8,True,4608,0,1) or
        (w.get("checkpoint_sha256"),w.get("effective_weights_sha256"),w.get("pool_sha256"))!=(prep.CHECKPOINT_SHA,prep.WEIGHT_SHA,prep.POOL_SHA) or
        w.get("header_sha256")!=pilot.HEADER_SHA or w.get("selected_pixels_sha256")!=pilot.PIXELS_SHA or
        w.get("physical_authorized") is not False):
        raise ValueError("pilot workload/pool identity")
    pixels=pool[:FRAMES*784]
    text=replace_once(header.decode("ascii"),"#define APP_FRAMES 1U\n","#define APP_FRAMES 4U\n")
    text=replace_once(text,prep.array("app_pixels","na_u8",first),prep.array("app_pixels","na_u8",pixels))
    raw=text.encode("ascii")
    w.update(frames=FRAMES,selected_pixels_sha256=q.sha(pixels),header_sha256=q.sha(raw))
    return raw,w,(a,b,pixels)


def gate():
    # Only the frame count and exact hex extent change. The existing
    # UART-only ordered markers and fault detection are otherwise intact.
    s=physical.pack.GATE
    s=replace_once(s,"terminal rc=0 frames=1 capture=1 retained=1","terminal rc=0 frames=4 capture=1 retained=1")
    s=replace_once(s,"$end-$begin!=207","$end-$begin!=%d"%(HEX_LINES+1))
    s=replace_once(s,"26344-$count","%d-$count"%(CAPTURE_BYTES*2))
    s=replace_once(s,"$count!=26344","$count!=%d"%(CAPTURE_BYTES*2))
    return s


def compare_capture(raw,model):
    """Check consecutive frame numbers, fresh-state recurrence and every row."""
    if len(raw)!=CAPTURE_BYTES:raise ValueError("batch capture extent")
    a,b,pixels=model
    if len(pixels)!=FRAMES*784:raise ValueError("batch pixels")
    rows=[]
    for i in range(FRAMES):
        frame=raw[i*FRAME_BYTES:(i+1)*FRAME_BYTES]
        if struct.unpack_from("<I",frame)[0]!=i+1:
            raise ValueError("batch frame order "+str(i+1))
        # Reuse original strict frame validator, normalizing ONLY frame
        # number after verifying the actual consecutive epoch above.
        expected=pilot.reference(a,b,pixels[i*784:(i+1)*784])
        try:checked=pilot.compare(struct.pack("<I",1)+frame[4:],expected)
        except ValueError as exc:raise ValueError("frame %d: %s"%(i+1,exc)) from exc
        checked.update(frame=i+1,capture_sha256=q.sha(frame))
        rows.append(checked)
    return {"frames":FRAMES,"capture_bytes":len(raw),"capture_sha256":q.sha(raw),
        "trace_rows":FRAMES*pilot.ROWS,"trace_fields":FRAMES*pilot.ROWS*3,
        "commands":FRAMES*pilot.COUNTERS[0],"reported_read_bursts":FRAMES*pilot.COUNTERS[1],
        "reported_write_bursts":FRAMES*pilot.COUNTERS[2],"reported_axi_bytes":FRAMES*pilot.COUNTERS[3],
        "per_frame":rows,"physical_acceptance":False,"global_drain_established":False}


def prepare(out,pilot_path,pool_path):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_authorized":False,"board_access":False,
            "linux_built":False,"bitstream_created":False,"golden_outputs_staged":False}
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for n in (SELF,TEST):
            v=(q.ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n):raise ValueError("uncommitted source "+n)
            q.write(receipt,"inputs/"+n,v)
        pkg,checked=accepted_pilot(pilot_path.read_bytes(),rev)
        header,w,_=batch_inputs(pkg["m08_application_workload.h"],pkg["workload.json"],pool_path.read_bytes())
        q.write(receipt,"workload/m08_application_workload.h",header)
        q.put_json(receipt,"workload/workload.json",w)
        q.write(receipt,"batch_uart_gate.tcl",gate().encode())
        q.put_json(receipt,"accepted_pilot_review.json",{"archive_sha256":PILOT_SHA,"capture":checked})
        result.update(status=PASS,frames=FRAMES,header_sha256=q.sha(header),
                      selected_pixels_sha256=w["selected_pixels_sha256"],expected_capture_bytes=CAPTURE_BYTES)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(receipt,"result.json",result)
        q.seal(out,"original_application_track_a_batch_inputs.tar.gz")
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--pixels",required=True,type=Path)
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_batch_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh batch evidence directory required")
    path=find_archive(base,physical.ARCHIVE,PILOT_SHA)
    return prepare(out,path,a.pixels.resolve(strict=True))


if __name__=="__main__":raise SystemExit(main())
