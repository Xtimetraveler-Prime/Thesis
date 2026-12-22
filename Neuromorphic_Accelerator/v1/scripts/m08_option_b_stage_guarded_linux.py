#!/usr/bin/env python3
"""Exact Track A guarded route-to-disabled-Linux source staging."""
import json
from pathlib import Path

import m08_option_b_stage_population as prior
import m08_option_b_guarded_native as native
import m08_m085_qualified_physical_session as q

ROOT = prior.ROOT
BASE = prior.OWNER_BASE
ROUTE_SHA = "19b71337a77e1c01df581880b5ac5aa235ae0f432bcc58801ad45281614b25f5"
ROUTE_BYTES = 649692
ROUTE_REV = "66b13a6557939a925ab6575dd9ee256c8f6f06c6"
DCP_SHA = "3a77071f8afb7308715c764bb8730df972466915fba29e72a506158667effd05"
DCP_BYTES = 9566538
ABI = 0x20000
FRAME_BYTES = 344
CAPTURE_BYTES = 1024*FRAME_BYTES
INPUTS = tuple(sorted(set(prior.INPUTS) | native.input_paths() | {
    "scripts/m08_option_b_stage_guarded_linux.py",
    "scripts/m08_option_b_build_population_linux.py",
    "scripts/m08_m085_qualified_physical_session.py",
}))
PINS = {
    "scripts/m08_option_b_stage_population.py": "4f17f6f33db0c38fe0b81c2254557c6258457abf",
    "scripts/m08_option_b_build_population_linux.py": "3e8f9bd83447933e345e84c3c3397de5c60243ec",
    "scripts/m08_option_b_guarded_native.py": "409658ace5a56239a9bfeca7869c35f00701d760",
    "scripts/m08_m085_qualified_physical_session.py": "995cefaa1e8aa94a85e42791f0b015db042d2602",
}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def review_route(raw):
    """Require the actual accepted archive, not a self-reported route status."""
    q.exact(raw, ROUTE_SHA, "guarded compact route original", ROUTE_BYTES)
    records = q.records(raw)
    require(len(records)==133, "route ledger count")
    manifest = json.loads(records["manifest.json"])
    result = json.loads(records["result.json"])
    for name,digest in PINS.items():
        require(native.owner.old.gitblob((ROOT/name).read_bytes())==digest, "Linux baseline drift: "+name)
    fields = dict(schema="m08-option-b-guarded-native-input-v1", revision=ROUTE_REV,
                  hidden=32, abi=ABI, frame_bytes=FRAME_BYTES, capture_bytes=CAPTURE_BYTES,
                  trace_cap=1, trace_mode=0, owner_enabled=False, physical_authorized=False,
                  bitstream_created=False)
    require(all(manifest.get(k)==v for k,v in fields.items()), "route manifest identity")
    expected = dict(status="M08_OPTION_B_GUARDED_NATIVE_ROUTE_REVIEW_ONLY", hidden=32,
                    abi=ABI, physical_authorized=False, board_access=False,
                    bitstream_created=False, route_observed=True, revision=ROUTE_REV)
    require(all(result.get(k)==v for k,v in expected.items()), "route result identity")
    report = result["native"]
    require(all(report.get(k)==v for k,v in dict(
        status="OFFLINE_NBO1_OPTION_B_GUARDED_ROUTE_ONLY", profile="NBO1_32_16_TRACE_GUARDED",
        geometry="32,16,1", abi="0x00020000", physical_release="NO", bitstream="NOT_CREATED",
        pl0_period_ns="10.000", register_setup_slack_ns="0.973", register_hold_slack_ns="0.011",
        global_setup_slack_ns="0.973", global_hold_slack_ns="0.011",
        register_timing_nonnegative="1", global_timing_nonnegative="1").items()), "route timing identity")
    require(b"m08_option_b_pl_profile registers=963\n" in records["route_active.txt"],
            "active routed observer")
    checkpoints = json.loads(records["routed_checkpoints.json"])
    require(len(checkpoints)==1 and checkpoints[0]["sha256"]==DCP_SHA
            and checkpoints[0]["bytes"]==DCP_BYTES, "routed checkpoint identity")
    original = manifest["original_sha256"]
    require(set(original)==native.input_paths() and len(original)==39, "route input closure")
    for name,digest in original.items():
        data = records["originals/"+name]
        require(q.sha(data)==digest and data==q.git_bytes(ROUTE_REV,name)
                and data==(ROOT/name).read_bytes(), "route source drift: "+name)
    rtl,tcl,linux = native.sources(32)
    for key,prefix,files in (("rtl_sha256","rtl_snapshot/",rtl),
                             ("owner_sha256","owner_source/",linux)):
        require(manifest[key]=={n:q.sha(v) for n,v in files.items()}, "projection hash mismatch: "+key)
        require(all(records[prefix+n]==v for n,v in files.items()), "projection byte mismatch: "+key)
    require(records["route/guarded_route.tcl"]==tcl and manifest["route_tcl_sha256"]==q.sha(tcl),
            "route Tcl drift")
    return dict(route_archive_sha256=ROUTE_SHA, route_revision=ROUTE_REV,
                routed_checkpoint=checkpoints[0], abi=ABI, hidden=32,
                rtl_sha256=manifest["rtl_sha256"], owner_sha256=manifest["owner_sha256"],
                route_tcl_sha256=manifest["route_tcl_sha256"], physical_authorized=False)

