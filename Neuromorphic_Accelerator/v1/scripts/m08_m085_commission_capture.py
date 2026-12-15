#!/usr/bin/env python3
"""PC-only commissioning input and independent two-page / whole-pool review.
No physical provenance or release authorization.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import m08_paged_m06_lif_fixture as fixture
from m08_m085_inference_capture import input_image

POOL=65536
PAGE=256
OUTPUT=POOL+2*PAGE

def require(ok,msg):
    if not ok:raise ValueError(msg)

def commissioning_input():
    # Seven real workload slots, no oracle answers in any input slot.
    # Distinct nonzero address-dependent sentinel bytes outside the RTL aperture.
    return input_image()[:7*PAGE]+bytes(((i*73)^(i>>8)^0xa5)&255
                                      for i in range(7*PAGE,POOL))

def review(data):
    require(len(data)==OUTPUT,"expected two saved pages plus full 64 KiB pool")
    initial=commissioning_input()
    edge,neural,final=data[:PAGE],data[PAGE:2*PAGE],data[2*PAGE:]
    require(edge==initial[6*PAGE:7*PAGE],"edge page changed")
    require(neural==final[:PAGE] and edge==final[6*PAGE:7*PAGE],
            "capture differs from final pool")
    require(final[PAGE:6*PAGE]==initial[PAGE:6*PAGE],"untouched neural slots changed")
    require(final[7*PAGE:]==initial[7*PAGE:],"out-of-aperture sentinel changed")
    require(neural!=initial[:PAGE],"neural SAVE did not change input page")
    w=struct.unpack("<64I",neural)
    fixture.audit_page(w,0,0,post_compute=True)
    golden=fixture.golden_words()
    for n in range(6):
        base=n*10
        actual=(w[base+4],w[base],w[base+8],w[base+9])
        expected=(golden[4*n],golden[4*n+1],golden[4*n+2]&1,golden[4*n+3])
        require(actual==expected,f"neuron {n} mismatch: {actual} != {expected}")
    return {"status":"BOUNDED_COMMISSIONING_NUMERICAL_PARITY_ONLY",
            "commands_expected":6,"saved_pages":2,"neurons":6,"comparisons":24,
            "untouched_neural_bytes_verified":5*PAGE,
            "sentinel_bytes_verified":POOL-7*PAGE,
            "capture_sha256":hashlib.sha256(data).hexdigest(),
            "physical_ddr_verified":False,"physical_dma_allowed":False,
            "allocation_release_authorized":False}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="action",required=True)
    a=sub.add_parser("export-input");a.add_argument("directory",type=Path)
    b=sub.add_parser("review");b.add_argument("capture",type=Path)
    args=ap.parse_args()
    try:
        if args.action=="export-input":
            args.directory.mkdir(mode=0o700)
            image=commissioning_input()
            with (args.directory/"commission_input.bin").open("xb") as f:f.write(image)
            result={"status":"PC_INPUT_ONLY_NOT_PHYSICAL_RELEASE","bytes":len(image),
                    "sha256":hashlib.sha256(image).hexdigest(),"golden_embedded":False}
        else:result=review(args.capture.read_bytes())
        print(json.dumps(result,indent=2,sort_keys=True))
        return 0
    except (OSError,ValueError) as exc:
        print("COMMISSIONING_REJECTED: "+str(exc),file=sys.stderr)
        return 2
if __name__=="__main__":raise SystemExit(main())
