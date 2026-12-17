#!/usr/bin/env python3
"""Offline-only exact NBO1 Track A inventory and capture oracle. Never boot or stage."""
import argparse
import json
from pathlib import Path
import re
import struct
import tempfile

import m08_option_b_track_a_tfa_native as n
import m08_option_b_prepare_package as pkg
import m08_option_b_tick_replay as tick

q=n.q
ORIGINAL_SHA="a3fe2a9a8e386ca63a587ac392edfec87bdcbaf693799870d2189358e66b6956"
ORIGINAL_REV="715dfe83be47f57b1b2cbfc16618afcfff981b25"
ORIGINAL_BYTES=24639501
BL31_SHA="bced4d62adb2188bbaed8b138c39b4eb075196af02107c6154c10050a10709ed"
BINDING_SHA="64cf1d255641ec1443b6ed949e0d2e75e2dbedeaedf7e10c4a147f25545cbe85"
INVENTORY_SHA="bdecf6a9fcd95e57e557759ac315578df1a49dbf73cac3b87ae78edf86209ba5"
CAPTURE_SHA="5ad535bb282fadd8cb069911b58fb8e0ec495ff5ca4c981d8c00c2bd5bc08935"
CAPTURE_BYTES=26276
PASS="M08_OPTION_B_TRACK_A_OFFLINE_CAPTURE_ORACLE_ONLY"
ARCHIVE="original_option_b_track_a_capture_review.tar.gz"
SELF="scripts/m08_option_b_track_a_capture_review.py"
TEST="tests/test_m08_option_b_track_a_capture_review.py"
INPUTS=tuple(dict.fromkeys((*n.INPUTS,SELF,TEST,
    "scripts/m08_option_b_tick_replay.py","scripts/m08_option_b_accumulator_replay.py",
    "src/neuromorphic_accelerator_v1/m08_application_model.py")))
TWIN_ORACLE="Loihi_Digital_Twin/v3/src/loihi_twin_v2/p06_integer_oracle.py"
TWIN_BLOB="85d6574fe9f95f01f6db5b50dc32284538667098"


def exact_json(raw,obj,label):
    if json.loads(raw)!=json.loads(json.dumps(obj)):
        raise ValueError(label)


def review_native(raw,rev):
    d=q.records(q.exact(raw,ORIGINAL_SHA,"native Option B TF-A original",ORIGINAL_BYTES))
    if len(d)!=186 or d["owner_revision.txt"].decode().strip()!=ORIGINAL_REV:
        raise ValueError("native receipt identity")
    if {k[7:] for k in d if k.startswith("inputs/")}!=set(n.INPUTS):
        raise ValueError("native source set")
    for name in n.INPUTS:
        v=d["inputs/"+name]
        if v!=q.git_bytes(ORIGINAL_REV,name) or v!=q.git_bytes(rev,name) or v!=(q.ROOT/name).read_bytes():
            raise ValueError("native source identity "+name)
    r=json.loads(d["result.json"])
    if (r.get("status")!=n.PASS or "error" in r or
        any(r.get(k) is not True for k in ("bl31_built","inventory_created","binding_created",
            "dt_candidate_created","offline_owner_enabled")) or
        any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized",
            "arm_authorized","physical_authorized","pmu_rebuilt","fsbl_rebuilt","bitstream_created","coalescing_used")) or
        (r.get("bl31_sha256"),r.get("bl31_bytes"),r.get("binding_sha256"),r.get("inventory_sha256"),
         r.get("linked_instruction_words"),r.get("exchanges_per_live"))!=(BL31_SHA,654944,BINDING_SHA,INVENTORY_SHA,10574,96)):
        raise ValueError("native result scope")
    protected,bit,base=n.accepted(d["accepted_original_protected_fsbl.tar.gz"],rev)
    protected=dict(protected,Image=base["Image"])
    with tempfile.TemporaryDirectory() as tmp:
        protected,header,binding,digest,plan=n.generate_binding(protected,bit,Path(tmp)/"candidate.dtb")
    if digest!=BINDING_SHA or header!=d["binding/m08_option_b_package.h"] or protected["application_candidate.dtb"]!=d["application_candidate.dtb"]:
        raise ValueError("native binding replay")
    exact_json(d["binding/binding.json"],dict(binding=binding,binding_sha256=digest),"binding JSON")
    exact_json(d["candidate_boot_layout.json"],plan,"boot layout")
    # Exact original vendor inputs and overlay replay, not a rebuild.
    pins={**n.tfa.PINS,**n.fs.prior.EXTRA_PINS,n.fs.prior.PLATFORM:n.stage.PLATFORM_PIN}
    upstream={k[9:]:v for k,v in d.items() if k.startswith("upstream/")}
    if set(upstream)!=set(pins) or any(n.tfa.blob(v)!=pins[k] for k,v in upstream.items()):
        raise ValueError("vendor blob identity")
    effective,meta=n.tfa_overlay(header,binding,digest,upstream)
    if effective!={k[10:]:v for k,v in d.items() if k.startswith("effective/")}:
        raise ValueError("effective overlay replay")
    exact_json(d["overlay.json"],meta,"overlay metadata")
    exact_json(d["lifetime_scope.json"],n.overlay_scope(effective),"lifetime scope")
    if (not n.build_log_ok(d["build.txt"].decode()) or
        not d["lifetime_test.txt"].endswith(b"exit=0\n") or
        b"M08_OPTION_B_LIFETIME_PASS live=96 fault_positions=96" not in d["lifetime_test.txt"].splitlines()):
        raise ValueError("native build/lifetime evidence")
    elf=q.exact(d["bl31.elf"],BL31_SHA,"native BL31",654944)
    values,inventory=n.inventory(protected,bit,binding,elf)
    if values!={k[9:]:v for k,v in d.items() if k.startswith("payloads/")}:
        raise ValueError("payload bytes")
    q.exact(d["payload_inventory.json"],INVENTORY_SHA,"inventory JSON")
    exact_json(d["payload_inventory.json"],inventory,"inventory replay")
    exact_json(d["linked_binding.json"],n.linked_tables(values["bl31_load0.bin"],binding),"linked table replay")
    if n.old.code_words(elf,d["bl31_disassembly.txt"])!=10574:
        raise ValueError("linked instructions")
    return d,protected


