#!/usr/bin/env python3
"""Guarded Option B owner/capture projection, PC source only; never a release."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import statistics
import m08_option_b_profile_source as old
import m08_option_b_pl_profile as pl

ROOT = old.ROOT
ABI = 0x20000
FRAME_BYTES = 344
TIMING_BYTES = 212
BUCKETS = (*old.BUCKETS, "guarded_snapshot_read_validate")
CALLS = (*old.CALLS, 1)
WORDS = ("total", *pl.PHASES, *pl.EVENTS)
PINS = {
    "kernel/m08_option_b_runtime.h": "44f8f90a1ede1305609b151ed5401c72e6c35a0b",
    "kernel/m08_option_b_timed.h": "6ba2f5a24bdb8904c015f2ffd2c3c0418f86f4c1",
    "kernel/m08_option_b_profile.h": "c0e6a267e9fc04b847b0c7b179442df8874584b1",
    "kernel/m08_application_native.h": "236e5c1d0bd40e57321c65600d62eacb705e7ef8",
    "scripts/m08_option_b_profile_source.py": "4a9e8d93401be81ebd4dcf4757081f115315ef31",
    "scripts/m08_option_b_pl_profile.py": "c4da56db6476e1a28ca54123bf65038c00b9391b",
    "scripts/m08_option_b_pl_readout.py": "c1dd3c12e762e4ec2743d0e34b4a143b4b73de76",
    **{"kernel/" + name: digest for name, digest, _ in old.OWNERS.values()},
}

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def pinned(path):
    raw = (ROOT / path).read_bytes()
    need(old.gitblob(raw) == PINS[path], "original source drift: " + path)
    return raw

def project(raw, edits):
    text = raw.decode("ascii")
    for a, b in edits:
        text = old.once(text, a, b)
    back = text
    for a, b in reversed(edits):
        back = old.once(back, b, a)
    need(back.encode("ascii") == raw, "nonreversible projection")
    return text.encode("ascii")

RUNTIME_EDITS = [
    ("!nb_expect(s,4,0x10000U)", "!nb_expect(s,4,0x20000U)"),
]
PROFILE_EDITS = [
    ('#include "m08_option_b_timed.h"', '#include "m08_option_b_timed.h"\n#include "m08_option_b_snapshot.h"'),
    ("NBP_READ_CHECK, NBP_PRIVATE_COMMIT, NBP_BUCKETS",
     "NBP_READ_CHECK, NBP_PRIVATE_COMMIT, NBP_SNAPSHOT, NBP_BUCKETS"),
    ("    unsigned bad,active;", "    unsigned bad,active;\n    na_u32 snapshot[31];"),
    ("       !nbp_expect(p,s,NB_STATUS,NB_RESULT)||!nbp_expect(p,s,24,frame)||",
     """       !nbp_collect(p,s,pixels,frame,reads-s->reads,transferred-s->bytes)||
       !nbp_expect(p,s,NB_STATUS,NB_RESULT)||!nbp_expect(p,s,24,frame)||"""),
    ("       !nbp_live(p,s)||!nbp_write(p,s,0x7c,frame)",
     "       !nbp_live(p,s)||p->bad||!nbp_write(p,s,0x7c,frame)"),
    ("static inline int nbp_run(", """static inline int nbp_collect(struct nb_profile *p,struct nb_session *s,
    const na_u8 *pixels,na_u32 frame,na_u32 reads,na_u32 bytes)
{
    int ok;
    nbp_enter(p,NBP_SNAPSHOT);
    ok=nb_snapshot(s,pixels,frame,reads,bytes,p->snapshot);
    nbp_stamp(p,NBP_SNAPSHOT);
    return ok&&!p->bad&&p->start&&p->last>=p->start&&
           p->last-p->start<=NB_SERVICE_LIMIT_NS;
}
static inline int nbp_run("""),
    ("p->calls[NBP_PRIVATE_COMMIT]==1;", "p->calls[NBP_PRIVATE_COMMIT]==1 && p->calls[NBP_SNAPSHOT]==1;"),
    ("#define NBP_FRAME_BYTES (NB_TIMED_BYTES+12U*NBP_BUCKETS+8U)",
     "#define NBP_TIMING_BYTES (NB_TIMED_BYTES+12U*NBP_BUCKETS+8U)\n#define NBP_FRAME_BYTES (NBP_TIMING_BYTES+132U)"),
    ("unsigned index,na_u8 *out,const struct nb_meter *meter,void *ctx)",
     "unsigned index,na_u8 *out,unsigned extent,const struct nb_meter *meter,void *ctx)"),
    ("    if(!out)return -1;\n    memset(out,0,NBP_FRAME_BYTES);",
     "    if(!out||extent!=NBP_FRAME_BYTES)return s&&s->started?nb_fail(s):-1;\n    memset(out,0,NBP_FRAME_BYTES);"),
    ("    nbp_stamp(&p,NBP_PRIVATE_COMMIT);",
     """    na_put(out+NBP_TIMING_BYTES,0x20000U);
    na_put(out+NBP_TIMING_BYTES+4,r.frame);
    for(i=0;i<31;i++)na_put(out+NBP_TIMING_BYTES+8+4*i,p.snapshot[i]);
    nbp_stamp(&p,NBP_PRIVATE_COMMIT);"""),
]

def sources(hidden):
    for path in PINS:
        pinned(path)
    raw = old.owner_projection(hidden)
    owner = project(raw, [
        ("(off>=0x100&&off<0x180&&!(off&3))",
         "(off>=0x100&&off<0x200&&!(off&3))"),
        ("capture+i*APP_FRAME_BYTES,&meter,NULL)",
         "capture+i*APP_FRAME_BYTES,APP_FRAME_BYTES,&meter,NULL)"),
        ('.name="option_b_capture"', '.name="option_b_profile_capture_v2"'),
        ("M08_OPTION_B_PROFILE_TIMING LINUX_KTIME_GET_RAW_NS frame_bytes=200",
         "M08_OPTION_B_GUARDED_PROFILE_TIMING LINUX_KTIME_GET_RAW_NS frame_bytes=344"),
    ])
    return {
        "m08_option_b_guarded_owner.c": owner,
        "m08_option_b_runtime.h": project(pinned("kernel/m08_option_b_runtime.h"), RUNTIME_EDITS),
        "m08_option_b_profile.h": project(pinned("kernel/m08_option_b_profile.h"), PROFILE_EDITS),
        "m08_option_b_timed.h": pinned("kernel/m08_option_b_timed.h"),
        "m08_application_native.h": pinned("kernel/m08_application_native.h"),
        "m08_option_b_snapshot.h": (ROOT / "kernel/m08_option_b_snapshot.h").read_bytes(),
    }

def stage(hidden, out):
    data = sources(hidden)
    need(out.is_absolute() and not out.resolve().is_relative_to(ROOT.parents[1]),
         "fresh external source directory required")
    out.mkdir(exist_ok=False)
    for name, raw in data.items():
        (out / name).write_bytes(raw)
    manifest = dict(schema="m08-option-b-guarded-owner-source-v1", abi=ABI,
                    hidden=hidden, frame_bytes=FRAME_BYTES, word_order=WORDS,
                    buckets=BUCKETS, original_git_blobs=PINS,
                    source_sha256={n: hashlib.sha256(v).hexdigest() for n, v in data.items()},
                    status="SOURCE_ONLY_NO_NATIVE_OR_PHYSICAL_AUTHORITY", physical_authorized=False)
    (out / "source_only.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest

def validate_words(w, hidden, pixels, reads, byte_count):
    need(len(w) == 31 and len(pixels) == 784 and hidden in (32, 1000), "snapshot extent")
    total = w[0]
    phases = dict(zip(pl.PHASES, w[1:19]))
    events = dict(zip(pl.EVENTS, w[19:]))
    groups = 26 * ((hidden + 15) // 16 + 1)
    external = sum(25 * v // 255 for v in pixels)
    prior = events["hidden_event"]
    logical = ((hidden + 15) // 16) * external + prior
    need(total > 0 and sum(phases.values()) == total and max(events.values()) <= total,
         "snapshot cycle partition")
    expected = dict(load_accept=25, frame_launch=1, neuron_clear=groups//26,
                    accumulator_clear=groups, group_capture_accept=groups,
                    neuron_calculate=groups, group_commit=groups, trace_backpressure=0)
    need(all(phases[k] == v for k, v in expected.items()) and events["tick_accept"] == 26,
         "snapshot frame/tick/group partition")
    need(events["external_event"] == external and prior <= 25 * hidden and
         events["logical_read"] == events["axi_r_accept"] == events["weight_beat_consume"] ==
         phases["weight_beat_consume"] == logical and byte_count == 16 * logical and
         events["axi_ar_accept"] == reads and reads <= logical <= 16 * reads,
         "snapshot work/traffic conservation")
    bank = logical + groups if hidden == 1000 else 0
    need(phases["scaled_rmw_commit"] == (logical if hidden == 1000 else 0) and
         events["scaled_bank_write"] == events["scaled_bank_read"] == bank,
         "snapshot bank conservation")
    return total, phases, events

def review(raw, accepted, pixels, hidden):
    """Caller must authenticate existing numeric prefix and ordered raw TRAIN pixels."""
    need(hidden in (32, 1000) and len(raw) == 1024 * FRAME_BYTES and
         len(accepted) == 1024 * 84 and len(pixels) == 1024 * 784, "population extent")
    rows = []
    last = 0
    for i in range(1024):
        r = raw[i*FRAME_BYTES:(i+1)*FRAME_BYTES]
        prefix = struct.unpack_from("<17I", r)
        need(r[:68] == accepted[i*84:i*84+68] and prefix[0] == i+1 and
             prefix[1] == max(range(10), key=lambda j: prefix[2+j]) and
             max(prefix[2:12]) <= 25 and prefix[12] == 1 and prefix[14] == prefix[16] == 0,
             "numeric/traffic prefix mismatch")
        start, end = struct.unpack_from("<QQ", r, 68)
        ns = struct.unpack_from("<10Q", r, 84)
        calls = struct.unpack_from("<10I", r, 164)
        samples, = struct.unpack_from("<Q", r, 204)
        abi, epoch, *words = struct.unpack_from("<33I", r, TIMING_BYTES)
        need(0 < start and last <= start < end and end-start <= 5_000_000_000 and
             calls == CALLS and samples == 2+2*sum(calls) and sum(ns) == end-start,
             "wall-time accounting")
        need(abi == ABI and epoch == i+1, "ABI/snapshot epoch")
        total, phases, events = validate_words(words, hidden, pixels[i*784:(i+1)*784],
                                               prefix[13], prefix[15])
        rows.append(dict(ordinal=i, service_ns=end-start, exclusive_ns=dict(zip(BUCKETS, ns)),
                         clock_reads=samples, pl_total_cycles=total,
                         pl_exclusive_cycles=phases, pl_nested_counts=events))
        last = end
    return dict(schema="m08-option-b-guarded-capture-review-v1", hidden=hidden, frames=rows,
                median_service_ns=statistics.median(r["service_ns"] for r in rows),
                capture_sha256=hashlib.sha256(raw).hexdigest(),
                baseline_sha256=hashlib.sha256(accepted).hexdigest(),
                pixels_sha256=hashlib.sha256(pixels).hexdigest(),
                physical_acceptance=False, physical_authorized=False,
                pl_clock_measured=False, target_overhead_calibrated=False)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--hidden", required=True, type=int, choices=(32, 1000))
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    stage(a.hidden, a.out)
    print("M08_OPTION_B_GUARDED_OWNER_SOURCE_ONLY_PASS hidden=" + str(a.hidden))

if __name__ == "__main__":
    main()
