#!/usr/bin/env python3
"""PC-only first-inference input pack and comparison of 25 saved snapshots.

Inputs contain original M02/M03 workload only. Captures are comparison-only;
neither an oracle match nor this tool establishes physical provenance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import m08_paged_m06_lif_fixture as fixture

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def pack(words):
    return struct.pack("<64I", *words)

def input_image():
    return b"".join(pack(fixture.neural_words(n)) for n in range(6)) + pack(fixture.edge_words()) + bytes(65536-1792)

def review(capture):
    need(len(capture) == 25*256, "expected exactly 25 complete saved-page captures")
    pages = [struct.unpack_from("<64I", capture, n*256) for n in range(25)]
    need(pages[0] == fixture.edge_words(), "edge bootstrap page changed")
    golden = fixture.golden_words()
    masks = [0]*32
    checked = [0]*4
    for tick in range(4):
        for slot in range(6):
            page = pages[1+tick*6+slot]
            fixture.audit_page(page, slot, tick, post_compute=True)
            for local in range(fixture.neurons_in_page(slot)):
                n = slot*6+local
                base = local*10
                idx = (tick*32+n)*4
                masks[n] |= (golden[idx+2]&1)<<tick
                actual = (page[base+4+tick], page[base], page[base+8], page[base+9])
                expected = (golden[idx], golden[idx+1], masks[n], golden[idx+3])
                for k, (a, e) in enumerate(zip(actual, expected)):
                    need(a == e, f"numerical mismatch tick={tick} slot={slot} neuron={n} field={k}")
                    checked[k] += 1
    need(checked == [128]*4, "incomplete oracle")
    return {"status":"SAVED_PAGE_NUMERICAL_PARITY_ONLY_PROVENANCE_NOT_VERIFIED",
            "capture_sha256":hashlib.sha256(capture).hexdigest(),
            "captures":25,"comparisons":sum(checked),"input_current":checked[0],
            "membrane":checked[1],"spike_history":checked[2],"recurrent_current":checked[3],
            "physical_ddr_verified":False,"physical_dma_allowed":False}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="action", required=True)
    a = sub.add_parser("export-input"); a.add_argument("directory", type=Path)
    a = sub.add_parser("review-capture"); a.add_argument("capture", type=Path)
    args = ap.parse_args()
    try:
        if args.action == "export-input":
            args.directory.mkdir(mode=0o700, parents=False, exist_ok=False)
            image = input_image()
            with (args.directory/"input_pool.bin").open("xb") as f:
                f.write(image)
            print(json.dumps({"status":"PC_INPUT_ONLY_NOT_FOR_PHYSICAL_RELEASE",
                              "bytes":len(image),"sha256":hashlib.sha256(image).hexdigest(),
                              "golden_embedded":False},indent=2))
        else:
            print(json.dumps(review(args.capture.read_bytes()),indent=2))
    except (ValueError,OSError) as e:
        print("INFERENCE_CAPTURE_REJECTED: "+str(e),file=sys.stderr)
        return 2
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
