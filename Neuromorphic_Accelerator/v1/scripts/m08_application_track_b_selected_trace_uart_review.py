"""Selected trace, exact original workload and host-only numerical reviewer."""
import json
import struct
import m08_application_track_b_uart_review as pilot
import m08_application_track_b_selected_trace_tfa_native as native

HEADER_SHA=native.HEADER_SHA
PIXELS_SHA=native.PIXEL_SHA
REFERENCE_SHA="87b47fba1ecb9eebf29f22878706731879f1f9c32732ef3cbbf746bc8fe06c86"
CAPTURE_BYTES=pilot.CAPTURE_BYTES
COUNTS=(25,0,0,0,0,0,0,0,0,0)
capture=pilot.capture


def admit(header,workload,reference):
    w=json.loads(workload);r=json.loads(reference)
    if (pilot.sha(header)!=HEADER_SHA or w.get("header_sha256")!=HEADER_SHA
        or w.get("selected_pixels_sha256")!=PIXELS_SHA or w.get("pool_sha256")!=native.selected.b.POOL_SHA
        or w.get("effective_weights_sha256")!=native.selected.b.WEIGHT_SHA
        or w.get("comparison_only_oracle_sha256")!=native.selected.b.ORACLE_SHA
        or w.get("trace") is not True or (w.get("first"),w.get("frames"),w.get("hidden"),w.get("lanes"),w.get("window"))!=(1023,1,1000,8,97536)
        or w.get("physical_authorized") is not False):
        raise ValueError("exact selected workload required")
    if r!=dict(ordinal=1023,TRAIN_source_index=42925,pixels_sha256=PIXELS_SHA,
        counts=list(COUNTS),prediction=0,reference_trace_rows=26260,reference_trace_fields=78780,
        reference_trace_sha256=REFERENCE_SHA,original_scalar_fnv64="0xF615552903E6C50F",
        fnv_scope_reproduced=False,accepted_untraced_service_ns=353650857,
        physical_trace_observed=False,comparison_only=True,physical_authorized=False):
        raise ValueError("exact selected comparison reference required")
    a,b,pixels=pilot.inputs(header)
    if pilot.sha(pixels)!=PIXELS_SHA:raise ValueError("selected pixels identity")
    return a,b,pixels


def compare(raw,expected):
    counts,pred,trace=expected
    if (counts!=COUNTS or pred!=0 or len(trace)!=26260
        or pilot.sha(b"".join(struct.pack("<IIi",*row) for row in trace))!=REFERENCE_SHA):
        raise ValueError("selected independent recurrence disagrees with accepted reference")
    result=pilot.compare(raw,expected)
    result.update(ordinal=1023,TRAIN_source_index=42925,selected_pixels_sha256=PIXELS_SHA,
        reference_trace_sha256=REFERENCE_SHA,trace_sha256=pilot.sha(raw[68:-16]),
        original_scalar_fnv64="0xF615552903E6C50F",fnv_scope_reproduced=False,
        accepted_untraced_service_ns=353650857,comparison_only=True)
    return result


def review(uart,header,workload,reference):
    inputs=admit(header,workload,reference)
    raw=capture(uart)
    return compare(raw,pilot.reference(*inputs)),raw
