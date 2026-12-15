#!/usr/bin/env python3
"""Full original Track A population; compact capture on retained trace-capable PL.

Offline source admission, deterministic owner overlay and independent review.
No hardware authority, no expected outputs staged with the workload.
"""
import argparse
import json
from pathlib import Path
import re
import struct
import tempfile

import m08_application_track_a_batch as batch
import m08_application_track_a_batch_native as native
import m08_application_track_a_batch_physical as physical
import m08_application_stage_native as stage
import m08_m085_qualified_physical_session as q
from m08_m085_boot_integration_review import find_archive

ORIGINAL="original_application_track_a_batch_physical.tar.gz"
ORIGINAL_SHA="82187bc5a1cb1a38d2424829cd1e470bdba77e35dac8b2de45ea73ae1d87ed15"
ORIGINAL_BYTES=31980656
OWNER="8f933a9fdc95278f8f688beffd89d383f2ac5201"
GUARD_SHA="0731970e8946cec6a5532fd76bc9e244d9923016085695f69abe5da375762878"
CAPTURE_SHA="50aaeca4e2ba40ad0347df41f28c33a568d50c079bcf59a5a0a966bf67792391"
FRAMES=1024
FRAME_BYTES=84
CAPTURE_BYTES=FRAMES*FRAME_BYTES
PROFILE="NPS1_TRACK_A_FULL1024_COMPACT_TIMED_TRACE_PL"
CLOCK="LINUX_KTIME_GET_RAW_NS"
SELF="scripts/m08_application_track_a_population.py"
TEST="tests/test_m08_application_track_a_population.py"
BUILD="scripts/m08_application_track_a_population_linux.py"
PASS="NPS1_TRACK_A_FULL1024_INPUTS_PREPARED_ONLY"
ARCHIVE="original_application_track_a_population_inputs.tar.gz"


