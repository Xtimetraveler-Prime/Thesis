#!/usr/bin/env python3
"""Read-only accepted Test4 evidence extraction, NOT a hardware benchmark.

Raw accepted physical archive remains immutable. No board or XSDB access.
"""
import argparse
import json
from pathlib import Path
import struct

import m08_m085_qualified_physical_session as q
import m08_m085_test4_uart_review as review
from m06_g3_3_m02_m03_owner_vectors import fixture_oracles

ARCHIVE_SHA="26414a147c9a3ad7d427cbf30fb5810bf03cc6470c52631a8e98cf431bf180a5"
ARCHIVE_BYTES=65646618
REV="3aeead9e7f5a1ca0bb75a56ea39e73e33fb03afc"
CAPTURE_SHA="618303360620d79a6550acbb2a9659d6c0afa9652593019384f8af2057b4640f"
BIT_SHA=q.BIT_SHA
PACK_SHA="43850d0d1c493981c4f039fbb98a65a72124576ffcb66aeed51d7a3da2f3fb79"

def activity(data):
    if len(data)!=71936:raise ValueError("full capture size")
    # Run complete independent oracle before deriving activity.
    numeric=review.full.review(data)
    net,events,dense,sparse=fixture_oracles()
    rows=[]
    for tick in range(4):
        spikes=external=recurrent=0
        for slot in range(6):
            w=struct.unpack_from("<64I",data,(1+tick*6+slot)*256)
            for i in range(w[62]):
                spikes+=(w[i*10+8]>>tick)&1
                external+=int(w[i*10+4+tick]!=0)
                recurrent+=int(w[i*10+9]!=0)
        if spikes!=len(dense.spike_rows[tick]):raise ValueError("spike count mismatch")
        rows.append(dict(tick=tick,raw_external_events=sum(e.tick==tick for e in events),
            nonzero_host_input_buckets=external,nonzero_recurrent_current_buckets=recurrent,
            emitted_spikes=spikes,physical_schedule_neuron_updates=32,
            exact_sparse_reference_evaluations=len(sparse.evaluated_ids_by_tick[tick])))
    return rows,numeric

def collect(raw):
    d=q.records(q.exact(raw,ARCHIVE_SHA,"accepted Test4 physical original",ARCHIVE_BYTES))
    if len(d)!=169 or d["owner_revision.txt"].decode().strip()!=REV:
        raise ValueError("original identity")
    archived={n.removeprefix("inputs/"):v for n,v in d.items() if n.startswith("inputs/")}
    if len(archived)!=135:raise ValueError("archived input inventory")
    for n,v in archived.items():
        if v!=q.git_bytes(REV,n):raise ValueError("archived source identity: "+n)
    host=json.loads(d["host_session_result.json"])
    result=json.loads(d["test4_session_result.json"])
    if (host.get("xsdb_exit_code")!=0 or host.get("pack_sha256")!=PACK_SHA or
        host.get("bitstream_sha256")!=BIT_SHA or
        result.get("status")!="TEST4_FULL_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED" or
        result.get("commands")!=75 or result.get("captures")!=25):
        raise ValueError("physical result identity")
    recorded,capture=review.review_success(d["uart.log"])
    if recorded!=json.loads(d["uart_numeric_review.json"]) or \
       capture!=q.exact(d["inference_capture.bin"],CAPTURE_SHA,"accepted capture",71936):
        raise ValueError("original UART/capture mismatch")
    rows,numeric=activity(capture)
    return {"status":"ACCEPTED_TEST4_CORRECTNESS_AND_ACTIVITY_NOT_TIMING",
        "physical_archive_sha256":ARCHIVE_SHA,"physical_owner_revision":REV,
        "bitstream_sha256":BIT_SHA,"capture_sha256":CAPTURE_SHA,
        "independent_comparisons":numeric["comparisons"],"per_tick":rows,
        "physical_schedule_neuron_updates":128,
        "exact_sparse_reference_evaluations":sum(x["exact_sparse_reference_evaluations"] for x in rows),
        "emitted_spikes":sum(x["emitted_spikes"] for x in rows),
        "expected_axi_read_bytes":12800,"expected_axi_write_bytes":6400,
        "debugger_staging_bytes_not_accelerator_traffic":host["debugger_staging_bytes"],
        "measured_axi_read_bytes":None,"measured_axi_write_bytes":None,
        "measured_pl_window_cycles":None,"measured_pl_busy_cycles":None,
        "measured_axi_stall_cycles":None,"measured_ps_session_ns":None,
        "measured_end_to_end_ns":None,"measured_energy_j":None,
        "physical_sparse_skipping_verified":False,"matched_performance_pair_available":False}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("archive",type=Path)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    result=collect(a.archive.read_bytes())
    with a.out.open("x") as f:json.dump(result,f,indent=2);f.write("\n")
    print(json.dumps(result,indent=2))
    return 0

if __name__=="__main__":raise SystemExit(main())
