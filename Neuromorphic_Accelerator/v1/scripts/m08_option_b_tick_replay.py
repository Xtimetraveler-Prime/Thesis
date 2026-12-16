#!/usr/bin/env python3
"""Offline causal RTL replay, frozen scalar oracle, deterministic synthetic pixels.

Weights may be owner-admitted NWB1; inputs are deliberately not the frozen
population. Expected values are TB-only. No oracle output enters DUT ports.
"""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

import m08_option_b_accumulator_replay as accum
from neuromorphic_accelerator_v1 import m08_option_b_memory as m
from neuromorphic_accelerator_v1 import m08_option_b_weights as w
from neuromorphic_accelerator_v1.m08_application_model import schedule

ROOT=accum.ROOT
sys.path.insert(0,str(ROOT.parents[1]/"Loihi_Digital_Twin/v3/src"))
from loihi_twin_v2.p06_integer_oracle import LIFState,LIFParameters,lif_step


def pixels():
    # A bounded activity stimulus, not MNIST or a population/accuracy claim.
    return bytes((64+(37*i)%192) if i<96 else 0 for i in range(784))


def synthetic(hidden):
    dense=(tuple(tuple((a*3+d*5)%101-50 for a in range(784)) for d in range(hidden)),
           tuple(tuple((a*7+d*11)%39-19 for a in range(hidden)) for d in range(10)))
    p=m.plan(hidden);memory=bytearray(p["regions"][1]["aligned_end"])
    for l,rows in zip(p["layers"],dense):
        raw=w.encode(rows);off=l["image_offset"];memory[off:off+len(raw)]=raw
    return bytes(memory),dense


def oracle(dense,hidden,events):
    if len(events)!=26 or events[-1] or any(len(set(e))!=len(e) for e in events):
        raise ValueError("causal events")
    states=[LIFState() for _ in range(hidden+10)]
    counts=[0]*(hidden+10);previous=();trace=[]
    params=[LIFParameters(4096,4096,32 if i<hidden else 8) for i in range(hidden+10)]
    for external in events:
        currents=[sum(row[a] for a in external) for row in dense[0]]
        currents.extend(sum(row[a] for a in previous) for row in dense[1])
        records=[];fired=[]
        for i,value in enumerate(currents):
            result=lif_step(states[i],params[i],value)
            states[i]=result.state;counts[i]+=int(result.spiked)
            if result.spiked and i<hidden:fired.append(i)
            records.append((value,states[i].current,states[i].voltage,
                            states[i].refractory_remaining,counts[i],int(result.spiked)))
        trace.append(tuple(records));previous=tuple(fired)
    output=tuple(counts[hidden:])
    return tuple(trace),output,max(range(10),key=output.__getitem__),previous


def groups(trace,hidden):
    for tick in trace:
        for layer in (tick[:hidden],tick[hidden:]):
            for start in range(0,len(layer),16):
                raw=b"".join(struct.pack("<iiiHBB",*r) for r in layer[start:start+16])
                yield raw.ljust(256,b"\0")[::-1].hex()


def run(hidden,directory=None):
    if not shutil.which("iverilog") or not shutil.which("vvp"):
        raise RuntimeError("real Icarus required")
    memory,dense=synthetic(hidden) if directory is None else accum.admitted(directory,hidden)
    events=schedule(pixels())
    trace,counts,pred,dropped=oracle(dense,hidden,events)
    rtl=ROOT/"rtl/m08"
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        files={"MEM":"".join(memory[i:i+16][::-1].hex()+"\n" for i in range(0,len(memory),16)),
               "EVENTS":"".join(f"{sum(1<<i for i in e):0196x}\n" for e in events),
               "EXP":"\n".join(groups(trace,hidden))+"\n",
               "FINAL":f"{(pred<<50)|sum(c<<(5*i) for i,c in enumerate(counts)):014x}\n",
               "DROP":f"{sum(1<<i for i in dropped):x}\n"}
        args=[]
        for key,value in files.items():
            path=tmp/(key+".hex");path.write_text(value);args.append("+"+key+"="+str(path))
        exe=tmp/"sim"
        subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_tick_engine",
            f"-Ptb_m08_option_b_tick_engine.HIDDEN={hidden}","-o",str(exe),
            *(str(rtl/n) for n in ("m08_option_b_weight_reader.v","m08_option_b_accumulator.v",
              "m08_application_lif24.v","m08_option_b_tick_engine.v","tb_m08_option_b_tick_engine.sv"))],
            check=True,timeout=30)
        r=subprocess.run(["vvp",str(exe),*args],capture_output=True,text=True,timeout=180)
        marker=f"M08_OPTION_B_CAUSAL_TICK_PASS hidden={hidden} ticks=26 groups={26*((hidden+15)//16+1)} neurons={26*(hidden+10)} fields={156*(hidden+10)} fault_cases=8"
        if r.returncode or marker not in r.stdout:raise RuntimeError(r.stdout+r.stderr)
        return r.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--images",type=Path,required=True)
    a=p.parse_args()
    for hidden in (32,1000):print(run(hidden,a.images),end="")
    print("M08_OPTION_B_TRAINED_CAUSAL_TICK_REPLAY_ONLY_KEEP_96")


if __name__=="__main__":main()
