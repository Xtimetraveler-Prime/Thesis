"""Independent host-only scaled NPS1 three-frame trace-off capture review. No device or loader access.

Expected values are computed after capture from the exact original inputs,
never staged as device data. Full-decay eligibility is explicitly checked.
"""
import hashlib
import json
import re
import struct

HEADER_SHA="c45d03a4cd3587bda61e606e51e83945a8809887d4d8ef81fa55d35d31b51473"
PIXELS_SHA="74a5c4eac870107b623652c0310e905054207cc92702e54d6415ad60da6a262a"
FRAME_BYTES=84
CAPTURE_BYTES=252
DEADLINE_NS=5000000000
COUNTERS=(27,6984,3429,2665728)
ROWS=26*1010


def sha(raw):return hashlib.sha256(raw).hexdigest()


def inputs(header):
    text=header.decode("ascii")
    def array(name,length):
        matches=re.findall(r"\b"+name+r"\[\] = \{\n([0-9,\s-]+)\n\};",text)
        if len(matches)!=1:raise ValueError("workload array "+name)
        values=tuple(int(x) for x in matches[0].split(",") if x.strip())
        if len(values)!=length:raise ValueError("workload array size "+name)
        return values
    a,b=array("app_input_weights",1000*784),array("app_output_weights",10*1000)
    if any(not -(1<<23)<=v<(1<<23) for v in (*a,*b)):
        raise ValueError("weight range")
    records=bytes(array("app_records",1010*32))
    for n,row in enumerate(struct.iter_unpack("<iiIIiiiI",records)):
        if row!=(0,0,0,0,32 if n<1000 else 8,0,0,0x10001000):
            raise ValueError("full-decay eligibility")
    pixels=bytes(array("app_pixels",2352))
    return a,b,pixels


def reference(a,b,pixels):
    """Scalar exact full-decay recurrence, distinct from C/RTL page runtime."""
    if len(a)!=1000*784 or len(b)!=10*1000 or len(pixels)!=784:
        raise ValueError("reference geometry")
    counts=[0]*1010;previous=[];trace=[]
    for t in range(26):
        active=[]
        if t<25:
            for i,v in enumerate(pixels):
                phase=(t+17*i)%25
                if ((phase+1)*v)//255 != (phase*v)//255:active.append(i)
        currents=[sum(a[n*784+i] for i in active) for n in range(1000)]
        currents += [sum(b[n*1000+i] for i in previous) for n in range(10)]
        next_hidden=[]
        for n,total in enumerate(currents):
            v=max(-(1<<23),min((1<<23)-1,total))
            spike=int(v>(32 if n<1000 else 8))
            counts[n]+=spike
            trace.append((counts[n],spike,0 if spike else v))
            if n<1000 and spike:next_hidden.append(n)
        previous=next_hidden
    output=tuple(counts[1000:])
    return output,max(range(10),key=output.__getitem__),tuple(trace)


def capture(text):
    # Only the dedicated PID1 emits this frame; no kernel message is legal
    # inside the hex body. Do not turn a partial/fault stream into success.
    text=text.decode("ascii",errors="strict").replace("\r","")
    if re.search(r"(?i)kernel panic|\bPANIC\b|\bSError\b|unhandled exception|M085_STARTUP_QUALIFY FAILED|M085_TEST3 PMU_TRANSPORT_FAILED|M08_APPLICATION_(?:SYSFS_FAILED|CAPTURE_UNAVAILABLE)|NPS1 op=[123] rc=-\d+|NPS1 op=2 rc=0",text):
        raise ValueError("terminal UART fault")
    markers=("M085 JTAG STAGING ONLY","M085 JTAG FINAL DENY HANDOFF",
             "M085_STARTUP_QUALIFY PASS; ARM disabled",
             "NPS1 boot payload hashes verified; ARM not yet attempted",
             "M08_APPLICATION_OWNER terminal rc=0 frames=3 capture=1 retained=1",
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
    if len(body)!=4 or any(len(s)!=min(128,2*CAPTURE_BYTES-i*128) or
                              not re.fullmatch(r"[0-9a-f]+",s) for i,s in enumerate(body)):
        raise ValueError("capture shape")
    raw=bytes.fromhex("".join(body))
    if len(raw)!=CAPTURE_BYTES:raise ValueError("capture size")
    return raw


def compare(raw,expected):
    if len(raw)!=CAPTURE_BYTES or len(expected)!=3:
        raise ValueError("three-frame capture size")
    frames=[];last_end=0
    for i,(counts,prediction,_trace) in enumerate(expected):
        row=raw[i*FRAME_BYTES:(i+1)*FRAME_BYTES]
        fields=struct.unpack_from("<17I",row)
        if fields[:2]!=(i+1,prediction) or fields[2:12]!=counts or fields[12:16]!=COUNTERS or fields[16]!=0:
            raise ValueError("frame/readout/traffic mismatch ordinal=%d"%i)
        begin,end=struct.unpack_from("<QQ",row,68)
        if not 0<begin<end or begin<last_end or end-begin>=DEADLINE_NS:
            raise ValueError("raw monotonic service interval/deadline ordinal=%d"%i)
        last_end=end
        frames.append(dict(ordinal=i,frame=i+1,prediction=prediction,counts=list(counts),
            service_begin_ns=begin,service_end_ns=end,service_ns=end-begin,
            commands=fields[12],reported_read_bursts=fields[13],reported_write_bursts=fields[14],
            reported_axi_bytes=fields[15]))
    return dict(frames=frames,frame_count=3,capture_bytes=len(raw),capture_sha256=sha(raw),
        count_comparisons=30,prediction_comparisons=3,trace_rows=0,trace_fields=0,
        commands=sum(f["commands"] for f in frames),
        reported_axi_bytes=sum(f["reported_axi_bytes"] for f in frames),
        total_service_ns=sum(f["service_ns"] for f in frames),
        first_begin_to_last_end_ns=frames[-1]["service_end_ns"]-frames[0]["service_begin_ns"],
        clock="ktime_get_raw_ns",retained_owner_reported=True,allocation_release_authorized=False,
        global_drain_established=False,physical_acceptance=False)


def review(uart,header,workload):
    w=json.loads(workload)
    if (sha(header)!=HEADER_SHA or w.get("header_sha256")!=HEADER_SHA or
        w.get("selected_pixels_sha256")!=PIXELS_SHA or w.get("trace") is not False or
        (w.get("hidden"),w.get("lanes"),w.get("first"),w.get("frames"))!=(1000,8,0,3) or
        w.get("physical_authorized") is not False):
        raise ValueError("exact original three-frame pilot required")
    a,b,pixels=inputs(header)
    if sha(pixels)!=PIXELS_SHA:raise ValueError("pixel identity")
    raw=capture(uart)
    return compare(raw,[reference(a,b,pixels[i:i+784]) for i in range(0,2352,784)]),raw
