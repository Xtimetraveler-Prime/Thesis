#!/usr/bin/env python3
"""Source-only Track A packed-live result candidate; preserve accepted sources.
Stage exact derived files in a fresh directory. No vendor/hardware work.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BULK="rtl/m08/m08_application_bulk_transport.v"
CONTROL="rtl/m08/m08_application_control.v"
TOP="rtl/m08/m08_application_native_pspl_top.v"
RUNTIME="kernel/m08_application_native.h"
PINS={
    BULK:"92aa5c5622b6fe75d4bfeb41d9f12554401c841a",
    CONTROL:"2e4adeae3b87c4b537f1f145eb0dae6ee0b382b1",
    TOP:"955087cf5256730b21087221fc6992f8a6749274",
    RUNTIME:"236e5c1d0bd40e57321c65600d62eacb705e7ef8",
}
BASELINE_PHYSICAL_SHA="27779e25aafbc87e8a222211d749cb15d6743b1a2d4e6de202a76cb69dd46245"
NORMAL_ABI=0x10001
RESULT_KIND=0x10105
RESULT_GROUP=0xffffffff
ROWS=42
GROUPS=6
RESULT_SLOT=12
WINDOW=4608


def replace(s,a,b):
    if s.count(a)!=1:
        raise ValueError("source anchor not unique: "+a)
    return s.replace(a,b,1)


def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def bulk(s):
    s=replace(s,"HIDDEN>=1 && HIDDEN<=1000 && LANES>=1 &&\n                       LANES<=16 && (TRACE==0 || TRACE==1);",
              "HIDDEN==32 && LANES==8 && TRACE==0;")
    s=replace(s,"RESULT=TRACE?32'h00010104:32'h00010103;",
              "RESULT=32'h00010105;\n    localparam [31:0] PACKED_BYTES=N;")
    s=replace(s,"wire [63:0] output_slot=IN_SLOTS+group;",
              "wire [63:0] output_slot=IN_SLOTS;")
    a=s.index("    wire [31:0] result_bytes=")
    z=s.index("    integer j;",a)
    s=s[:a]+"""    // Whole committed live snapshot assembled privately before any AXI write.
    // Exactly one page; byte 32+n holds neuron n. Unused bytes remain zero.
    reg [2047:0] formatted;
    integer i;
    always @* begin
        formatted=output_page;
        for(i=0;i<LANES;i=i+1)
            if(i<rows)
                formatted[256+(group*LANES+i)*8+:8]={2'b0,rd_live[i*6+:6]};
    end
"""+s[z:]
    s=replace(s,"else begin group<=0;state<=SNAP_REQ;end",
              """else begin
                                group<=0;state<=SNAP_REQ;
                                output_page<={1792'd0,PACKED_BYTES,32'd0,32'hffffffff,
                                    {27'd0,completed_tick},frame,generation,RESULT,MAGIC};
                            end""")
    s=replace(s,"else begin output_page<=formatted;state<=WRITE_REQ;end",
              """else begin
                            output_page<=formatted;
                            if(group==G-1)state<=WRITE_REQ;
                            else begin group<=group+1'b1;state<=SNAP_REQ;end
                        end""")
    # All six snapshots were checked, then one write AND one exact readback.
    s=replace(s,"else if(group==G-1)begin\n                            result_frame",
              "else begin\n                            result_frame")
    s=replace(s,"end else begin group<=group+1'b1;state<=SNAP_REQ;end\n                    end\n                    default:",
              "end\n                    end\n                    default:")
    return s


def runtime(s):
    s=replace(s,"#define NA_TRACE 0x10104U","#define NA_TRACE 0x10104U\n#define NA_PACKED_LIVE 0x10105U")
    s=replace(s,"(m->hidden!=32 && m->hidden!=1000) || !m->lanes || m->lanes>16 ||\n       m->trace>1",
              "m->hidden!=32 || m->lanes!=8 ||\n       m->trace!=0")
    s=replace(s,"na_expect(s,4,0x10000U)","na_expect(s,4,0x10001U)")
    s=replace(s,"unsigned i,j,n=na_rows(s,g),stride=s->model.trace?4:1;\n    na_header(hdr,s->model.trace?NA_TRACE:NA_LIVE,frame,tick,g,0,n*stride);",
              "unsigned i,j,n=na_rows(s,g),stride=1;\n    unsigned total=s->model.hidden+10;\n    na_header(hdr,NA_PACKED_LIVE,frame,tick,0xffffffffU,0,total);")
    s=replace(s,"for(j=32+n*stride;j<NA_PAGE;j++)","for(j=32+total;j<NA_PAGE;j++)")
    s=replace(s,"const na_u8 *r=s->page+32+i*stride;","const na_u8 *r=s->page+32+index;")
    s=replace(s,"""    for(g=0;g<s->groups;g++)
        if(!na_guard(s) || s->io->result(s->ctx,s->slots+g,s->page) ||
           !na_decode(s,frame,target[2],g))return na_fail(s);
    expect[0]=s->totals[0]+pages+s->groups;
    expect[1]=s->totals[1]+s->groups;
    expect[2]=s->totals[2]+256U*(pages+2*s->groups);""",
              """    if(!na_guard(s) || s->io->result(s->ctx,s->slots,s->page))return na_fail(s);
    for(g=0;g<s->groups;g++)
        if(!na_guard(s) || !na_decode(s,frame,target[2],g))return na_fail(s);
    expect[0]=s->totals[0]+pages+1U;
    expect[1]=s->totals[1]+1U;
    expect[2]=s->totals[2]+256U*(pages+2U);""")
    return s


def derive(path,raw):
    if path not in PINS or blob(raw)!=PINS[path]:
        raise ValueError("original source identity: "+path)
    s=raw.decode("ascii")
    if path==BULK:
        s=bulk(s)
    elif path==CONTROL:
        s=replace(s,"12'h004:s_axi_rdata<=32'h00010000;",
                  "12'h004:s_axi_rdata<=32'h00010001;")
    elif path==TOP:
        s=replace(s,".HIDDEN(32),.LANES(8),.TRACE(1),",
                  ".HIDDEN(32),.LANES(8),.TRACE(0),")
    elif path==RUNTIME:
        s=runtime(s)
    return s.encode("ascii")


def traffic():
    """Completed device-side page accounting; not measured bandwidth or time."""
    config=sum((n+6)//7 for n in (8,8,8,8,8,2))
    commands=27
    ingress=config+26*GROUPS
    old_reads=ingress+commands*GROUPS
    old_writes=commands*GROUPS
    reads=ingress+commands
    writes=commands
    return {"commands":commands,"configuration_reads":config,"current_reads":26*GROUPS,
        "result_readbacks":commands,"result_writes":writes,"reads":reads,"writes":writes,
        "axi_bytes":256*(reads+writes),"baseline_reads":old_reads,"baseline_writes":old_writes,
        "baseline_axi_bytes":256*(old_reads+old_writes),"host_result_pages":commands,
        "baseline_host_result_pages":commands*GROUPS,"window_bytes":WINDOW,
        "result_payload_bytes":ROWS,"normal_abi":NORMAL_ABI,"result_kind":RESULT_KIND,
        "physical_measurement":False}


def stage(out):
    if not out.is_dir() or any(out.iterdir()):
        raise ValueError("fresh empty source directory required")
    files={}
    for name in PINS:
        derived=derive(name,(ROOT/name).read_bytes())
        p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(derived)
        files[name]={"original_git_blob":PINS[name],"derived_sha256":sha(derived)}
    m={"profile":"NPS1_TRACK_A_PACKED_LIVE_SOURCE_ONLY",
        "accepted_physical_control_sha256":BASELINE_PHYSICAL_SHA,
        "files":files,"traffic":traffic(),"physical_authorized":False,"board_access":False,
        "native_route":False}
    (out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")
    return m


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(stage(a.out),indent=2))
    return 0


if __name__=="__main__":raise SystemExit(main())