def array(header,name):
    pattern=rb"static const unsigned char "+name+rb"\[\]=\{\n([0-9a-fx,\n]+)\n\};"
    matches=re.findall(pattern,header)
    if len(matches)!=1:raise ValueError("canonical workload array")
    tokens=matches[0].replace(b"\n",b"").split(b",")
    if any(not re.fullmatch(rb"0x[0-9a-f]{2}",x) for x in tokens):
        raise ValueError("canonical array bytes")
    return bytes(int(x,16) for x in tokens)


def oracle_inputs(header):
    weights=array(header,b"app_weight_image");pixels=array(header,b"app_pixels")
    if (len(weights),len(pixels))!=(26112,784) or header!=pkg.header(32,1,0,1,weights,pixels):
        raise ValueError("exact pilot header shape")
    q.exact(weights,"702fc63eb1686a1da03392a481b0db6d32ba0dbc1c632df1bb9476f85a0d8781","pilot weights")
    q.exact(pixels,"5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3","pilot pixels")
    dense=[];reconstructed=bytearray(len(weights))
    plan=pkg.m.plan(32)
    for region,layer,pin in zip(plan["regions"][:2],plan["layers"],pkg.m.PINS[32]):
        off=region["offset"];raw=weights[off:off+region["bytes"]]
        q.exact(raw,pin,"admitted NWB1 image")
        decoded=pkg.w.decode(raw)
        if (decoded.sources,decoded.destinations,decoded.width,decoded.stride)!=(layer["sources"],layer["destinations"],1,layer["stride"]):
            raise ValueError("NWB1 geometry")
        reconstructed[off:off+len(raw)]=raw;dense.append(decoded.dense())
    if bytes(reconstructed)!=weights:raise ValueError("weight image padding")
    return tuple(dense),pixels


def capture_bytes(trace,counts,pred,events):
    if len(trace)!=26 or len(events)!=26 or events[-1] or any(len(row)!=42 for row in trace):
        raise ValueError("pilot trace extent")
    if len(counts)!=10 or tuple(counts)!=tuple(row[4] for row in trace[-1][32:]) or pred!=max(range(10),key=counts.__getitem__):
        raise ValueError("pilot result identity")
    # Track A: each input row is 32 bytes, each hidden row 16 bytes.
    # Row starts are aligned; no 4KiB split. One burst per active axon.
    external=sum(len(x) for x in events)
    hidden=sum(row[5] for t in trace[:-1] for row in t[:32])
    reads=external+hidden;transferred=32*external+16*hidden
    raw=struct.pack("<17I",1,pred,*counts,1,reads,0,transferred,1)
    raw+=b"".join(struct.pack("<iiiIII",*row) for t in trace for row in t)
    if len(raw)!=CAPTURE_BYTES:raise ValueError("capture extent")
    return raw,dict(frame=1,prediction=pred,counts=list(counts),external_events=external,
        delivered_hidden_events=hidden,read_bursts=reads,write_bursts=0,axi_bytes=transferred,
        ticks=26,neurons=42,rows=1092,fields=6552)


