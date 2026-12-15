"""Independent host-only scaled NPS1 full1024 trace-off capture review. No device or loader access.

Expected values come from the immutable independent scalar oracle, never staged as device data. Original header and pool are pinned.
"""
import hashlib
import json
import re
import struct
import statistics
import m08_application_track_b_source as source
import m08_application_track_b_full1024_tfa_native as native

HEADER_SHA=native.HEADER_SHA
PIXELS_SHA=source.POOL_SHA
FRAME_BYTES=84
CAPTURE_BYTES=86016
FRAMES=1024
DEADLINE_NS=5000000000
COUNTERS=(27,6984,3429,2665728)
ROWS=26*1010


def sha(raw):return hashlib.sha256(raw).hexdigest()


def inputs(header):
    if sha(header)!=HEADER_SHA:raise ValueError("original full1024 header")
    matches=re.findall(rb"static const na_u8 app_pixels\[\] = \{\n([0-9,\s]+)\n\};\n",header)
    if len(matches)!=1:raise ValueError("pixel array")
    pixels=bytes(int(v) for v in matches[0].split(b",") if v.strip())
    if len(pixels)!=802816 or sha(pixels)!=PIXELS_SHA:raise ValueError("original pixel pool")
    return pixels


def expected_rows(header,workload,oracle):
    w=json.loads(workload)
    if (w.get("header_sha256")!=HEADER_SHA or w.get("selected_pixels_sha256")!=PIXELS_SHA
        or w.get("pool_sha256")!=PIXELS_SHA or w.get("comparison_only_oracle_sha256")!=source.ORACLE_SHA
        or w.get("trace") is not False or w.get("physical_authorized") is not False
        or (w.get("hidden"),w.get("lanes"),w.get("first"),w.get("frames"))!=(1000,8,0,1024)):
        raise ValueError("exact original full1024 workload required")
    if sha(oracle)!=source.ORACLE_SHA:raise ValueError("original scalar oracle identity")
    return source.validate_rows(json.loads(oracle),inputs(header))


def capture(text):
    # Only the dedicated PID1 emits this frame; no kernel message is legal
    # inside the hex body. Do not turn a partial/fault stream into success.
    text=text.decode("ascii",errors="strict").replace("\r","")
    if re.search(r"(?i)kernel panic|\bPANIC\b|\bSError\b|unhandled exception|M085_STARTUP_QUALIFY FAILED|M085_TEST3 PMU_TRANSPORT_FAILED|M08_APPLICATION_(?:SYSFS_FAILED|CAPTURE_UNAVAILABLE)|NPS1 op=[123] rc=-\d+|NPS1 op=2 rc=0",text):
        raise ValueError("terminal UART fault")
    markers=("M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
             "M085_STARTUP_QUALIFY PASS; ARM disabled",
             "NPS1 boot payload hashes verified; ARM not yet attempted",
             "M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1",
             "M08_APPLICATION_INIT","M08_APPLICATION_CAPTURE_BEGIN","M08_APPLICATION_CAPTURE_END",
             "M08_APPLICATION_IDLE_NO_COMMANDS")
    pos=[text.find(m) for m in markers]
    if pos!=sorted(set(pos)) or any(i<0 or text.count(m)!=1 for i,m in zip(pos,markers)):
        raise ValueError("UART marker order/identity")
    ops=list(re.finditer(r"NPS1 op=([123]) rc=(-?\d+) state=(\d+) seq=(\d+)(?=\n)",text))
    if (text.count("NPS1 op=")!=2 or len(ops)!=2 or
        tuple(tuple(map(int,m.groups()[:3])) for m in ops)!=((1,0,1),(3,0,3)) or
        not 0<int(ops[0][4])<int(ops[1][4])<=0xffffffff or
        not pos[3]<ops[0].start()<ops[1].start()<pos[4]):
        raise ValueError("UART provider evidence")
    lines=text.splitlines()
    start=lines.index(markers[6]);end=lines.index(markers[7])
    body=lines[start+1:end]
    if len(body)!=1344 or any(len(s)!=min(128,2*CAPTURE_BYTES-i*128) or
                              not re.fullmatch(r"[0-9a-f]+",s) for i,s in enumerate(body)):
        raise ValueError("capture shape")
    raw=bytes.fromhex("".join(body))
    if len(raw)!=CAPTURE_BYTES:raise ValueError("capture size")
    return raw


def compare(raw,expected):
    if len(raw)!=CAPTURE_BYTES or len(expected)!=FRAMES:
        raise ValueError("full1024 capture size")
    frames=[];last_end=0
    for i,expected_row in enumerate(expected):
        counts=tuple(expected_row["expected_output_spike_counts"])
        prediction=expected_row["expected_prediction"]
        if expected_row["ordinal"]!=i:raise ValueError("oracle ordinal")
        row=raw[i*FRAME_BYTES:(i+1)*FRAME_BYTES]
        fields=struct.unpack_from("<17I",row)
        if fields[:2]!=(i+1,prediction) or fields[2:12]!=counts or fields[12:16]!=COUNTERS or fields[16]!=0:
            raise ValueError("frame/readout/traffic mismatch ordinal=%d"%i)
        begin,end=struct.unpack_from("<QQ",row,68)
        if not 0<begin<end or begin<last_end or end-begin>=DEADLINE_NS:
            raise ValueError("raw monotonic service interval/deadline ordinal=%d"%i)
        last_end=end
        frames.append(dict(ordinal=i,TRAIN_source_index=expected_row["TRAIN_source_index"],frame=i+1,prediction=prediction,counts=list(counts),
            service_begin_ns=begin,service_end_ns=end,service_ns=end-begin,
            commands=fields[12],reported_read_bursts=fields[13],reported_write_bursts=fields[14],
            reported_axi_bytes=fields[15]))
    ordinary=[f["service_ns"] for f in frames[:-1]]
    return dict(frames=frames,frame_count=FRAMES,capture_bytes=len(raw),capture_sha256=sha(raw),
        count_comparisons=10240,prediction_comparisons=1024,trace_rows=0,trace_fields=0,
        commands=sum(f["commands"] for f in frames),
        reported_axi_bytes=sum(f["reported_axi_bytes"] for f in frames),
        total_service_ns=sum(f["service_ns"] for f in frames),
        first_begin_to_last_end_ns=frames[-1]["service_end_ns"]-frames[0]["service_begin_ns"],
        ordinary_timing=dict(first_ordinal=0,last_ordinal=1022,count=len(ordinary),
            min_ns=min(ordinary),max_ns=max(ordinary),median_ns=statistics.median(ordinary),
            mean_ns=statistics.mean(ordinary),sample_stdev_ns=statistics.stdev(ordinary),
            total_service_ns=sum(ordinary)),final_untraced_ordinal1023_ns=frames[-1]["service_ns"],
        comparison_only_oracle_sha256=source.ORACLE_SHA,clock="ktime_get_raw_ns",retained_owner_reported=True,allocation_release_authorized=False,
        global_drain_established=False,physical_acceptance=False)


def review(uart,header,workload,oracle):
    expected=expected_rows(header,workload,oracle)
    raw=capture(uart)
    return compare(raw,expected),raw
