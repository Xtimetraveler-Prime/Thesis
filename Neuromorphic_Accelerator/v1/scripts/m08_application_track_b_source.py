#!/usr/bin/env python3
"""M08.5.5 exact frozen Track B admission; PC only, no package/release authority."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import struct

from m08_application_prepare_inputs import workload_header, host, fmt, a

FREEZE_SHA = "d71e2827a81ab1f00ef1e89446540ac04b7d7b34d89b30d46cd6e4ff013c7a63"
MANIFEST_SHA = "d01ccd2d5a85b22f81580cd7800933642e19d1a43e8a2f38eac1f6c4d83cab90"
CHECKPOINT_SHA = "93e43915b38cf3c815a125bbab2788e45209f0ccd024d098b25b82a0a8cd0957"
WEIGHT_SHA = "4a20357fc5e77465380c1600e7e82cda515bbafc233fb9e3a1205bca9d00d8b0"
SOURCE_SHA = "0a3ec838a9f95a73de118e37f31d596bf38e63cd8cf82e6f5c9d0dd48b22797a"
COMPILED_SHA = "02a6b68a2eda4587bbdf07e3af4aa63bdd7214223e853b08d8f6463896364f5a"
POOL_SHA = "739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e"
ORACLE_SHA = "7e564d188651aeabdc284328ea65705bcb0b5571468b9f70d5dcacaa3f5493b8"
INDEX_SHA = "8414a9f0f6f2e0f61ccd87ce2f43b972a8d0d8342702d3f2e8ac9351574d2aab"
SCHEMA = "p08-b4-1-original-b24-full1024-independent-scalar-oracle-v1"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(path, digest, size=None):
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing/nonregular original: " + str(path))
    raw = path.read_bytes()
    if (size is not None and len(raw) != size) or sha(raw) != digest:
        raise ValueError("original SHA/size mismatch: " + str(path))
    return raw


def original_indices():
    ids = list(range(60000))
    random.Random(20261013).shuffle(ids)
    selected = ids[50000:51024]
    if sha(struct.pack("<1024I", *selected)) != INDEX_SHA:
        raise ValueError("canonical TRAIN index order drift")
    return selected


def validate_rows(doc, pixels):
    """Validate row binding independently of the separate immutable file SHA."""
    if len(pixels) != 1024 * 784 or any(doc.get(k) != v for k, v in {
        "schema": SCHEMA, "count": 1024, "shard_count": 64, "shard_size": 16,
        "original_raw1024_sha256": POOL_SHA,
        "original_B24_source_sha256": SOURCE_SHA,
        "original_B24_compiled_sha256": COMPILED_SHA,
        "official_MNIST_TEST": "SEALED_NOT_ACCESSED",
        "actual_KV260_1024_physical_execution": False,
    }.items()):
        raise ValueError("scalar oracle identity")
    rows = doc.get("frames")
    if not isinstance(rows, list) or len(rows) != 1024:
        raise ValueError("scalar population")
    if sha(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()) != doc.get("all_1024_scalar_frame_rows_sha256"):
        raise ValueError("scalar row ledger")
    for i, (row, idx) in enumerate(zip(rows, original_indices())):
        counts = row.get("expected_output_spike_counts")
        if (row.get("ordinal") != i or row.get("TRAIN_source_index") != idx
            or row.get("raw_pixels_sha256") != sha(pixels[i*784:(i+1)*784])
            or row.get("expected_barriers") != 26
            or row.get("expected_trace_compartments_per_tick") != 1010
            or not isinstance(counts, list) or len(counts) != 10
            or any(type(x) is not int or not 0 <= x <= 25 for x in counts)
            or type(row.get("expected_prediction")) is not int
            or row["expected_prediction"] != max(range(10), key=counts.__getitem__)):
            raise ValueError("scalar row mismatch at ordinal " + str(i))
    return rows


def weight_digest(net):
    """Digest the actual exported matrices, not just the checkpoint tensor."""
    h = hashlib.sha256()
    for name, matrix in (("input_hidden", net.input_weights), ("hidden_readout", net.output_weights)):
        tag = f"B2.1/{name}/{(len(matrix), len(matrix[0]))}".encode()
        h.update(struct.pack("<H", len(tag)))
        h.update(tag)  # Frozen B2.1 ABI binds the actual label and dimensions.
        for row in matrix:
            h.update(struct.pack("<" + "i" * len(row), *row))
    return h.hexdigest()


def bounds(net):
    """Extrema for any subset of distinct active axons; signed64 transport."""
    if not isinstance(net, host.Network) or net.hidden != 1000:
        raise ValueError("Track B geometry")
    def layer(matrix):
        lo = min(sum(w for w in row if w < 0) for row in matrix)
        hi = max(sum(w for w in row if w > 0) for row in matrix)
        if not -(1 << 63) <= lo <= 0 <= hi < 1 << 63:
            raise ValueError("signed64 accumulation")
        return [lo, hi]
    return {"hidden_sum": layer(net.input_weights), "readout_sum": layer(net.output_weights)}


def geometry(trace=False):
    layout = fmt.Layout(1000, 8, trace)
    config = sum((layout.rows(g)+6)//7 for g in range(layout.groups))
    reads, writes = config + 53*layout.groups, 27*layout.groups
    traffic = 256*(reads+writes)
    if (layout.groups, layout.fragments, layout.rows(layout.groups-1), config, layout.window_bytes) != (127,2,2,253,97536):
        raise ValueError("scaled NAP1 geometry")
    if max(reads, writes, traffic)*1024 >= 1 << 32:
        raise ValueError("population counter range")
    return layout, {"groups":127, "fragments":2, "last_rows":2, "config_pages":config,
                    "window_bytes":layout.window_bytes, "commands_per_frame":27,
                    "reads_per_frame":reads, "writes_per_frame":writes,
                    "axi_bytes_per_frame":traffic, "weight_bytes":794000*4,
                    "record_bytes":1010*32, "pool_bytes":1024*784}


def admit(frozen, pixel_path, oracle_path):
    # Check the original byte pins before deserializing the checkpoint.
    pixels = pinned(pixel_path, POOL_SHA, 1024*784)
    rows = validate_rows(json.loads(pinned(oracle_path, ORACLE_SHA)), pixels)
    pinned(frozen/"frozen_manifest.json", FREEZE_SHA)
    pinned(frozen/"checkpoint/weights_state_dict.pt", CHECKPOINT_SHA)
    from loihi_twin_v2.p06_b24_freeze import verify_frozen_directory
    from loihi_twin_v2.p06_b22_training import load_candidate
    verified = verify_frozen_directory(frozen)
    if (verified["manifest_sha256"], verified["files_checked"], verified["cores_checked"]) != (MANIFEST_SHA,33,27):
        raise ValueError("original freeze identity")
    model, manifest = load_candidate(frozen/"checkpoint")
    if (manifest["architecture"] != [784,1000,10]
        or manifest["effective_integer_weights_sha256"] != WEIGHT_SHA
        or model.integer_weight_sha256() != WEIGHT_SHA):
        raise ValueError("original checkpoint geometry/weights")
    def param(p):
        return a.Params(p.current_decay,p.voltage_decay,p.threshold,p.bias,p.reset_voltage,p.refractory_ticks)
    w1, w2 = model.effective_signed_weights()
    net = host.Network(tuple(map(tuple,w1.tolist())), tuple(map(tuple,w2.tolist())),
                       (param(model.hidden_config),)*1000, (param(model.output_config),)*10)
    if weight_digest(net) != WEIGHT_SHA:
        raise ValueError("exported effective weights identity")
    bounds(net)
    return net, pixels, rows


def prepare(frozen, pixel_path, oracle_path, out, first=0, frames=1, trace=False):
    if not 0 <= first < 1024 or not 1 <= frames <= 1024-first or (trace and frames > 16):
        raise ValueError("population interval")
    if out.exists() or out.is_symlink():
        raise FileExistsError(out)
    # Never create a child in the immutable freeze.
    if out.resolve().is_relative_to(frozen.resolve()):
        raise ValueError("output inside original freeze")
    net, pixels, _ = admit(frozen, pixel_path, oracle_path)
    layout, sizes = geometry(trace)
    selected = pixels[784*first:784*(first+frames)]
    header = workload_header(net, layout, selected).encode()
    record = {"profile":"NPS1_TRACK_B_ORIGINAL_INPUTS_SOURCE_ONLY",
              "checkpoint_sha256":CHECKPOINT_SHA, "effective_weights_sha256":WEIGHT_SHA,
              "freeze_sha256":FREEZE_SHA, "pool_sha256":POOL_SHA, "comparison_only_oracle_sha256":ORACLE_SHA,
              "first":first, "frames":frames, "hidden":1000, "lanes":8, "trace":trace,
              "window":layout.window_bytes, "bounds":bounds(net), "geometry":sizes,
              "selected_pixels_sha256":sha(selected), "header_sha256":sha(header),
              "trained_rtl_parity":False, "physical_authorized":False}
    out.mkdir(parents=True, exist_ok=False)
    (out/"m08_application_workload.h").write_bytes(header)
    (out/"workload.json").write_text(json.dumps(record,indent=2)+"\n")
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("frozen","pixels","oracle","out"):
        p.add_argument("--"+flag, required=True, type=Path)
    p.add_argument("--first",type=int,default=0)
    p.add_argument("--frames",type=int,default=1)
    p.add_argument("--trace",action="store_true")
    args = p.parse_args()
    prepare(args.frozen,args.pixels,args.oracle,args.out,args.first,args.frames,args.trace)
    print("M08_TRACK_B_ORIGINAL_SOURCE_ADMISSION_PASS=1 PHYSICAL_AUTHORIZED=0")


if __name__ == "__main__":
    main()
