#!/usr/bin/env python3
"""Prepare a distinct Track A TRACE=0 source profile; no native or physical release."""
import argparse
import hashlib
import json
from pathlib import Path

import m08_application_track_a_population as population
import m08_application_track_a_population_recovery_linux as recovery

q = population.q
replace = population.batch.replace_once
PROFILE = "NPS1_TRACK_A_FULL1024_COMPACT_TIMED_LIVE_PL_SOURCE_ONLY"
BASE_HEADER_SHA = "887de8b010a78cdc51b7a47b62b272ff127174fefaac55bdeea58afd405ccb33"
TOP = "rtl/m08/m08_application_native_pspl_top.v"
TOP_BLOB = "955087cf5256730b21087221fc6992f8a6749274"
OWNER = "kernel/m08_application_static_owner.c"


def live_top(raw):
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if blob != TOP_BLOB:
        raise ValueError("original native top identity")
    return replace(raw.decode("ascii"), ".HIDDEN(32),.LANES(8),.TRACE(1),",
                   ".HIDDEN(32),.LANES(8),.TRACE(0),").encode("ascii")


def live_owner(raw):
    scheduled = recovery.scheduled_owner(population.timed_owner(raw))
    return replace(scheduled.decode("ascii"),
                   "static_assert(APP_TRACE==1 && APP_FRAMES==1024U);",
                   "static_assert(APP_TRACE==0 && APP_FRAMES==1024U);").encode("ascii")


def traffic():
    """Analytical transport ledger, not measured cycles, traffic or resources."""
    rows = (8, 8, 8, 8, 8, 2)
    groups = len(rows)
    config = sum((n + 6) // 7 for n in rows)
    reads = config + 53 * groups
    writes = 27 * groups
    return dict(groups=groups, config_pages=config, window_bytes=256 * 3 * groups,
                commands=27, read_bursts=reads, write_bursts=writes,
                axi_bytes=256 * (reads + writes),
                trace_result_payload_bytes=4 * 27 * sum(rows),
                live_result_payload_bytes=27 * sum(rows),
                resident_live_bits=2 * groups * 8 * 6,
                trace_array_bits=2 * groups * 8 * 24,
                physical_measurement=False)


def candidate(workload):
    header, record, _, _, _ = population.validated_workload(workload)
    q.exact(header, BASE_HEADER_SHA, "accepted full1024 header")
    if (record["hidden"], record["lanes"], record["trace"], record["window"],
        record["frames"], record["capture_trace"], record["physical_authorized"]) != (
            32, 8, True, 4608, 1024, False, False):
        raise ValueError("original population geometry")
    header_live = replace(header.decode("ascii"), "#define APP_TRACE 1U\n",
                          "#define APP_TRACE 0U\n").encode("ascii")
    top, owner = (q.ROOT / TOP).read_bytes(), (q.ROOT / OWNER).read_bytes()
    files = {"m08_application_workload.h": header_live,
             TOP: live_top(top), OWNER: live_owner(owner)}
    meta = dict(record, profile=PROFILE, trace=False, hardware_trace=False,
                header_sha256=q.sha(header_live))
    files["workload.json"] = (json.dumps(meta, indent=2) + "\n").encode()
    manifest = dict(profile=PROFILE, status="TRACE_OFF_SOURCE_ONLY_NO_NATIVE_RELEASE",
                    source_sha256={"accepted_workload": q.sha(header), TOP: q.sha(top),
                                   OWNER: q.sha(owner)},
                    candidate_sha256={name:q.sha(raw) for name,raw in files.items()},
                    expected_geometry=0x00200800, expected_binding=dict(hidden=32,
                        lanes=8, trace=0, window=4608, base=0x7fe00000,
                        reservation=0x100000),
                    traffic=traffic(), native_route=False, firmware_binding=False,
                    physical_authorized=False, golden_outputs_staged=False)
    return files, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workload", type=Path, required=True,
                        help="existing extracted accepted full1024 trace-on workload directory")
    parser.add_argument("--out", type=Path, required=True, help="new source-only evidence directory")
    args = parser.parse_args()
    base = (Path.home() / "Thesis_Evidence/M08").resolve(strict=True)
    out = args.out.absolute()
    if out.parent.resolve() != base or not out.name.startswith("m08_application_track_a_trace_off_source_"):
        parser.error("new source-only M08 evidence directory required")
    files, manifest = candidate(args.workload)
    out.mkdir(exist_ok=False)
    for name, raw in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
    with (out / "source_manifest.json").open("x") as stream:
        json.dump(manifest, stream, indent=2)
        stream.write("\n")
    print("M08_TRACK_A_TRACE_OFF_SOURCE_PREPARED_ONLY")


if __name__ == "__main__":
    main()
