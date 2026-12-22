#!/usr/bin/env python3
"""Paired Option B instrumentation overhead on a host callback model only."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
FILES=("kernel/m08_application_native.h","kernel/m08_option_b_runtime.h",
       "kernel/m08_option_b_timed.h","kernel/m08_option_b_scaled_timed.h",
       "kernel/m08_option_b_profile.h","tests/m08_option_b_runtime_test.c",
       "tests/m08_option_b_overhead_runtime_test.c","scripts/m08_option_b_overhead.py")
FLAGS=("-std=c11","-O2","-Wall","-Wextra","-Werror","-pedantic")
PAIRS=128
CAL=128
PHYSICAL_MEDIAN_NS={32:84282053,1000:93631016}

def need(ok,why):
    if not ok:
        raise ValueError(why)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def stats(values):
    need(bool(values) and all(math.isfinite(x) for x in values),"nonfinite/empty sample")
    return dict(n=len(values),min=min(values),median=statistics.median(values),
        p95_nearest_rank=sorted(values)[math.ceil(.95*len(values))-1],
        max=max(values),mean=statistics.mean(values))

def parse(stdout,hidden):
    lines=stdout.splitlines()
    need(len(lines)==PAIRS+CAL+2 and lines[-1]==
         f"M08_OPTION_B_OVERHEAD_MODEL_PASS hidden={hidden} pairs={PAIRS}",
         "missing complete host benchmark marker/extent")
    model=lines[0].split()
    need(len(model)==8 and model[0]=="MODEL","model marker")
    h,delta,plain_samples,profile_samples,ops,budget,negative=map(int,model[1:])
    need(h==hidden and delta==1688*7 and plain_samples==2 and profile_samples==1690
         and ops==2453 and budget==26980 and negative==1,"model clock/negative check")
    pairs=[]
    for i,line in enumerate(lines[1:1+PAIRS]):
        f=line.split()
        need(len(f)==12 and f[0]=="PAIR","pair row geometry")
        h,index,order,plain,profile,plain_outer,profile_outer,ps,qs,n,mmio=map(int,f[1:])
        need(h==hidden and index==i and order==i%2 and 0<plain<=plain_outer
             and 0<profile<=profile_outer and ps==2 and qs==1690 and n==ops
             and mmio==785,"pair order/bounds/callback count drift")
        pairs.append(dict(index=i,order="profile_first" if order else "baseline_first",
            baseline_service_ns=plain,profile_service_ns=profile,
            baseline_outer_ns=plain_outer,profile_outer_ns=profile_outer,
            service_delta_ns=profile-plain,outer_delta_ns=profile_outer-plain_outer,
            baseline_meter_reads=ps,profile_meter_reads=qs,callback_events=n,mmio=mmio))
    gaps=[]
    for i,line in enumerate(lines[1+PAIRS:-1]):
        f=line.split()
        need(len(f)==4 and f[0]=="CAL","calibration row")
        h,index,gap=map(int,f[1:])
        need(h==hidden and index==i and gap>=0,"calibration order/value")
        gaps.append(gap)
    d=stats([x["service_delta_ns"] for x in pairs])
    return dict(hidden=hidden,model_clock_ns_per_sample=7,model_callback_ns=11,
        model_extra_service_ns=delta,model_exact_callback_sequence_equal=True,
        model_deadline_negative_fail_closed=True,model_positive_deadline_budget_ns=budget,
        baseline_service_ns=stats([x["baseline_service_ns"] for x in pairs]),
        profile_service_ns=stats([x["profile_service_ns"] for x in pairs]),
        paired_service_delta_ns=d,
        paired_outer_delta_ns=stats([x["outer_delta_ns"] for x in pairs]),
        paired_service_relative_pct=stats([100*x["service_delta_ns"]/x["baseline_service_ns"] for x in pairs]),
        by_order={order:stats([x["service_delta_ns"] for x in pairs if x["order"]==order])
                  for order in ("baseline_first","profile_first")},
        adjacent_raw_clock_gap_ns=stats(gaps),adjacent_raw_clock_gaps_ns=gaps,
        illustrative_host_median_delta_over_accepted_physical_median_pct=
            100*d["median"]/PHYSICAL_MEDIAN_NS[hidden],
        illustrative_fraction_not_device_measurement=True,pairs=pairs)

def run():
    compact=(ROOT/FILES[2]).read_bytes()
    scaled=(ROOT/FILES[3]).read_bytes()
    need(compact.replace(b'M08_OPTION_B_TIMED_H',b'M08_OPTION_B_SCALED_TIMED_H').replace(
        b's->hidden!=32',b's->hidden!=1000')==scaled,'timed helper common declarations drift')
    results={}
    with tempfile.TemporaryDirectory() as tmp:
        for hidden in (32,1000):
            exe=Path(tmp)/f"bench{hidden}"
            subprocess.run(["cc",*FLAGS,f"-DBENCH_HIDDEN={hidden}","-I",str(ROOT/"kernel"),
                str(ROOT/"tests/m08_option_b_overhead_runtime_test.c"),"-o",str(exe)],
                check=True,timeout=60)
            r=subprocess.run([str(exe)],capture_output=True,text=True,check=True,timeout=60)
            results[str(hidden)]=parse(r.stdout,hidden)
            results[str(hidden)]["executable_sha256"]=sha(exe)
    return dict(schema="m08-7-2b-host-instrumentation-overhead-v1",
        host_machine=platform.machine(),host_platform=platform.platform(),
        compiler=subprocess.check_output(["cc","--version"],text=True).splitlines()[0],
        flags=list(FLAGS),clock="CLOCK_MONOTONIC_RAW",warmup_pairs=8,
        source_sha256={f:sha(ROOT/f) for f in FILES},geometries=results,
        actual_RTL_simulation=False,actual_KV260_timing=False,actual_SMC_or_AXI=False,
        physical_authorized=False,physical_correction_permitted=False,
        official_TEST_accessed=False)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    need(a.out.is_absolute() and a.out.parent.is_dir() and not a.out.exists()
         and not a.out.is_symlink() and not a.out.resolve().is_relative_to(ROOT.parents[1]),
         "fresh external report required")
    report=run()
    with a.out.open("x") as f:
        json.dump(report,f,indent=2,allow_nan=False);f.write("\n")
    for k,v in report["geometries"].items():
        print(f"hidden={k} paired median service delta ns={v['paired_service_delta_ns']['median']} "
              f"P95={v['paired_service_delta_ns']['p95_nearest_rank']}")
    print("M08_7_2B_HOST_OVERHEAD_PASS geometries=2 pairs=256 model_deadline_negatives=2")
    print(a.out)

if __name__=="__main__":
    main()
