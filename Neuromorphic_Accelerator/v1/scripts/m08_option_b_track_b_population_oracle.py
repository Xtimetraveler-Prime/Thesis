#!/usr/bin/env python3
"""PC-only compact Track B population reference; never stage expected outputs."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from neuromorphic_accelerator_v1 import m08_option_b_memory as memory
from neuromorphic_accelerator_v1 import m08_option_b_weights as weights

POOL_SHA = "739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e"
FRAME = struct.Struct("<17I")
PASS = "M08_OPTION_B_TRACK_B_POPULATION_ORACLE_ONLY"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def exact(path, size, digest):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
        raise ValueError("input extent: " + str(path))
    raw = path.read_bytes()
    if len(raw) != size or sha(raw) != digest:
        raise ValueError("input identity: " + str(path))
    return raw


def admitted(images):
    layers = []
    for region, layer, digest in zip(memory.plan(1000)["regions"][:2],
                                     memory.plan(1000)["layers"], memory.PINS[1000]):
        raw = exact(images/("track_b_" + region["name"] + ".nwb"), region["bytes"], digest)
        decoded = weights.decode(raw)
        if (decoded.sources, decoded.destinations, decoded.width, decoded.stride) != (
                layer["sources"], layer["destinations"], 1, layer["stride"]):
            raise ValueError("weight geometry")
        layers.append(decoded.dense())
    return tuple(layers)


def input_bursts():
    layer = memory.plan(1000)["layers"][0]
    rows = []
    for a in range(784):
        offset = layer["payload_offset"] + a*layer["stride"]
        beats = layer["stride"]//16
        bursts = 0
        while beats:
            take = min(beats,16,(4096-offset%4096)//16)
            if not take: raise ValueError("unaligned burst")
            offset += 16*take
            beats -= take
            bursts += 1
        rows.append(bursts)
    return tuple(rows)


INPUT_BURSTS = input_bursts()


def frame(pixels, dense, ordinal):
    """Independent full-decay recurrence, prior-hidden routing, no cached rows."""
    if len(pixels) != 784 or type(ordinal) is not int or not 0 <= ordinal < 1024:
        raise ValueError("frame input")
    hidden, readout = dense
    if len(hidden) != 1000 or len(readout) != 10 or any(len(r) != 784 for r in hidden) or any(len(r) != 1000 for r in readout):
        raise ValueError("matrix geometry")
    previous = ()
    counts = [0]*10
    external = delivered = reads = 0
    # For signed8 distinct-source sums saturation is unreachable. Full decay,
    # zero initial current/bias/reset/refractory, strict thresholds 32 and 8.
    for tick in range(26):
        active = tuple(i for i, pixel in enumerate(pixels)
                       if tick < 25 and ((tick+17*i)%25+1)*pixel//255 > ((tick+17*i)%25)*pixel//255)
        external += len(active)
        reads += sum(INPUT_BURSTS[a] for a in active) + len(previous)
        delivered += len(previous)
        for i, row in enumerate(readout):
            counts[i] += int(sum(row[j] for j in previous) > 8)
        previous = tuple(i for i, row in enumerate(hidden) if sum(row[j] for j in active) > 32)
    if previous:
        raise ValueError("nonempty drain")
    pred = max(range(10), key=counts.__getitem__)
    transferred = 1008*external+16*delivered
    return dict(ordinal=ordinal, frame=ordinal+1, prediction=pred, counts=counts,
                external_events=external, delivered_hidden_events=delivered,
                read_bursts=reads, write_bursts=0, axi_bytes=transferred)


def wire(row):
    return FRAME.pack(row["frame"], row["prediction"], *row["counts"], 1,
                      row["read_bursts"], row["write_bursts"], row["axi_bytes"], 0)


def compare(raw, rows):
    expected = b"".join(map(wire, rows))
    if len(raw) != len(expected):
        raise ValueError("compact capture extent")
    if raw != expected:
        offset = next(i for i, (a, b) in enumerate(zip(raw, expected)) if a != b)
        index, word = divmod(offset//4, 17)
        raise ValueError(f"compact capture mismatch frame={index+1} word={word}")
    return sha(expected)


def run(images, pixels, out, capture=None):
    if out.exists() or out.is_symlink():
        raise ValueError("fresh report required")
    pool = exact(pixels, 1024*784, POOL_SHA)
    dense = admitted(images)
    rows = [frame(pool[i*784:(i+1)*784], dense, i) for i in range(1024)]
    expected = b"".join(map(wire, rows))
    if capture is not None:
        if capture.is_symlink() or not capture.is_file() or capture.stat().st_size != len(expected):
            raise ValueError("compact capture extent")
        compare(capture.read_bytes(), rows)
    report = dict(status=PASS, pool_sha256=POOL_SHA, weight_sha256=list(memory.PINS[1000]),
                  frames=len(rows), capture_bytes=len(expected), expected_compact_sha256=sha(expected),
                  capture_compared=capture is not None, physical_acceptance=False,
                  physical_authorized=False, timing_measured=False,
                  totals={k:sum(r[k] for r in rows) for k in ("external_events", "delivered_hidden_events", "read_bursts", "write_bursts", "axi_bytes")},
                  rows=rows)
    with out.open("x") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("images", "pixels", "out"):
        p.add_argument("--"+name, type=Path, required=True)
    p.add_argument("--capture", type=Path, help="existing compact capture only")
    a = p.parse_args()
    r = run(a.images, a.pixels, a.out, a.capture)
    print(json.dumps({k:v for k,v in r.items() if k != "rows"}, indent=2))


if __name__ == "__main__":
    main()
