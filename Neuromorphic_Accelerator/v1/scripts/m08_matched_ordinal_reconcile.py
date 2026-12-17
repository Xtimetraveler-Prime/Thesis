#!/usr/bin/env python3
"""M08.7.1 read-only ordinal reconciliation of existing accepted timing evidence.
No board, new inference, native build, extraction to disk, or original edits.
"""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import statistics
import struct
import sys
import tarfile

N=1024
POOL="739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e"
ACCEL={
    "a_compact":("M08/m08_control_phase2d2_physical_p6FJBEYL/original_control_phase2d2_physical.tar.gz",
        "ca269805dcfb4ca6d714ae9375549a2da80917fdb65048512603a46f5f77fd8e",
        "inference_capture.bin","8c5141c00abd3ae0fb580e8076fbe0aa421e0e99052c4397db2cd51407527b08",212,27),
    "a_scaled":("M08/m08_track_b_full1024_physical_Tmmn1DjD/original_application_track_b_full1024_physical.tar.gz",
        "9920a49cbef4b800188d41fe15d309fda8452d74bd979d7565709b489726c3ba",
        "inference_capture.bin","22ada3c0970dc6e546ab1d6f15aaf2ad8d1adeb22452984053b28c890cf40dbe",84,27),
    "b_compact":("M08/m08_option_b_population_physical_bbHo5BRa/original_option_b_population_physical.tar.gz",
        "edd936b222d70b7b1c2a1f1d12f4f86292a4df065202a15448ee15999608e897",
        "observed_capture.bin","507e0c2f3d8bdb4f7c0df2aa46181175e9dbadc3316214330f6f73c4b0b4fdd4",84,1),
    "b_scaled":("M08/m08_option_b_scaled_population_physical_SxIR6BmX/original_option_b_scaled_population_physical.tar.gz",
        "b1d3152d2f49c593d6548ec5ce090a31033f3594b9bd659998348e79d0e91928",
        "observed_capture.bin","12d008abb83241ac3022e78d352f959a21a6b35ffa6244f4f8550ded75ab0d23",84,1),
}
PAIRS=(
    ("p08_a3_2_pair_20261019T004713Z.json",35.7023),
    ("p08_a3_2_pair2_report_20261019T011632Z.json",35.6946),
    ("p08_a3_2_pair3_report_20261019T013553Z.json",35.6696),
)
ONCE_REPORT="p08_b45_perf_once_full1024_V2_verified_20261106T005213Z.json"
ONCE_SHA="06a007b73cb3ff31c02910224e28690215bded5bdb401973e6a0347e44d0d65a"
ONCE_DIR="p08_b45_perf_once_full1024_V2_physical_20261105T194332Z"
ELF_A21="fc44b5d9d7f3f481e1da2101fea0010661c24b2491005f013e9e66893af138f0"
ROOT=Path(__file__).resolve().parents[3]

def need(ok,why):
    if not ok:
        raise ValueError(why)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def read(path,digest=None):
    need(path.is_file() and not path.is_symlink(),"missing regular original: "+str(path))
    raw=path.read_bytes()
    if digest is not None:
        need(sha(raw)==digest,"SHA256 mismatch: "+str(path))
    return raw

def capture_from_archive(raw,archive_sha,basename,capture_sha,size):
    # Outer exact digest binds the entire previously accepted ledger and
    # source/physical original, not just a plausible capture filename.
    need(sha(raw)==archive_sha,"archive SHA256 mismatch")
    seen=set();matches=[]
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as tf:
        for member in tf:
            path=PurePosixPath(member.name)
            need(not path.is_absolute() and ".." not in path.parts and
                 (member.isfile() or member.isdir()),"unsafe archive member")
            need(path not in seen,"duplicate archive member")
            seen.add(path)
            if member.isfile() and path.name==basename:
                need(member.size==size,"capture extent")
                stream=tf.extractfile(member)
                need(stream is not None,"capture not readable")
                matches.append(stream.read())
    need(len(matches)==1 and len(matches[0])==size and sha(matches[0])==capture_sha,
         "capture uniqueness/extent/SHA256 mismatch")
    return matches[0]

def accel_rows(raw,stride,commands):
    need(stride in (84,212) and len(raw)==N*stride,"capture extent")
    numeric=[];intervals=[];last=0
    for i in range(N):
        row=raw[i*stride:(i+1)*stride]
        fields=struct.unpack_from("<17I",row)
        begin,end=struct.unpack_from("<QQ",row,68)
        counts=fields[2:12]
        need(fields[0]==i+1 and fields[1]==counts.index(max(counts)) and
             max(counts)<=25 and fields[12]==commands and fields[16]==0,
             f"numeric/identity/trace fields at ordinal {i}")
        need(0<begin and last<=begin<end and end-begin<=5_000_000_000,
             f"service order/bound at ordinal {i}")
        numeric.append([fields[1],*counts]);intervals.append((begin,end))
        last=end
    return numeric,intervals

