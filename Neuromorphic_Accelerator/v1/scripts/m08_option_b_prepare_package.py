#!/usr/bin/env python3
"""Generate exact admitted Option B owner input, not a boot/deployment package."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from neuromorphic_accelerator_v1 import m08_option_b_memory as m
from neuromorphic_accelerator_v1 import m08_option_b_weights as w
from m08_option_b_frame_replay import POOL_SHA


def sha(data):return hashlib.sha256(data).hexdigest()


def read_exact(path,size,digest):
    if path.is_symlink() or not path.is_file() or path.stat().st_size!=size:
        raise ValueError("invalid input extent: "+str(path))
    data=path.read_bytes()
    if len(data)!=size or sha(data)!=digest:raise ValueError("input identity: "+str(path))
    return data


def payload(images,hidden):
    plan=m.plan(hidden);regions=plan["regions"][:2]
    data=bytearray(regions[-1]["aligned_end"])
    track="track_a" if hidden==32 else "track_b"
    for region,layer,digest in zip(regions,plan["layers"],m.PINS[hidden]):
        raw=read_exact(images/(track+"_"+region["name"]+".nwb"),region["bytes"],digest)
        decoded=w.decode(raw)
        if (decoded.sources,decoded.destinations,decoded.width,decoded.stride)!=(
            layer["sources"],layer["destinations"],1,layer["stride"]):
            raise ValueError("canonical geometry")
        off=region["offset"];data[off:off+len(raw)]=raw
    return bytes(data)


def c_array(name,raw):
    rows=[",".join(f"0x{v:02x}" for v in raw[i:i+24]) for i in range(0,len(raw),24)]
    return "static const unsigned char "+name+"[]={\n"+",\n".join(rows)+"\n};\n"


def header(hidden,trace,first,frames,weights,pixels):
    return ("/* Generated exact input only; no expected outputs. */\n"
            "#ifndef M08_OPTION_B_WORKLOAD_H\n#define M08_OPTION_B_WORKLOAD_H\n"
            f"#define APP_HIDDEN {hidden}U\n#define APP_LANES 16U\n"
            f"#define APP_TRACE {trace}U\n#define APP_FIRST {first}U\n#define APP_FRAMES {frames}U\n"
            +c_array("app_weight_image",weights)+c_array("app_pixels",pixels)+"#endif\n").encode()


def prepare(images,pool,hidden,trace,first,frames,out):
    if hidden not in m.PINS or trace not in (0,1) or not 0<=first<1024 or not 1<=frames<=1024-first or (trace and frames!=1):
        raise ValueError("admitted contiguous workload; traced pilot exactly one frame")
    if out.exists() or out.is_symlink():raise ValueError("new output directory required")
    raw=read_exact(pool,1024*784,POOL_SHA)
    pixels=raw[first*784:(first+frames)*784]
    weights=payload(images,hidden)
    generated=header(hidden,trace,first,frames,weights,pixels)
    result=dict(status="M08_OPTION_B_INPUT_PACKAGE_REVIEW_ONLY",hidden=hidden,lanes=16,trace=trace,
                first=first,frames=frames,pool_sha256=POOL_SHA,pixels_sha256=sha(pixels),
                weight_sha256=sha(weights),weight_bytes=len(weights),
                image_sha256=list(m.PINS[hidden]),header_sha256=sha(generated),
                reservation_bytes=m.RESERVATION,physical_authorized=False,boot_package=False)
    out.mkdir()
    (out/"m08_option_b_workload.h").write_bytes(generated)
    (out/"weight_image.bin").write_bytes(weights)
    (out/"manifest.json").write_text(json.dumps(result,indent=2)+"\n")
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--images",type=Path,required=True);p.add_argument("--pixels",type=Path,required=True)
    p.add_argument("--hidden",type=int,choices=(32,1000),required=True)
    p.add_argument("--trace",type=int,choices=(0,1),default=1)
    p.add_argument("--first",type=int,default=0);p.add_argument("--frames",type=int,default=1)
    p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    print(json.dumps(prepare(a.images,a.pixels,a.hidden,a.trace,a.first,a.frames,a.out),indent=2))


if __name__=="__main__":main()