def overlay(workload,images,pixels,upstream):
    """Exact frozen workload and existing disabled DT, only replace owner/PID1."""
    files,meta = prior.kernel_overlay(workload,images,pixels,upstream)
    _,_,projected = native.sources(32)
    for name,raw in projected.items():
        if name=="m08_option_b_guarded_owner.c":
            dest=BASE+"m08_option_b_static_owner.c"
        elif name=="Kbuild.option_b":
            dest=BASE+"Makefile"
        elif name in ("m08_option_b_console_init.c","m08_option_b_review.dtso"):
            dest="review/"+name
        else:
            dest=BASE+name
        files[dest]=raw
    meta.update(capture_bytes=CAPTURE_BYTES, frame_bytes=FRAME_BYTES, abi=ABI,
                route_archive_sha256=ROUTE_SHA, route_revision=ROUTE_REV,
                routed_checkpoint_sha256=DCP_SHA, capture_path="option_b_profile_capture_v2")
    return files,meta

def object_sizes(text,expected):
    found={}
    for line in text.splitlines():
        a=line.split()
        if len(a)!=8 or not a[0].endswith(":") or a[3]!="OBJECT":
            continue
        if a[7]=="trace_rows":
            raise ValueError("population trace storage present")
        if a[7] in expected:
            require(a[7] not in found and a[6] not in ("UND","ABS"), "object symbol identity")
            found[a[7]]=int(a[2],16 if a[2].startswith("0x") else 10)
    require(found==expected, "object extent mismatch: "+str(found))
    return found

def check_symbols(text,hidden):
    require(hidden==32,"compact geometry")
    return object_sizes(text,dict(app_weight_image=26112,app_pixels=802816,capture=CAPTURE_BYTES))

def check_owner_binary(raw):
    require(b"option_b_profile_capture_v2\0" in raw and b"option_b_capture\0" not in raw,
            "guarded owner sysfs identity")

def check_pid1(text,raw):
    require("AArch64" in text and "INTERP" not in text, "PID1 ELF identity")
    require(b"/option_b_profile_capture_v2\0" in raw and b"/option_b_capture\0" not in raw,
            "PID1 guarded path identity")
    for marker in (b"M08_OPTION_B_GUARDED_CAPTURE_BEGIN\n",b"M08_OPTION_B_GUARDED_CAPTURE_END\n"):
        require(marker in raw,"PID1 guarded marker")
    return object_sizes(text,dict(capture=CAPTURE_BYTES))

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--route-archive",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(review_route(a.route_archive.read_bytes()),indent=2))
    print("M08_OPTION_B_GUARDED_LINUX_ROUTE_BINDING_PASS")

if __name__=="__main__":
    main()