def distribution(vals):
    need(bool(vals) and all(math.isfinite(v) for v in vals),"finite distribution required")
    return dict(n=len(vals),median_ms=statistics.median(vals),
        p95_ms=sorted(vals)[math.ceil(.95*len(vals))-1],
        min_ms=min(vals),max_ms=max(vals),mean_ms=statistics.mean(vals))

def session(intervals,hz,selected_trace):
    need(len(intervals)==N and type(hz) is int and 1_000_000<=hz<=2_000_000_000,
         "session extent/clock")
    last=0;ms=[]
    for begin,end in intervals:
        need(0<begin and last<=begin<end,"nonpositive/overlapping interval")
        ms.append((end-begin)*1000/hz);last=end
    span=(last-intervals[0][0])/hz
    return dict(clock_hz=hz,selected_trace_ordinal=selected_trace,
        ordinary1023=distribution(ms[:1023]),all1024=distribution(ms),
        all1024_contains_selected_trace=selected_trace is not None,
        all1024_first_start_last_end_span_s=span,
        all1024_span_images_per_s=N/span,service_ms_by_ordinal=ms,
        final_ordinal_ms=ms[-1])

def pair(left,right):
    a=left["service_ms_by_ordinal"][:1023]
    b=right["service_ms_by_ordinal"][:1023]
    need(len(a)==len(b)==1023 and min(a)>0 and min(b)>0,"pair extent")
    return dict(left_over_right_ratio_of_medians=statistics.median(a)/statistics.median(b),
        left_minus_right_ms=distribution([x-y for x,y in zip(a,b)]),
        median_ordinal_left_over_right_ratio=statistics.median(x/y for x,y in zip(a,b)),
        ordinal_left_minus_right_ms=[x-y for x,y in zip(a,b)],
        scope="descriptive_same_ordinal_different_sessions_not_equal_security")

def compact_twin(base,parse_timing):
    results={};seen=set()
    # Pair report hashes were not previously pinned in the repository.
    # Reopen their digest-bound raw evidence and corroborate recorded medians.
    for i,(name,median) in enumerate(PAIRS,1):
        report_raw=read(base/name);r=json.loads(report_raw)
        need(r["schema"]=="p08-a3-2-paired-1024-latency-v1" and
             r["sample_population"]=="TRAIN_DERIVED_VALIDATION_FIRST_1024" and
             r["distinct_images"]==N and r["trace_frame"]==1023 and
             r["both_independent_original_p07_oracles"]=="PASS" and
             r["physical_pair_numerics_and_timing_integrity"]=="PASS_SINGLE_PAIR" and
             r["a21_elf_sha256"]==ELF_A21,"compact pair report scope")
        dig=r["input_evidence_sha256"]
        need(dig["original_train_stage_pixels"]==POOL,"compact original pixel identity")
        folder=Path(r["a21_physical_run_directory"])
        # Report paths are owner-local; if moved, use same folder name under base.
        if not folder.is_dir():
            folder=base/folder.name
        ident=read(folder/"physical_identity.txt").decode().splitlines()
        need("firmware_variant=A2_1" in ident and
             "candidate_elf_sha256="+ELF_A21 in ident and
             "scope=TRAIN_DERIVED_VALIDATION_FIRST_1024" in ident,"compact ELF/identity")
        log=read(folder/"a53_run.log").decode().splitlines()
        need("P08_A2_1_KV260_STATUS=TERMINAL_BOTH_SUCCESS_UNVERIFIED_NUMERICS" in log,
             "compact terminal marker")
        for file,key in (("p07_a4_journal_1m.bin","A2_1_neural_journal"),
                         ("p07_a4_trace_64k.bin","A2_1_selected_full_trace")):
            read(folder/file,dig[key])
        raw=read(folder/"p08_a2_1_images_1m.bin",dig["A2_1_image_timing"])
        need(sha(raw) not in seen,"duplicate compact timing capture")
        seen.add(sha(raw))
        run=parse_timing(raw,expected_count=N)
        need(run.trace_index==1023 and run.cntfrq_hz==r["a21_a53_cntfrq_el0_hz"],
             "compact trace or clock mismatch")
        result=session([(x.service_start,x.after_commit) for x in run.records],
                       run.cntfrq_hz,1023)
        need(result["service_ms_by_ordinal"]==r["all_1024_a21_service_ms_raw"] and
             abs(result["ordinary1023"]["median_ms"]-median)<=0.0001,
             "compact original report/raw or recorded median mismatch")
        result.update(report_sha256=sha(report_raw),capture_sha256=sha(raw),
            evidence_scope="owner_attested_pair_report_raw_hash_reopened_not_new_neural_oracle",
            original_report_independently_pinned=False)
        results[f"twin_compact_a21_pair{i}"]=result
    return results

