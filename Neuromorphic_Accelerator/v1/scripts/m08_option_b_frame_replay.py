#!/usr/bin/env python3
"""Autonomous frame RTL with exact pinned TRAIN-derived pool, no board."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

import m08_option_b_tick_replay as tick
import m08_option_b_accumulator_replay as accum
from neuromorphic_accelerator_v1.m08_application_model import schedule

POOL_SHA="739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e"


def frozen_pixel(path,ordinal):
    if type(ordinal) is not int or not 0<=ordinal<1024:
        raise ValueError("frozen ordinal")
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=1024*784:
        raise ValueError("exact original TRAIN-derived pixel pool required")
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=POOL_SHA:
        raise ValueError("exact original TRAIN-derived pixel pool required")
    return raw[ordinal*784:(ordinal+1)*784]


def bitmap_rows(pixels):
    events=schedule(pixels)
    if len(events)!=26 or events[-1]:
        raise ValueError("drain")
    return tuple(sum(1<<i for i in e).to_bytes(112,"little") for e in events[:25])


def run(hidden,directory=None,pixels=None):
    if not shutil.which("iverilog") or not shutil.which("vvp"):
        raise RuntimeError("real Icarus required")
    memory,dense=tick.synthetic(hidden) if directory is None else accum.admitted(directory,hidden)
    pixels=tick.pixels() if pixels is None else pixels
    rows=bitmap_rows(pixels)
    events=schedule(pixels)
    trace,counts,pred,dropped=tick.oracle(dense,hidden,events)
    rtl=tick.ROOT/"rtl/m08"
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
        exe=tmp/"sim"
        subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_frame_engine",
            f"-Ptb_m08_option_b_frame_engine.HIDDEN={hidden}","-o",str(exe),
            *(str(rtl/n) for n in ("m08_option_b_weight_reader.v","m08_option_b_accumulator.v",
                "m08_application_lif24.v","m08_option_b_tick_engine.v","m08_option_b_frame_engine.v",
                "tb_m08_option_b_frame_engine.sv"))],check=True,timeout=30)
        r=subprocess.run(["vvp",str(exe),*args],capture_output=True,text=True,timeout=300)
        marker=f"M08_OPTION_B_AUTONOMOUS_FRAME_PASS hidden={hidden} frames=3 ticks=78 host_tick_commands=0 neurons={26*(hidden+10)} fields={156*(hidden+10)} fault_cases=8"
        if r.returncode or marker not in r.stdout:raise RuntimeError(r.stdout+r.stderr)
        return r.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--images",type=Path,required=True)
    p.add_argument("--pixels",type=Path,required=True)
    p.add_argument("--ordinal",type=int,default=0)
    a=p.parse_args()
    pixels=frozen_pixel(a.pixels,a.ordinal)
    for hidden in (32,1000):print(run(hidden,a.images,pixels),end="")
    print(f"M08_OPTION_B_FROZEN_FRAME_REPLAY_ONLY_KEEP_96 ordinal={a.ordinal} pixels_sha256={hashlib.sha256(pixels).hexdigest()}")


if __name__=="__main__":main()
