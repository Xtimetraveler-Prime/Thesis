#!/usr/bin/env python3
"""Distinct trace-off timing source overlay and capture review. No native/board release."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import m08_application_track_a_trace_off as trace
import m08_application_track_a_population as population

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = "kernel/m08_application_native.h"
OWNER = trace.OWNER
ACCOUNT = "kernel/m08_application_profile.h"
PROFILE = "NPS1_TRACK_A_FULL1024_TRACE_OFF_EXCLUSIVE_PROFILE_SOURCE_ONLY"
BUCKETS = ("residual", "encoding", "accumulation", "smc", "transfer",
           "mmio", "poll_wait_excluding_mmio", "decode")
FRAME_BYTES = 212
CAL_PAIRS = 128
RUNTIME_BLOB = "236e5c1d0bd40e57321c65600d62eacb705e7ef8"
OWNER_BLOB = "ee32b5339fef6f18b3b292f148fa29e871639d99"


def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()


def pinned(raw, identity):
    if blob(raw) != identity:
        raise ValueError("original source identity")
    return raw.decode("ascii")


def edits(s, changes):
    for old, new in changes:
        if s.count(old) != 1:
            raise ValueError("nonunique profile anchor: "+old)
        s = s.replace(old, new, 1)
    return s


def runtime(raw):
    s = pinned(raw, RUNTIME_BLOB)
    s = edits(s, (
        ("#define NA_MAX", '#include "m08_application_profile.h"\n#define NA_MAX'),
        ("static inline int na_decode(", "static inline int na_decode_unprofiled("),
        ("static inline int na_exchange(", """static inline int na_decode(struct na_session *s,unsigned frame,unsigned tick,unsigned g)
{
    unsigned scope=np_enter(NP_DECODE);
    int rc=na_decode_unprofiled(s,frame,tick,g);
    np_leave(scope);return rc;
}
static inline int na_wait(struct na_session *s,const na_u32 *target)
{
    unsigned poll;
    na_u32 st;
    for(poll=0;poll<s->polls;poll++){
        if(!na_read(s,16,&st))return na_fail(s);
        if(st==3){
            if(!na_token(s,target) || !na_expect(s,16,3))return na_fail(s);
            break;
        }
        if(st!=0)return na_fail(s);
    }
    if(poll==s->polls)return na_fail(s);
    return 0;
}
static inline int na_exchange("""),
        ("unsigned g,f,i,n,nn,pages=0,poll;", "unsigned g,f,i,n,nn,pages=0,scope;\n    int wait_rc;"),
        ("config?0:tick+1},st,expect[3];", "config?0:tick+1},expect[3];"),
        ("""    for(poll=0;poll<s->polls;poll++){
        if(!na_read(s,16,&st))return na_fail(s);
        if(st==3){
            if(!na_token(s,target) || !na_expect(s,16,3))return na_fail(s);
            break;
        }
        if(st!=0)return na_fail(s);
    }
    if(poll==s->polls || !na_guard(s) || s->io->acquire(s->ctx))return na_fail(s);""",
         """    scope=np_enter(NP_WAIT);
    wait_rc=na_wait(s,target);
    np_leave(scope);
    if(wait_rc)return -1;
    if(!na_guard(s) || s->io->acquire(s->ctx))return na_fail(s);"""),
        ("unsigned i,j,n=0,h=s->model.hidden,k=0;", "unsigned i,j,n=0,h=s->model.hidden,k=0;\n    unsigned scope=np_enter(NP_ENCODE);"),
        ("    for(i=0;i<h;i++){\n        na_s64 sum=0;", "    np_leave(scope);scope=np_enter(NP_ACCUM);\n    for(i=0;i<h;i++){\n        na_s64 sum=0;"),
        ("        s->currents[h+i]=sum;\n    }\n}", "        s->currents[h+i]=sum;\n    }\n    np_leave(scope);\n}"),
    ))
    return s.encode("ascii")


def owner(raw):
    pinned(raw, OWNER_BLOB)
    s = trace.live_owner(raw).decode("ascii")
    s = edits(s, (
        ("#define APP_FRAME_BYTES 84U /* compact 68B + raw start/end ns */",
         "#define APP_FRAME_BYTES NP_FRAME_BYTES /* distinct profiling record */\nstatic struct np_cal calibration;"),
        ("    struct arm_smccc_res r;\n    arm_smccc_smc(APP_FID,op,a,b,0,0,0,0,&r);",
         "    struct arm_smccc_res r;\n    unsigned scope=np_enter(NP_SMC);\n    arm_smccc_smc(APP_FID,op,a,b,0,0,0,0,&r);\n    np_leave(scope);"),
        ("    *v=readl((u8 __iomem *)csr+off);",
         "    {unsigned scope=np_enter(NP_MMIO);\n    *v=readl((u8 __iomem *)csr+off);np_leave(scope);}"),
        ("    writel(v,(u8 __iomem *)csr+off);",
         "    {unsigned scope=np_enter(NP_MMIO);\n    writel(v,(u8 __iomem *)csr+off);np_leave(scope);}"),
        ("    memcpy((u8 *)pool_cpu+slot*256U,raw,256U);staged_pages++;return 0;",
         "    {unsigned scope=np_enter(NP_TRANSFER);\n    memcpy((u8 *)pool_cpu+slot*256U,raw,256U);np_leave(scope);}\n    staged_pages++;return 0;"),
        ("    dma_wmb();published=true;return 0;",
         "    {unsigned scope=np_enter(NP_TRANSFER);dma_wmb();np_leave(scope);}\n    published=true;return 0;"),
        ("    dma_rmb();acquired=true;return 0;",
         "    {unsigned scope=np_enter(NP_TRANSFER);dma_rmb();np_leave(scope);}\n    acquired=true;return 0;"),
        ("    memcpy(raw,(u8 *)pool_cpu+slot*256U,256U);return 0;",
         "    {unsigned scope=np_enter(NP_TRANSFER);\n    memcpy(raw,(u8 *)pool_cpu+slot*256U,256U);np_leave(scope);}\n    return 0;"),
        ("static bool capture_valid;", """static void app_profile_put64(u8 *p,u64 v)
{
    na_put(p,(u32)v);na_put(p+4,(u32)(v>>32));
}
static void app_profile_capture(u8 *p)
{
    unsigned j;
    for(j=0;j<NP_BUCKETS;j++){
        app_profile_put64(p+8*j,np.ns[j]);
        na_put(p+64+4*j,np.entries[j]);
    }
    app_profile_put64(p+96,np.samples);
    app_profile_put64(p+104,calibration.min);
    app_profile_put64(p+112,calibration.max);
    app_profile_put64(p+120,calibration.sum);
}
static bool capture_valid;"""),
        ("    for(i=0;i<APP_FRAMES;i++){\n        u64 begin_ns=",
         "    if(!np_calibrate(&calibration,ktime_get_raw_ns))goto done;\n    for(i=0;i<APP_FRAMES;i++){\n        u64 begin_ns="),
        ("        u8 *timing=capture+i*APP_FRAME_BYTES+68U;",
         "        u8 *timing=capture+i*APP_FRAME_BYTES+68U;\n        np_begin(begin_ns,ktime_get_raw_ns);"),
        ("        if(end_ns<=begin_ns)goto done;",
         "        if(!np_finish(end_ns) || !np_track_a())goto done;"),
        ("na_put(timing+8,(u32)end_ns);na_put(timing+12,(u32)(end_ns>>32));",
         "na_put(timing+8,(u32)end_ns);na_put(timing+12,(u32)(end_ns>>32));\n        app_profile_capture(timing+16);"),
        ("done:\n    if(rc)", "done:\n    np_abort();\n    if(rc)"),
    ))
    return s.encode("ascii")


def review_capture(raw, model):
    if len(raw) != population.FRAMES*FRAME_BYTES:
        raise ValueError("profile capture extent")
    compact = bytearray()
    rows = []
    calibration = None
    for i in range(population.FRAMES):
        frame = raw[i*FRAME_BYTES:(i+1)*FRAME_BYTES]
        compact.extend(frame[:84])
        begin, end = struct.unpack_from("<QQ", frame, 68)
        values = struct.unpack_from("<8Q8I4Q", frame, 84)
        ns, counts = values[:8], values[8:16]
        samples, lo, hi, total = values[16:]
        if not 0 < begin < end or sum(ns) != end-begin:
            raise ValueError("profile interval coverage")
        if counts[:5] != (0,26,26,109,383) or counts[5]<54 or counts[6:] != (27,162):
            raise ValueError("profile scope counts")
        if samples != 2+2*sum(counts) or not lo <= hi or not CAL_PAIRS*lo <= total <= CAL_PAIRS*hi:
            raise ValueError("profile clock accounting")
        if calibration is not None and calibration != (lo,hi,total):
            raise ValueError("profile calibration drift")
        calibration = (lo,hi,total)
        rows.append(dict(frame=i+1, duration_ns=dict(zip(BUCKETS,ns)),
                         scope_entries=dict(zip(BUCKETS,counts)), clock_samples=samples))
    base = population.review_capture(bytes(compact), model)
    return dict(base, profile=PROFILE, hardware_trace=False,
                capture_sha256=trace.q.sha(raw), compact_projection_sha256=base["capture_sha256"],
                calibration=dict(pairs=CAL_PAIRS,min_ns=calibration[0],max_ns=calibration[1],
                                 sum_ns=calibration[2]), component_rows=rows,
                total_profiler_overhead_measured=False, physical_acceptance=False)


def candidate(workload):
    files, original = trace.candidate(workload)
    base_runtime=(ROOT/RUNTIME).read_bytes()
    base_owner=(ROOT/OWNER).read_bytes()
    files[RUNTIME]=runtime(base_runtime)
    files[OWNER]=owner(base_owner)
    files[ACCOUNT]=(ROOT/ACCOUNT).read_bytes()
    meta=json.loads(files["workload.json"])
    meta.update(profile=PROFILE, frame_bytes=FRAME_BYTES,
                capture_bytes=population.FRAMES*FRAME_BYTES)
    files["workload.json"]=(json.dumps(meta,indent=2)+"\n").encode()
    manifest=dict(profile=PROFILE, status="PROFILE_SOURCE_ONLY_NO_NATIVE_RELEASE",
                  reference=original, runtime_blob=RUNTIME_BLOB, owner_blob=OWNER_BLOB,
                  candidate_sha256={k:trace.q.sha(v) for k,v in files.items()},
                  buckets=BUCKETS, frame_bytes=FRAME_BYTES, calibration_pairs=CAL_PAIRS,
                  native_route=False, firmware_binding=False, physical_authorized=False)
    return files,manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workload",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.absolute()
    if out.parent.resolve()!=base or not out.name.startswith("m08_application_track_a_profile_source_"):
        p.error("new source-only M08 evidence directory required")
    files,manifest=candidate(a.workload)
    out.mkdir(exist_ok=False)
    for name,raw in files.items():
        dst=out/name
        dst.parent.mkdir(parents=True,exist_ok=True)
        with dst.open("xb") as f:f.write(raw)
    with (out/"source_manifest.json").open("x") as f:
        json.dump(manifest,f,indent=2);f.write("\n")
    print("M08_TRACK_A_PROFILE_SOURCE_PREPARED_ONLY")


if __name__=="__main__":
    main()
