#!/usr/bin/env python3
"""Actual Icarus replay of the four admitted NWB1 images, offline only.

Expected sums are calculated by destination-major traversal of decoded
signed values; they are simulation-only, not an accelerator input or boot
package. No pixel pool, official TEST, future spikes, or physical access.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from neuromorphic_accelerator_v1 import m08_option_b_memory as m
from neuromorphic_accelerator_v1 import m08_option_b_weights as w


def active(t,layer,src):
    if t==0:return ()
    if t==1:return tuple(range(src))
    if t==2:return tuple(i for i in range(src) if i%(3 if layer else 7)==0)
    if t==3:return (src-1,)
    raise ValueError("tick")


def expected_lines(dense,hidden):
    for t in range(4):
        for layer,rows in enumerate(dense):
            selected=active(t,layer,hidden if layer else 784)
            currents=[sum(row[i] for i in selected) for row in rows]
            for start in range(0,len(currents),16):
                values=currents[start:start+16]
                raw=struct.pack("<16i",*(values+[0]*(16-len(values))))
                yield raw[::-1].hex()


def admitted(directory,hidden):
    plan=m.plan(hidden)
    name="track_a" if hidden==32 else "track_b"
    extent=plan["regions"][1]["aligned_end"]
    memory=bytearray(extent);dense=[]
    for row,pin in zip(plan["layers"],m.PINS[hidden]):
        path=directory/(name+"_"+row["name"]+".nwb")
        if path.is_symlink() or not path.is_file():
            raise ValueError("missing admitted image: "+str(path))
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=pin:
            raise ValueError("image identity: "+str(path))
        d=w.decode(raw)
        if (d.sources,d.destinations,d.width,d.stride)!=(row["sources"],row["destinations"],1,row["stride"]):
            raise ValueError("image geometry")
        start=row["image_offset"]
        memory[start:start+len(raw)]=raw
        dense.append(d.dense())
    return bytes(memory),tuple(dense)


# The expanded full-active scaled RAM test has more simulated edges than
# the original bank. Retain both a simulated-time watchdog in the bench and
# a finite host deadline. Never classify a timeout as success.
SIM_TIMEOUT_SECONDS={32:60,1000:240}

def run_vvp(args,hidden):
    timeout=SIM_TIMEOUT_SECONDS[hidden]
    try:
        return subprocess.run(args,capture_output=True,text=True,timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        def tail(raw):
            if isinstance(raw,bytes):raw=raw.decode(errors="replace")
            return "\n".join((raw or "").splitlines()[-12:]) or "<no output>"
        raise RuntimeError(
            f"Accumulator simulation timed out: hidden={hidden} wall_seconds={timeout}. "
            "This is NOT a pass. Last flushed simulator output:\n"
            +tail(exc.stdout)+"\nSimulator stderr:\n"+tail(exc.stderr)
        ) from exc

def run(hidden,directory=None):
    if not shutil.which("iverilog") or not shutil.which("vvp"):
        raise RuntimeError("real Icarus required")
    rtl=ROOT/"rtl/m08"
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);exe=tmp/"sim"
        subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_accumulator",
            f"-Ptb_m08_option_b_accumulator.HIDDEN={hidden}","-o",str(exe),
            *(str(rtl/n) for n in ("m08_option_b_weight_reader.v","m08_option_b_accumulator.v",
                                   "tb_m08_option_b_accumulator.sv"))],check=True,timeout=30)
        args=["vvp",str(exe)]
        if directory is not None:
            memory,dense=admitted(directory,hidden)
            mem=tmp/"memory.hex";exp=tmp/"expected.hex"
            mem.write_text("".join(memory[i:i+16][::-1].hex()+"\n" for i in range(0,len(memory),16)))
            exp.write_text("\n".join(expected_lines(dense,hidden))+"\n")
            args.extend(("+MEM="+str(mem),"+EXP="+str(exp)))
        r=run_vvp(args,hidden)
        if r.returncode:
            raise RuntimeError(r.stdout+r.stderr)
        rows=784+hidden+len(active(2,0,784))+len(active(2,1,hidden))+2
        beats=(784+len(active(2,0,784))+1)*((hidden+15)//16)+hidden+len(active(2,1,hidden))+1
        marker=f"M08_OPTION_B_ACCUMULATOR_PASS hidden={hidden} trained={int(directory is not None)} rows={rows} beats={beats} sums={5*(hidden+10)} fault_cases={13 if hidden==1000 else 11}"
        if marker not in r.stdout:raise ValueError(r.stdout+r.stderr)
        return r.stdout


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--images",type=Path,required=True)
    a=p.parse_args()
    for hidden in (32,1000):print(run(hidden,a.images),end="")
    print("M08_OPTION_B_TRAINED_ACCUMULATION_REPLAY_ONLY_KEEP_96")


if __name__=="__main__":main()
