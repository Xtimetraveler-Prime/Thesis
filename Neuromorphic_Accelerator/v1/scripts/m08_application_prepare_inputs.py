#!/usr/bin/env python3
"""Offline deterministic application inputs; never enables DT or releases hardware."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
TWIN=ROOT.parents[1]/"Loihi_Digital_Twin/v3"
sys.path[:0]=[str(ROOT/"src"),str(TWIN/"src")]
from neuromorphic_accelerator_v1 import m08_application_host as host
from neuromorphic_accelerator_v1 import m08_application_bulk_format as fmt
from neuromorphic_accelerator_v1 import m08_application_model as a

POOL_SHA="739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e"
CHECKPOINT_SHA="0b0e8a2a9be3ceb19f206f8f55bfd8e73b52e7c2e39f271d7696c39fc9b6fd88"
WEIGHT_SHA="1396f93d21f03b7cff6580ed9cc3176ce40a7afaf53254643120174572b9fe0b"
BOOT=(("image",0x02000000,0x04000000),("dtb",0x06000000,0x00200000),
      ("initrd",0x06200000,0x01e00000),("bl33",0x08000000,0x00100000))
OUTER=("bitstream","pmu","fsbl")
def sha(raw):return hashlib.sha256(raw).hexdigest()

def array(name,ctype,values):
    lines=[]
    for i in range(0,len(values),16):
        lines.append("    "+",".join(str(v) for v in values[i:i+16])+",")
    return f"static const {ctype} {name}[] = {{\n"+"\n".join(lines)+"\n};\n"

def workload_header(net,layout,pixels):
    if not isinstance(net,host.Network) or net.hidden!=layout.hidden or layout.hidden not in (32,1000):
        raise ValueError("network/layout")
    if type(pixels) is not bytes or not pixels or len(pixels)%784 or len(pixels)>1024*784:
        raise ValueError("pixel population")
    frames=len(pixels)//784
    if layout.trace and frames>16:
        raise ValueError("trace capture limited to 16 frames")
    return ("/* Generated offline; no golden currents, spikes or predictions. */\n"
            "#ifndef M08_APPLICATION_WORKLOAD_H\n#define M08_APPLICATION_WORKLOAD_H\n"
            f"#define APP_HIDDEN {layout.hidden}U\n#define APP_LANES {layout.lanes}U\n"
            f"#define APP_TRACE {int(layout.trace)}U\n#define APP_FRAMES {frames}U\n"+
            array("app_input_weights","na_s32",tuple(v for row in net.input_weights for v in row))+
            array("app_output_weights","na_s32",tuple(v for row in net.output_weights for v in row))+
            array("app_records","na_u8",b"".join(net.records))+
            array("app_pixels","na_u8",pixels)+"#endif\n")

def track_a(args):
    raw=args.pixels.read_bytes()
    if len(raw)!=1024*784 or sha(raw)!=POOL_SHA:
        raise ValueError("exact original TRAIN-derived pixel pool required")
    if sha((args.checkpoint/"weights_state_dict.pt").read_bytes())!=CHECKPOINT_SHA:
        raise ValueError("exact frozen checkpoint required")
    if not 0<=args.first<1024 or not 1<=args.frames<=1024-args.first:
        raise ValueError("population interval")
    from loihi_twin_v2.p06_a3_training import load_candidate,integer_weights_sha256
    from loihi_twin_v2.p06_a4_snapshot import require_pinned_training_candidate
    model,manifest=load_candidate(args.checkpoint)
    digest=integer_weights_sha256(model)
    require_pinned_training_candidate(manifest,digest)
    if digest!=WEIGHT_SHA:raise ValueError("effective weights identity")
    n=model.to_integer_network()
    def convert(p):return a.Params(p.current_decay,p.voltage_decay,p.threshold,p.bias,p.reset_voltage,p.refractory_ticks)
    net=host.Network(n.input_to_hidden,n.hidden_to_output,tuple(map(convert,n.hidden_params)),
                     tuple(map(convert,n.output_params)))
    layout=fmt.Layout(32,args.lanes,args.trace)
    pixels=raw[784*args.first:784*(args.first+args.frames)]
    header=workload_header(net,layout,pixels).encode()
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/"m08_application_workload.h").write_bytes(header)
    (args.out/"workload.json").write_text(json.dumps({
        "profile":"NPS1_TRACK_A_ORIGINAL_INPUTS_ONLY","hidden":32,"lanes":layout.lanes,
        "trace":layout.trace,"window":layout.window_bytes,"first":args.first,"frames":args.frames,
        "checkpoint_sha256":CHECKPOINT_SHA,"effective_weights_sha256":WEIGHT_SHA,
        "pool_sha256":POOL_SHA,"selected_pixels_sha256":sha(pixels),
        "header_sha256":sha(header),"physical_authorized":False},indent=2)+"\n")
    print("M08_APPLICATION_ORIGINAL_INPUTS_PREPARED_ONLY")

def package_header(layout,payloads,outer,workload_sha):
    if layout.hidden not in (32,1000) or set(payloads)!={x[0] for x in BOOT} or set(outer)!=set(OUTER):
        raise ValueError("package shape")
    def digest_ok(value):
        return isinstance(value,str) and len(value)==64 and value==value.lower() and any(bytes.fromhex(value))
    if not digest_ok(workload_sha) or any(not digest_ok(v) for v in outer.values()):
        raise ValueError("package digests")
    rows=[]
    for name,base,limit in BOOT:
        raw=payloads[name]
        if type(raw) is not bytes or not 0<len(raw)<=limit:raise ValueError("payload extent "+name)
        rows.append({"name":name,"base":base,"bytes":len(raw),"sha256":sha(raw)})
    manifest={"schema":"NPS1_BOOT_BINDING_V1","hidden":layout.hidden,"lanes":layout.lanes,
              "trace":int(layout.trace),"window":layout.window_bytes,"base":0x7fe00000,
              "reservation":0x100000,"boot":rows,"outer_sha256":outer,
              "workload_header_sha256":workload_sha,"physical_authorized":False}
    canonical=json.dumps(manifest,sort_keys=True,separators=(",",":")).encode()
    def digest_initializer(hexstr):return "{"+",".join("0x%02x"%v for v in bytes.fromhex(hexstr))+"}"
    header=("#ifndef M08_APPLICATION_PACKAGE_H\n#define M08_APPLICATION_PACKAGE_H\n"
            "/* Generated expected input binding, not physical approval or BL31 self-hash. */\n"
            "static const struct nps_binding app_binding = {"+
            digest_initializer(sha(canonical))+f",{layout.hidden}U,{layout.lanes}U,{int(layout.trace)}U,"
            f"{layout.window_bytes}U,0x7fe00000ULL,0x100000ULL"+"};\n"
            "static const struct nps_boot_payload app_boot[NPS_BOOT_COUNT] = {\n")
    for row in rows:
        header+=f"    {{0x{row['base']:x}ULL,{row['bytes']}U,"+digest_initializer(row["sha256"])+"},\n"
    return header+"};\n#endif\n",manifest,sha(canonical)

def package(args):
    record=json.loads((args.workload/"workload.json").read_text())
    header=(args.workload/"m08_application_workload.h").read_bytes()
    if record.get("profile")!="NPS1_TRACK_A_ORIGINAL_INPUTS_ONLY" or record.get("physical_authorized") is not False or sha(header)!=record["header_sha256"]:
        raise ValueError("workload identity")
    if (record["checkpoint_sha256"],record["effective_weights_sha256"],record["pool_sha256"])!=(CHECKPOINT_SHA,WEIGHT_SHA,POOL_SHA):
        raise ValueError("frozen inputs identity")
    layout=fmt.Layout(record["hidden"],record["lanes"],record["trace"])
    if layout.hidden!=32 or layout.window_bytes!=record["window"]:raise ValueError("layout")
    payloads={name:getattr(args,name).read_bytes() for name,_,_ in BOOT}
    outer={name:sha(getattr(args,name).read_bytes()) for name in OUTER}
    text,manifest,digest=package_header(layout,payloads,outer,sha(header))
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/"m08_application_package.h").write_text(text)
    (args.out/"binding.json").write_text(json.dumps({"binding":manifest,"binding_sha256":digest},indent=2)+"\n")
    print("M08_APPLICATION_BOOT_BINDING_PREPARED_ONLY")

def main():
    p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest="mode",required=True)
    w=subs.add_parser("track-a")
    for name in ("checkpoint","pixels","out"):w.add_argument("--"+name,type=Path,required=True)
    w.add_argument("--lanes",type=int,default=8);w.add_argument("--trace",action="store_true")
    w.add_argument("--first",type=int,default=0);w.add_argument("--frames",type=int,default=1)
    b=subs.add_parser("package")
    for name in ("workload","out")+tuple(x[0] for x in BOOT)+OUTER:
        b.add_argument("--"+name,type=Path,required=True)
    args=p.parse_args()
    if args.mode=="track-a":track_a(args)
    else:package(args)
if __name__=="__main__":main()