def accepted(raw,rev):
    d=q.records(q.exact(raw,ORIGINAL_SHA,"accepted four-frame physical original",ORIGINAL_BYTES))
    if len(d)!=118 or d["owner_revision.txt"].decode().strip()!=OWNER:raise ValueError("physical original identity")
    names=set((*native.INPUTS,physical.SELF,physical.TEST))
    if {n[7:] for n in d if n.startswith("inputs/")}!=names:raise ValueError("physical original source set")
    for n in names:
        v=d["inputs/"+n]
        if v!=q.git_bytes(OWNER,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("physical original source drift "+n)
    pkg,m,values,model=physical.validate(d["accepted_original_application_track_a_batch_native.tar.gz"],rev)
    for n in ("manifest.json","binding/binding.json","bound_linux.dtb",q.RUNNER):
        if d[n]!=pkg[n]:raise ValueError("accepted physical input drift "+n)
    if d["verified_bundle/"+q.BIT]!=pkg[q.BIT]:raise ValueError("bitstream drift")
    for row in m["payloads"]:
        n=row["name"]
        if d["verified_bundle/payloads/"+n]!=values[n] or ("address" in row and d["ddr_readbacks/"+n]!=values[n]):
            raise ValueError("physical readback "+n)
    if any(d["stage_"+n+".bin"]!=physical.physical.STAGE for n in ("before","observed","after")):
        raise ValueError("physical stage snapshots")
    guard=json.loads(q.exact(d["attempt.json"],GUARD_SHA,"four-frame original attempt"))
    if guard["pack_sha256"]!=physical.PACK_SHA or guard["owner_revision"]!=OWNER or guard["frames"]!=4:
        raise ValueError("physical attempt scope")
    host=json.loads(d["host_session_result.json"]);result=json.loads(d["application_session_result.json"])
    if (host["xsdb_started"] is not True or host["xsdb_exit_code"]!=0 or host["exclusive_uart"] is not True or
        host["prelaunch_quiet_pass"] is not True or d["prelaunch_uart.bin"] or d["xsdb_exit_code.txt"]!=b"0\n" or
        result["status"]!=physical.SUCCESS or
        any(result.get(k) is not True for k in ("host_complete","physical_ddr_verified","arm_observed","attempt_reserved")) or
        result["allocation_release_authorized"] is not False):
        raise ValueError("physical terminal outcome")
    cap=physical.capture(d["uart.log"])
    if cap!=q.exact(d["inference_capture.bin"],CAPTURE_SHA,"accepted four-frame capture",batch.CAPTURE_BYTES):
        raise ValueError("raw UART capture")
    checked=batch.compare_capture(cap,model)
    if checked!=json.loads(d["uart_numeric_review.json"]):raise ValueError("four-frame numerical replay")
    return pkg,checked


def pixels_from(header):
    match=re.findall(rb"\bapp_pixels\[\] = \{\n([0-9,\s]+)\n\};",header)
    if len(match)!=1:raise ValueError("pixel array")
    return bytes(int(x) for x in match[0].split(b",") if x.strip())


def full_header(old,record,pool):
    q.exact(old,native.HEADER_SHA,"accepted four-frame workload")
    q.exact(pool,batch.prep.POOL_SHA,"original 1024 TRAIN-derived raw pool",FRAMES*784)
    w=json.loads(record)
    _,_,first=physical.model(old,record)
    if first!=pool[:3136]:raise ValueError("original four-frame prefix")
    text=batch.replace_once(old.decode(),"#define APP_FRAMES 4U\n","#define APP_FRAMES 1024U\n")
    text=batch.replace_once(text,batch.prep.array("app_pixels","na_u8",first),
                            batch.prep.array("app_pixels","na_u8",pool))
    header=text.encode()
    w.update(profile=PROFILE,frames=FRAMES,header_sha256=q.sha(header),selected_pixels_sha256=q.sha(pool),
             capture_trace=False,frame_bytes=FRAME_BYTES,capture_bytes=CAPTURE_BYTES,clock=CLOCK)
    return header,w


def validated_workload(path):
    h=(path/"m08_application_workload.h").read_bytes()
    w=json.loads((path/"workload.json").read_bytes())
    pool=pixels_from(h)
    q.exact(pool,batch.prep.POOL_SHA,"original 1024 pixels",FRAMES*784)
    old=batch.replace_once(h.decode(),"#define APP_FRAMES 1024U\n","#define APP_FRAMES 4U\n")
    old=batch.replace_once(old,batch.prep.array("app_pixels","na_u8",pool),
                          batch.prep.array("app_pixels","na_u8",pool[:3136])).encode()
    q.exact(old,native.HEADER_SHA,"accepted four-frame header")
    old_w={k:v for k,v in w.items() if k not in ("capture_trace","frame_bytes","capture_bytes","clock")}
    old_w.update(profile="NPS1_TRACK_A_ORIGINAL_INPUTS_ONLY",frames=4,header_sha256=native.HEADER_SHA,
                 selected_pixels_sha256=native.PIXELS_SHA)
    old_record=json.dumps(old_w,indent=2).encode()+b"\n"
    a,b,_=physical.model(old,old_record)
    if (old_w.get("checkpoint_sha256"),old_w.get("effective_weights_sha256"),old_w.get("pool_sha256"))!=(batch.prep.CHECKPOINT_SHA,batch.prep.WEIGHT_SHA,batch.prep.POOL_SHA):
        raise ValueError("frozen model identity")
    if full_header(old,old_record,pool)!=(h,w):raise ValueError("population header/metadata replay")
    return h,w,old,old_record,(a,b,pool)


def timed_owner(raw):
    """Exact source transform; old accepted driver remains untouched.

    Hardware APP_TRACE stays 1. No full trace copies/publication. Per-image
    raw monotonic nanoseconds bracket reset, na_run, secure live check, and
    compact result commit. Timestamp serialization itself is excluded.
    """
    s=raw.decode("ascii")
    edits=(
        ('#include <linux/ktime.h>','#include <linux/ktime.h>\n#include <linux/timekeeping.h>'),
        ('static_assert(APP_TRACE<=1 && (!APP_TRACE || APP_FRAMES<=16));',
         'static_assert(APP_TRACE==1 && APP_FRAMES==1024U);'),
        ('#define APP_ROW_BYTES 12U\n#define APP_FRAME_BYTES (17U*4U+APP_TRACE*26U*(APP_HIDDEN+10)*APP_ROW_BYTES)',
         '#define APP_FRAME_BYTES 84U /* compact 68B + raw start/end ns */'),
        ('static struct na_row trace_rows[APP_TRACE?26U*(APP_HIDDEN+10):1U];\n',''),
        ('na_put(p+60,r->bytes);na_put(p+64,APP_TRACE);\n    if(APP_TRACE)for(i=0;i<26U*(APP_HIDDEN+10);i++){\n        na_put(p+68+12*i,trace_rows[i].count);na_put(p+72+12*i,trace_rows[i].spike);\n        na_put(p+76+12*i,(u32)trace_rows[i].voltage);\n    }',
         'na_put(p+60,r->bytes);na_put(p+64,0); /* no full trace in wire capture */'),
        ('    for(i=0;i<APP_FRAMES;i++){\n        /* Absolute per-image deadline',
         '    for(i=0;i<APP_FRAMES;i++){\n        u64 begin_ns=ktime_get_raw_ns(),end_ns;\n        u8 *timing=capture+i*APP_FRAME_BYTES+68U;\n        /* Absolute per-image deadline'),
        ('APP_TRACE?trace_rows:NULL,APP_TRACE?26U*(APP_HIDDEN+10):0)',
         'NULL,0)'),
        ('        app_capture(i,&r);\n    }',
         '        app_capture(i,&r);\n        end_ns=ktime_get_raw_ns();\n        if(end_ns<=begin_ns)goto done;\n        na_put(timing,(u32)begin_ns);na_put(timing+4,(u32)(begin_ns>>32));\n        na_put(timing+8,(u32)end_ns);na_put(timing+12,(u32)(end_ns>>32));\n    }'))
    for before,after in edits:s=batch.replace_once(s,before,after)
    return s.encode("ascii")


def population_overlay(workload,upstream):
    h,w,old,record,_=validated_workload(workload)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp);q.write(path,"m08_application_workload.h",old);q.write(path,"workload.json",record)
        files,_=stage.kernel_overlay(path,upstream)
    base="drivers/misc/nps1_application/"
    files[base+"m08_application_workload.h"]=h
    files[base+"m08_application_static_owner.c"]=timed_owner(files[base+"m08_application_static_owner.c"])
    return files,{"capture_bytes":CAPTURE_BYTES,"layout":w,"owner_enabled":False,"clock":CLOCK,
                  "hardware_trace":True,"capture_trace":False}


