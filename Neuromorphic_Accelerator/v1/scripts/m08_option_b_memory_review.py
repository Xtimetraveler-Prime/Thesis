#!/usr/bin/env python3
"""Read existing NWB1 images; emit relative capacity/identity report only."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from neuromorphic_accelerator_v1 import m08_option_b_memory as m
from neuromorphic_accelerator_v1 import m08_option_b_weights as w


def report(directory):
    tracks={}
    for name,hidden in (("track_a",32),("track_b",1000)):
        plan=m.plan(hidden)
        images={}
        for i,(layer,pin) in enumerate(zip(plan["layers"],m.PINS[hidden])):
            p=directory/(name+"_"+layer["name"]+".nwb")
            if p.is_symlink() or not p.is_file():
                raise ValueError("missing regular image: "+str(p))
            raw=p.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=pin:
                raise ValueError("owner NWB1 image identity: "+str(p))
            d=w.decode(raw)
            if (d.sources,d.destinations,d.width,d.stride)!=(layer["sources"],layer["destinations"],1,layer["stride"]):
                raise ValueError("image geometry")
            # Every fetch maps exactly the expected payload byte interval.
            for axon in range(d.sources):
                b=m.beats(hidden,i,axon)
                payload=b"".join(raw[a-layer["image_offset"]:a-layer["image_offset"]+16] for a,_,_,_ in b)
                if payload!=d.payload[axon*d.stride:(axon+1)*d.stride]:
                    raise ValueError("fetch data mismatch")
            images[layer["name"]]=dict(sha256=pin,bytes=len(raw),statistics=d.statistics())
        tracks[name]=dict(images=images,trace_off=plan,trace_on=m.plan(hidden,True))
    return dict(status="M08_OPTION_B_MEMORY_REVIEW_ONLY_KEEP_96",tracks=tracks,
                native_or_physical_authorized=False,accepted_exchanges_per_live=96)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--images",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(report(a.images),indent=2,sort_keys=True))


if __name__=="__main__":main()