def decode_uart(raw):
    lines=raw.splitlines();begin=b"M08_OPTION_B_CAPTURE_BEGIN";end=b"M08_OPTION_B_CAPTURE_END"
    if lines.count(begin)!=1 or lines.count(end)!=1:raise ValueError("unique capture envelope")
    start,stop=lines.index(begin),lines.index(end)
    expected=(CAPTURE_BYTES+63)//64
    if stop-start-1!=expected:raise ValueError("capture line count")
    chunks=[]
    for i,line in enumerate(lines[start+1:stop]):
        size=min(64,CAPTURE_BYTES-64*i)
        if len(line)!=2*size or not re.fullmatch(rb"[0-9a-f]+",line):
            raise ValueError("malformed capture line "+str(i))
        chunks.append(bytes.fromhex(line.decode("ascii")))
    return b"".join(chunks)


def compare_capture(observed,expected):
    if len(observed)!=CAPTURE_BYTES or len(expected)!=CAPTURE_BYTES:raise ValueError("capture extent")
    if observed!=expected:
        at=next(i for i,(a,b) in enumerate(zip(observed,expected)) if a!=b)
        if at<68:raise ValueError("capture header mismatch word "+str(at//4))
        row,field=divmod((at-68)//4,6);t,neuron=divmod(row,42)
        raise ValueError(f"capture mismatch tick={t} neuron={neuron} field={field}")
    return dict(bytes=len(observed),sha256=q.sha(observed),matched_rows=1092,matched_fields=6552,
        physical_authorized=False,physical_acceptance=False)


def run(out,archive,uart=None):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",physical_authorized=False,physical_release=False,
        board_access=False,boot_authorized=False,arm_authorized=False,physical_acceptance=False,
        native_replayed=False,oracle_created=False,capture_compared=False,timing_measured=False)
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            v=(q.ROOT/name).read_bytes()
            if v!=q.git_bytes(rev,name):raise ValueError("uncommitted source "+name)
            q.write(receipt,"inputs/"+name,v)
        frozen=(q.ROOT.parents[1]/TWIN_ORACLE).read_bytes()
        if n.tfa.blob(frozen)!=TWIN_BLOB:raise ValueError("frozen scalar oracle identity")
        q.write(receipt,"frozen_oracle.py",frozen)
        raw=archive.read_bytes();d,protected=review_native(raw,rev)
        q.write(receipt,"accepted_original_tfa_native.tar.gz",raw)
        result["native_replayed"]=True
        dense,pixels=oracle_inputs(protected["m08_option_b_workload.h"])
        events=tick.schedule(pixels)
        trace,counts,pred,dropped=tick.oracle(dense,32,events)
        expected,summary=capture_bytes(trace,counts,pred,events)
        if dropped:raise ValueError("nonempty drain")
        q.exact(expected,CAPTURE_SHA,"independently reviewed host oracle",CAPTURE_BYTES)
        q.write(receipt,"host_only_expected_capture.bin",expected)
        q.put_json(receipt,"oracle.json",dict(summary,capture_sha256=q.sha(expected),binding_sha256=BINDING_SHA,
            source="frozen scalar LIF oracle; no physical timing",physical_authorized=False))
        result.update(oracle_created=True,expected_capture_sha256=q.sha(expected),**summary)
        if uart is not None:
            observed=decode_uart(uart.read_bytes())
            q.write(receipt,"observed_capture.bin",observed)
            q.put_json(receipt,"capture_comparison.json",compare_capture(observed,expected))
            result["capture_compared"]=True
        result["status"]=PASS
    except (Exception,KeyboardInterrupt) as err:
        result["error"]=str(err) or type(err).__name__
    finally:
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--uart",type=Path,help="existing log only; never access serial or hardware")
    a=p.parse_args();base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True);archive=a.native.resolve(strict=True)
    if (a.out.is_symlink() or a.native.is_symlink() or out.parent!=base or
        not out.name.startswith("m08_option_b_track_a_capture_review_") or not out.is_dir() or any(out.iterdir()) or
        archive.parent.parent!=base or archive.name!=n.ARCHIVE or not archive.is_file()):
        p.error("fresh evidence directory and original native TF-A archive required")
    return run(out,archive,a.uart)


if __name__=="__main__":raise SystemExit(main())