def review_capture(raw,model):
    """Readout parity for every image and monotone raw-ns service intervals."""
    if len(raw)!=CAPTURE_BYTES:raise ValueError("population capture extent")
    a,b,pool=model
    if len(pool)!=FRAMES*784:raise ValueError("population pixel extent")
    rows=[];previous_end=0
    for i in range(FRAMES):
        frame=raw[i*FRAME_BYTES:(i+1)*FRAME_BYTES]
        fields=struct.unpack_from("<17I",frame)
        counts,pred,_=batch.pilot.reference(a,b,pool[i*784:(i+1)*784])
        if fields!=(i+1,pred,*counts,*batch.pilot.COUNTERS,0):
            raise ValueError("population frame/readout/counters "+str(i+1))
        begin,end=struct.unpack_from("<QQ",frame,68)
        if not 0<begin<end or begin<previous_end:raise ValueError("population clock order "+str(i+1))
        previous_end=end
        rows.append({"frame":i+1,"prediction":pred,"counts":list(counts),"start_raw_ns":begin,
                     "end_raw_ns":end,"service_ns":end-begin})
    ordered=sorted(r["service_ns"] for r in rows)
    median=(ordered[(FRAMES-1)//2]+ordered[FRAMES//2])/2
    return {"frames":FRAMES,"capture_sha256":q.sha(raw),"clock":CLOCK,"hardware_trace":True,
            "capture_trace":False,"median_service_ns":median,"p95_service_ns":ordered[(95*FRAMES+99)//100-1],
            "sum_service_ns":sum(ordered),"population_span_ns":rows[-1]["end_raw_ns"]-rows[0]["start_raw_ns"],
            "commands":FRAMES*27,"reported_read_bursts":FRAMES*329,"reported_write_bursts":FRAMES*162,
            "reported_axi_bytes":FRAMES*125696,"physical_acceptance":False,"per_frame":rows}


def prepare(out,original,pool,rev):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","board_access":False,"physical_authorized":False,"golden_outputs_staged":False}
    try:
        for n in (SELF,TEST,BUILD):
            v=(q.ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n):raise ValueError("uncommitted input "+n)
            q.write(receipt,"inputs/"+n,v)
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        pkg,checked=accepted(original.read_bytes(),rev)
        h,w=full_header(pkg["m08_application_workload.h"],pkg["workload.json"],pool.read_bytes())
        q.write(receipt,"workload/m08_application_workload.h",h)
        q.put_json(receipt,"workload/workload.json",w)
        validated_workload(receipt/"workload")
        q.put_json(receipt,"accepted_four_frame_review.json",{"archive_sha256":ORIGINAL_SHA,"capture":checked})
        result.update(status=PASS,frames=FRAMES,capture_bytes=CAPTURE_BYTES,header_sha256=q.sha(h))
    except (Exception,KeyboardInterrupt) as exc:result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--pixels",type=Path,required=True)
    a=p.parse_args();base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True);out=a.out.resolve(strict=True)
    if out.parent!=base or not out.name.startswith("m08_application_track_a_population_") or not out.is_dir() or any(out.iterdir()):
        p.error("fresh population evidence directory required")
    original=find_archive(base,ORIGINAL,ORIGINAL_SHA)
    return prepare(out,original,a.pixels.resolve(strict=True),q.current_revision())


if __name__=="__main__":raise SystemExit(main())