def scaled_twin(base,verify_timing):
    r=json.loads(read(base/ONCE_REPORT,ONCE_SHA))
    need(r["experiment"]=="once" and
         r["schema"]=="p08-b45-unprotected-full1024-independent-real-jtag-v1" and
         r["new_all_1024_original_classifier_spikes_26tick_FNV_equal_scalar"] is True and
         r["new_all_1024_A53_timing_and_reset_profiles_valid"] is True and
         r["last_trace_ordinal_1023_excluded_from_ordinary_performance"] is True and
         r["original_complete1024_scalar_SHA256"]=="7e564d188651aeabdc284328ea65705bcb0b5571468b9f70d5dcacaa3f5493b8",
         "scaled original acceptance scope")
    folder=base/ONCE_DIR/"performance1024_capture"
    raw=read(folder/"timing1024_physical.bin",r["timing_sha256"])
    read(folder/"reset_profile1024_physical.bin",r["reset_sidecar_sha256"])
    need(len(raw)==N*256,"scaled twin timing extent")
    hz=r["actual_A53_CNTFRQ_hz"];last=None;intervals=[]
    for i in range(N):
        row=verify_timing(raw[i*256:(i+1)*256],i,last)
        need(row["CNTFRQ_EL0_hz"]==hz,"scaled twin clock mismatch")
        last=row["after_journal_commit_CNTVCT"]
        intervals.append((row["service_start_CNTVCT"],last))
    result=session(intervals,hz,1023)
    old=r["whole_image_service_descriptive_1023"]
    need(result["ordinary1023"]["median_ms"]==old["median_ms"] and
         result["ordinary1023"]["p95_ms"]==old["p95_nearest_rank_ms"],"scaled summary drift")
    result.update(report_sha256=ONCE_SHA,capture_sha256=sha(raw),
        evidence_scope="pinned_independently_accepted_report_raw_timing_reopened")
    return result

def reconcile(base):
    # Import unchanged frozen decoders, never write or execute board code.
    twin=ROOT/"Loihi_Digital_Twin/v3"
    sys.path[:0]=[str(twin/"src"),str(twin/"scripts")]
    from loihi_twin_v2.p08_a2_timing import parse_timing
    from p08_b2_4_verify_untrusted_first16 import verify_timing
    sessions={};numbers={}
    for key,(rel,archive_sha,name,cap_sha,stride,commands) in ACCEL.items():
        raw=read(base/rel)
        cap=capture_from_archive(raw,archive_sha,name,cap_sha,N*stride)
        numbers[key],intervals=accel_rows(cap,stride,commands)
        sessions[key]=session(intervals,1_000_000_000,None)
        sessions[key].update(archive_sha256=archive_sha,capture_sha256=cap_sha,
            evidence_scope="exact_accepted_original_reopened")
    for track in ("compact","scaled"):
        need(numbers["a_"+track]==numbers["b_"+track],"A/B numerical mismatch "+track)
    sessions.update(compact_twin(base,parse_timing))
    sessions["twin_scaled_once"]=scaled_twin(base,verify_timing)
    pairs={}
    for track in ("compact","scaled"):
        pairs["a_over_b_"+track]=pair(sessions["a_"+track],sessions["b_"+track])
    for key in ("twin_compact_a21_pair1","twin_compact_a21_pair2","twin_compact_a21_pair3","twin_scaled_once"):
        track="scaled" if key=="twin_scaled_once" else "compact"
        for option in ("a","b"):
            pairs[key+"_over_"+option]=pair(sessions[key],sessions[option+"_"+track])
    return dict(schema="m08-7-1-existing-ordinal-reconciliation-v1",pool_sha256=POOL,
        sessions=sessions,pairs=pairs,accelerator_per_ordinal_counts_and_predictions_equal=True,
        twin_numerics_scope="prior_acceptance_not_recomputed",
        new_physical_run=False,statistical_paired_speedup_proven=False,
        equal_security_proven=False,official_TEST_accessed=False)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--base",type=Path,required=True)
    cli.add_argument("--out",type=Path,required=True)
    args=cli.parse_args()
    need(args.out.is_absolute() and args.out.parent.is_dir() and
         not args.out.exists() and not args.out.is_symlink() and
         not args.out.resolve().is_relative_to(ROOT),"fresh external output required")
    result=reconcile(args.base)
    with args.out.open("x") as stream:
        json.dump(result,stream,indent=2,allow_nan=False);stream.write("\n")
    print("M08_7_1_EXISTING_ORDINAL_RECONCILIATION_PASS sessions=8 comparisons=10")
    print(args.out)

if __name__=="__main__":
    main()
