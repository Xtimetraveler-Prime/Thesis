#!/usr/bin/env python3
"""Paired baseline/cache actual RTL replay; no hardware timing claim."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import m08_option_b_frame_replay as frame
import m08_option_b_tick_replay as tick
import m08_option_b_accumulator_replay as accum
from neuromorphic_accelerator_v1.m08_application_model import schedule

METRIC=re.compile(r"M08_OPTION_B_CACHE_METRIC hidden=(\d+) cache=(\d+) frame=(\d+) logical=(\d+) backing=(\d+) cycles=(\d+)")


def compare(hidden,directory=None,pixels=None):
    if not shutil.which("iverilog") or not shutil.which("vvp"):
        raise RuntimeError("real Icarus required")
    memory,dense=tick.synthetic(hidden) if directory is None else accum.admitted(directory,hidden)
    pixels=tick.pixels() if pixels is None else pixels
    rows=frame.bitmap_rows(pixels)
    trace,counts,pred,dropped=tick.oracle(dense,hidden,schedule(pixels))
    rtl=tick.ROOT/"rtl/m08"
    report={}
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        files={"MEM":"".join(memory[i:i+16][::-1].hex()+"\n" for i in range(0,len(memory),16)),
               "EVENTS":"".join(row[:98][::-1].hex()+"\n" for row in rows)+"0"*196+"\n",
               "EXP":"\n".join(tick.groups(trace,hidden))+"\n",
               "FINAL":f"{(pred<<50)|sum(c<<(5*i) for i,c in enumerate(counts)):014x}\n",
               "DROP":f"{sum(1<<i for i in dropped):x}\n"}
        args=[]
        for key,value in files.items():
            path=tmp/(key+".hex");path.write_text(value);args.append("+"+key+"="+str(path))
        for cache in (0,1):
            exe=tmp/f"sim{cache}"
            subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_cache_frame",
                f"-Ptb_m08_option_b_cache_frame.HIDDEN={hidden}",f"-Ptb_m08_option_b_cache_frame.CACHE={cache}",
                "-o",str(exe),*(str(rtl/n) for n in (
                    "m08_option_b_weight_reader.v","m08_option_b_accumulator.v",
                    "m08_application_lif24.v","m08_option_b_tick_engine.v","m08_option_b_frame_engine.v",
                    "m08_option_b_weight_cache.v","m08_option_b_cached_frame.v","tb_m08_option_b_cache_frame.sv"))],
                check=True,timeout=30)
            r=subprocess.run(["vvp",str(exe),*args],capture_output=True,text=True,timeout=300)
            marker=f"M08_OPTION_B_CACHE_FRAME_PASS hidden={hidden} cache={cache} frames=3 ticks=78 neurons={26*(hidden+10)} fields={156*(hidden+10)} fault_cases=8"
            if r.returncode or marker not in r.stdout:raise RuntimeError(r.stdout+r.stderr)
            results=[]
            for h,c,i,logical,backing,cycles in (map(int,x.groups()) for x in METRIC.finditer(r.stdout)):
                if (h,c,i)!=(hidden,cache,len(results)+1) or backing>logical or cycles<=0:
                    raise ValueError("metric identity")
                results.append(dict(frame=i,logical=logical,backing=backing,cycles=cycles))
            if len(results)!=3:raise ValueError("metric extent")
            report["cached" if cache else "baseline"]=results
    for b,c in zip(report["baseline"],report["cached"]):
        if b["logical"]!=c["logical"] or b["backing"]!=b["logical"]:
            raise ValueError("unmatched logical work")
        c["backing_bytes"]=16*c["backing"]
        c["avoided_backing_beats"]=b["backing"]-c["backing"]
    if hidden==32 and report["cached"][1]["backing"]!=0:
        raise ValueError("warm Track A cache not resident")
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--images",type=Path,required=True)
    p.add_argument("--pixels",type=Path,required=True)
    p.add_argument("--ordinal",type=int,default=0)
    a=p.parse_args()
    pixels=frame.frozen_pixel(a.pixels,a.ordinal)
    report={str(h):compare(h,a.images,pixels) for h in (32,1000)}
    print(json.dumps(dict(status="M08_OPTION_B_CACHE_REPLAY_ONLY_KEEP_96",
        ordinal=a.ordinal,pixels_sha256=hashlib.sha256(pixels).hexdigest(),
        tracks=report,physical_authorized=False,accepted_exchanges_per_live=96),indent=2))


if __name__=="__main__":main()
