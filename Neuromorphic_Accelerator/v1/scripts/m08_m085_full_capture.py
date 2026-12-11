#!/usr/bin/env python3
"""Test4 full workload plus final pool; PC comparison only."""
import hashlib
import m08_m085_inference_capture as inference
import m08_m085_commission_capture as commission

CAPTURES=25
PAGE=256
POOL=65536
OUTPUT=CAPTURES*PAGE+POOL

def input_image():
    # Exactly original uncomputed input, preserve Test3 nonzero sentinels.
    return commission.commissioning_input()

def review(data):
    if len(data)!=OUTPUT:raise ValueError("full capture length")
    saved,final=data[:CAPTURES*PAGE],data[CAPTURES*PAGE:]
    result=inference.review(saved)
    initial=input_image()
    if final[6*PAGE:7*PAGE]!=saved[:PAGE] or final[7*PAGE:]!=initial[7*PAGE:]:
        raise ValueError("edge or sentinel mismatch")
    for slot in range(6):
        if final[slot*PAGE:(slot+1)*PAGE]!=saved[(19+slot)*PAGE:(20+slot)*PAGE]:
            raise ValueError("final neural page mismatch: "+str(slot))
    return dict(result,status="FULL_INFERENCE_AND_FINAL_POOL_NUMERICAL_PARITY_ONLY",
                final_pool_bytes=POOL,sentinel_bytes_verified=POOL-7*PAGE,
                capture_sha256=hashlib.sha256(data).hexdigest(),
                physical_ddr_verified=False,allocation_release_authorized=False)
