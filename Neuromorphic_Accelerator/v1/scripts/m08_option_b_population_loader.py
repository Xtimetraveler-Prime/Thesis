"""Pure population runner derivation; no target access or launcher."""
import hashlib
import json
import struct

CAPTURE_BYTES=86016
DDR_BYTES=6328948
WAIT_MS=1200000
UART_LIMIT=524288
PILOT_RUNNER_SHA="16ccf5a0206f0b4a6f0ec4bf98001593ff21d77bf509f0d88bd89cd43977f8fd"
PILOT_MANIFEST_SHA="67af7357a282abc665f0d52f45f3ba17fbb2302a6d11b24e537c031502cf8ca8"
DT_SHA="c8910411df55bc420125db7b88d71ba86ecb9ab9ae39e9000d001d883919e0c8"
TIMING="M08_OPTION_B_TIMING LINUX_KTIME_GET_RAW_NS frame_bytes=84 trace_cap=1 trace_mode=0"
NAMES={"pmufw.elf":"pmufw.elf","fsbl.elf":"fsbl.elf","bl31_load0.bin":"bl31_load0.bin",
       "bl31_load1.bin":"bl31_load1.bin","bl33_load0.bin":"bl33.bin","linux_Image.bin":"linux_Image_padded.bin",
       "linux.dtb":"application_candidate.dtb","initramfs.cpio":"initramfs.cpio"}
ADDR={"pmufw.elf":None,"fsbl.elf":None,"bl31_load0.bin":0x1000,"bl31_load1.bin":0xf000,
      "bl33_load0.bin":0x08000000,"linux_Image.bin":0x02000000,"linux.dtb":0x06000000,
      "initramfs.cpio":0x06200000}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def once(text,old,new):
    if text.count(old)!=1:raise ValueError("runner anchor: "+old)
    return text.replace(old,new,1)


def aligned_values(values,inventory):
    expected=set(NAMES.values())|{"nbo1_option_b.bit","bl31.elf"}
    if set(values)!=expected or set(inventory["artifacts"])!=expected:
        raise ValueError("payload allowlist")
    for name,data in values.items():
        if inventory["artifacts"][name]!=dict(bytes=len(data),sha256=sha(data)):
            raise ValueError("payload identity "+name)
    dt=values["application_candidate.dtb"]
    if len(dt)!=46310 or sha(dt)!=DT_SHA or struct.unpack_from(">II",dt)!=(0xd00dfeed,len(dt)):
        raise ValueError("bound DT identity")
    aligned=dict(values,**{"application_candidate.dtb":dt+b"\0\0"})
    extents=inventory["staged_extents"]
    if len(extents)!=6 or len({r["name"] for r in extents})!=6:
        raise ValueError("six unique DDR extents required")
    spans=[]
    for name,addr in ADDR.items():
        if addr is None:continue
        key=NAMES[name];data=aligned[key];raw=values[key]
        rows=[r for r in extents if r["name"]==key]
        if len(rows)!=1 or any(rows[0].get(k)!=v for k,v in dict(address=addr,bytes=len(raw),sha256=sha(raw)).items()):
            raise ValueError("DDR identity "+name)
        if not data or len(data)%4 or addr%4:raise ValueError("unaligned DDR extent")
        spans.append((addr,addr+len(data)))
    spans.sort()
    if sum(b-a for a,b in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])) or any(a<0x7ff00000 and b>0x7fe00000 for a,b in spans):
        raise ValueError("DDR span policy")
    return aligned


def population_gate(pilot_gate):
    if sha(pilot_gate.encode("ascii"))!="d668e39a8ba6e722ceae7feb7a8aab2475b9a808d7e4379e7bb608959c5483a0":
        raise ValueError("pilot UART gate identity")
    g=once(pilot_gate,"{M08_OPTION_B_OWNER terminal rc=0 frames=1 capture=1 retained=1}","{"+TIMING+"} {M08_OPTION_B_OWNER terminal rc=0 frames=1024 capture=1 retained=1}")
    g=once(g,"$b >= [string first {M08_OPTION_B_OWNER terminal} $text]","$b >= [string first {"+TIMING+"} $text]")
    g=once(g,"$end-$begin!=412","$end-$begin!=1345")
    g=once(g,"52552-$count",str(2*CAPTURE_BYTES)+"-$count")
    g=once(g,"$count!=52552","$count!="+str(2*CAPTURE_BYTES))
    g=once(g,"+90000","+"+str(WAIT_MS))
    g=once(g,"    set text [string map",f'    if {{[string length $text]>{UART_LIMIT}}} {{error "NBO1 UART extent"}}\n    set text [string map')
    g=once(g,"        set text [m085_uart $uart]",f'        if {{[file size $uart]>{UART_LIMIT}}} {{error "NBO1 UART extent; power off"}}\n        set text [m085_uart $uart]')
    return g


def derive(raw,manifest_raw,values):
    if sha(raw)!=PILOT_RUNNER_SHA or sha(manifest_raw)!=PILOT_MANIFEST_SHA:
        raise ValueError("exact accepted pilot loader required")
    old=json.loads(manifest_raw);s=raw.decode("ascii")
    if sha(values["nbo1_option_b.bit"])!=old["bitstream_sha256"]:
        raise ValueError("bitstream drift")
    old_rows={r["name"]:r for r in old["payloads"]}
    if set(old_rows)!=set(NAMES):raise ValueError("pilot payload set")
    rows=[]
    for name,key in NAMES.items():
        a=old_rows[name];v=values[key];h=sha(v)
        if a.get("address")!=ADDR[name]:raise ValueError("pilot address drift")
        s=once(s,f'{name} {a["bytes"]} {a["sha256"]}',f"{name} {len(v)} {h}")
        row=dict(name=name,bytes=len(v),sha256=h)
        if ADDR[name] is not None:row["address"]=ADDR[name]
        rows.append(row)
    if sum(r["bytes"] for r in rows if "address" in r)!=DDR_BYTES:
        raise ValueError("staging byte total")
    a=s.index("# NBO1 UART-only gate.");b=s.index("proc m085_run {} {",a)
    gate=population_gate(s[a:b]);s=s[:a]+gate+s[b:]
    s=once(s,"# M08.6 distinct NBO1 Track A correctness-only candidate, XSDB 2025.2.","# M08.6 NBO1 Track A timed population candidate, offline qualification only.")
    release="mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"
    tail="    nbo1_wait $uart\n    return\n}"
    if s.count(release)!=1 or s.count(tail)!=1 or s.index(release)>s.index(tail):
        raise ValueError("single release boundary")
    return s.encode("ascii"),rows,gate
