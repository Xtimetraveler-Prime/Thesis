#!/usr/bin/env python3
"""Read-only timed population capture auditor; no board or native operations."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import struct

ORACLE_SHA="ae14354c1d70b887de351cea82b273a07b0ac97c19eef639000f1bdaf6e5a2f1"
COMPACT_SHA="d90e3aebe7a2d6af2c4b27a18d16bd4ca1b0032453dfe6ffe59d94ae2fe3c64d"
FRAME=struct.Struct("<17IQQ")
LIMIT=5_000_000_000


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def expected(raw):
    if sha(raw)!=ORACLE_SHA:
        raise ValueError("exact original population oracle required")
    report=json.loads(raw)
    rows=report["rows"]
    compact=b"".join(struct.pack("<17I",r["frame"],r["prediction"],*r["counts"],
        1,r["read_bursts"],r["write_bursts"],r["axi_bytes"],0) for r in rows)
    if len(compact)!=68*1024 or sha(compact)!=COMPACT_SHA:
        raise ValueError("oracle compact identity")
    return compact,rows


def compare(raw,compact):
    if len(compact)!=1024*68 or len(raw)!=1024*FRAME.size:
        raise ValueError("population capture extent")
    times=[];last=0
    for i in range(1024):
        p=raw[i*FRAME.size:(i+1)*FRAME.size]
        if p[:68]!=compact[i*68:(i+1)*68]:
            raise ValueError(f"numeric/traffic mismatch frame={i+1}")
        start,end=struct.unpack_from("<QQ",p,68)
        if not start or start<last or end<=start or end-start>LIMIT:
            raise ValueError(f"service timing frame={i+1}")
        times.append(end-start);last=end
    first=struct.unpack_from("<Q",raw,68)[0]
    span=last-first
    return dict(frames=1024,matched_counts=10240,matched_predictions=1024,
        mean_ns=statistics.mean(times),median_ns=statistics.median(times),
        p95_ns=sorted(times)[math.ceil(.95*len(times))-1],
        min_ns=min(times),max_ns=max(times),sum_ns=sum(times),span_ns=span,
        gap_ns=span-sum(times),span_images_per_s=1024e9/span,
        capture_sha256=sha(raw),service_ns=times)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--oracle",type=Path,required=True)
    p.add_argument("--capture",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    compact,_=expected(a.oracle.read_bytes())
    r=compare(a.capture.read_bytes(),compact)
    r.update(status="M08_OPTION_B_TIMED_CAPTURE_REVIEW_ONLY",
             physical_acceptance=False,physical_authorized=False,
             clock_contract="LINUX_KTIME_GET_RAW_NS")
    with a.out.open("x") as f:
        json.dump(r,f,indent=2);f.write("\n")
    print(json.dumps({k:v for k,v in r.items() if k!="service_ns"},indent=2))


if __name__=="__main__":main()
