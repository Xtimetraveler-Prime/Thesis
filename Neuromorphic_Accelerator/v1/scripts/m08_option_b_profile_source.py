#!/usr/bin/env python3
"""Source-only Option B attribution owner projection and private record audit."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import struct

ROOT=Path(__file__).resolve().parents[1]
OWNERS={
    32:("m08_option_b_population_owner.c","2a4ef36aab2a30756f18f6eab060ed3212cfc545","m08_option_b_timed.h"),
    1000:("m08_option_b_scaled_population_owner.c","2e5c8615172cfe55e6fe3f9d4124fa28b867c090","m08_option_b_scaled_timed.h"),
}
BUCKETS=("residual","deadline","encode","live_inclusive","input_write",
         "control_write","poll_mixed","read_check","private_commit")
CALLS=(0,1,25,32,700,3,27,55,1)
FRAME_BYTES=200

def gitblob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def once(s,old,new):
    if s.count(old)!=1:
        raise ValueError("owner source anchor mismatch: "+old)
    return s.replace(old,new)

def owner_projection(hidden):
    name,digest,timed=OWNERS[hidden]
    raw=(ROOT/"kernel"/name).read_bytes()
    if gitblob(raw)!=digest:
        raise ValueError("accepted owner source identity drift")
    s=raw.decode("ascii")
    s=once(s,'#include "'+timed+'"','#include "m08_option_b_profile.h"')
    s=once(s,"#define APP_FRAME_BYTES NB_TIMED_BYTES","#define APP_FRAME_BYTES NBP_FRAME_BYTES")
    s=once(s,"if(nb_timed_frame(","if(nbp_timed_frame(")
    s=once(s,"M08_OPTION_B_TIMING LINUX_KTIME_GET_RAW_NS frame_bytes=84",
           "M08_OPTION_B_PROFILE_TIMING LINUX_KTIME_GET_RAW_NS frame_bytes=200")
    return s.encode("ascii")

def review(raw,accepted):
    """Compare to independently accepted numeric prefix supplied by caller.
    This function does not authenticate originals or grant physical authority.
    """
    if len(raw)!=1024*FRAME_BYTES or len(accepted)!=1024*84:
        raise ValueError("profile/baseline extent")
    rows=[];last=0
    for i in range(1024):
        record=raw[i*FRAME_BYTES:(i+1)*FRAME_BYTES]
        if record[:68]!=accepted[i*84:i*84+68] or struct.unpack_from("<I",record)[0]!=i+1:
            raise ValueError("profile numeric/traffic mismatch")
        start,end=struct.unpack_from("<QQ",record,68)
        ns=struct.unpack_from("<9Q",record,84)
        calls=struct.unpack_from("<9I",record,156)
        samples,=struct.unpack_from("<Q",record,192)
        if not 0<start or not last<=start<end or end-start>5_000_000_000 or (
            calls!=CALLS or samples!=2+2*sum(calls) or sum(ns)!=end-start):
            raise ValueError("profile time/call accounting mismatch")
        rows.append(dict(ordinal=i,service_ns=end-start,exclusive_ns=dict(zip(BUCKETS,ns)),
                         clock_reads=samples))
        last=end
    total=sum(x["service_ns"] for x in rows)
    shares={k:sum(x["exclusive_ns"][k] for x in rows)/total for k in BUCKETS}
    return dict(schema="m08-option-b-profile-source-review-v1",frames=rows,
        summed_exclusive_fraction=shares,
        median_service_ns=statistics.median(x["service_ns"] for x in rows),
        capture_sha256=hashlib.sha256(raw).hexdigest(),
        physical_acceptance=False,physical_authorized=False,
        isolated_PL_compute_measured=False)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hidden",type=int,choices=(32,1000),required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    raw=owner_projection(a.hidden)
    if not a.out.is_absolute() or a.out.resolve().is_relative_to(ROOT.parents[1]):
        raise ValueError("fresh external output directory required")
    a.out.mkdir(exist_ok=False)
    (a.out/"m08_option_b_profile_owner.c").write_bytes(raw)
    files={"m08_option_b_profile_owner.c":hashlib.sha256(raw).hexdigest()}
    for name in ("m08_option_b_profile.h","m08_option_b_runtime.h","m08_option_b_timed.h","m08_application_native.h"):
        data=(ROOT/"kernel"/name).read_bytes()
        (a.out/name).write_bytes(data)
        files[name]=hashlib.sha256(data).hexdigest()
    (a.out/"source_only.json").write_text(json.dumps(dict(hidden=a.hidden,files=files,
        status="SOURCE_ONLY_NO_NATIVE_OR_PHYSICAL_AUTHORITY",
        frame_bytes=FRAME_BYTES,physical_authorized=False),indent=2)+"\n")
    print("M08_OPTION_B_PROFILE_OWNER_SOURCE_ONLY_PASS hidden="+str(a.hidden))

if __name__=="__main__":
    main()
