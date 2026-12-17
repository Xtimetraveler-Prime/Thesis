#!/usr/bin/env python3
"""Exact-source passive PL observer projection and real Icarus replay (no board).

The alternate source has explicit observation ports, never hierarchical
synthesis references. Original native source, authority and CSR are unchanged.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
PHASES=("load_wait","load_accept","frame_launch","neuron_clear","tick_dispatch",
        "accumulator_clear","external_scan_residual","prior_hidden_scan_residual",
        "logical_row_wait","weight_beat_consume","scaled_rmw_commit","tick_close",
        "group_capture_wait","group_capture_accept","neuron_calculate",
        "group_commit","trace_backpressure","final_bookkeeping")
EVENTS=("logical_read","axi_ar_wait","axi_ar_accept","axi_r_wait",
        "axi_r_accept","axi_r_backpressure","scaled_bank_write","scaled_bank_read",
        "weight_beat_consume","external_event","hidden_event","tick_accept")
PINS={
    "m08_option_b_accumulator.v":"84ac788f60545cb0196d9ab1ee18387e3af812cc",
    "m08_option_b_tick_engine.v":"223d140236c9c2a3a55970513a9a788484389156",
    "m08_option_b_frame_engine.v":"df4bf5bd2516ca2ac26fdae5f8cba1d7633412d7",
    "m08_option_b_burst_frame.v":"06fa728579f169aa495d822020ddf94b1393a6f3",
    "m08_option_b_axi_frame.v":"53510c4c230ab483f96596adf4852c6746ecfd52",
    "m08_option_b_weight_reader.v":"8a5dc4562a1d55cefebc244d5a546d4f89b3ec06",
    "m08_option_b_burst_buffer.v":"5355a77dcb5529848af73d2a9a45b4a48cb7ed93",
    "m08_option_b_axi_read.v":"c1e992342ffd9353ebfebaa5848e6d061aff02c2",
    "m08_application_lif24.v":"7e63f7d59cb6501235681145844f56bd8bfc621b",
    "tb_m08_option_b_axi_frame.sv":"0a64037fbbb1910f89de62d385ddb7ed1881161a",
}
MON="m08_option_b_pl_profile.v"
UNIT="tb_m08_option_b_pl_profile.sv"
BUS="    output wire [4:0] prof_phase,\n    output wire [5:0] prof_events,\n"
PORTS=("    output wire profile_valid,profile_error,\n"
       "    output wire [31:0] profile_epoch,\n"
       "    output wire [991:0] profile_counts,\n")
TICK_TAPS="""    wire [5:0] prof_acc;
    // Priority within the scan/start/close phase only; AXI may overlap.
    wire prof_scan_scope=state==ACC_START || state==EXTERNAL ||
                         state==PREVIOUS || state==CLOSE;
    assign prof_phase=
        state==CLEAR ? 5'd3 :
        state==WAIT_TICK ? 5'd4 :
        prof_scan_scope && prof_acc[5] ? 5'd5 :
        prof_scan_scope && prof_acc[3] ? 5'd10 :
        prof_scan_scope && prof_acc[4] ? (prof_acc[2] ? 5'd9 : 5'd8) :
        state==ACC_START ? 5'd4 :
        state==EXTERNAL ? 5'd6 :
        state==PREVIOUS ? 5'd7 :
        state==CLOSE ? 5'd11 :
        state==CAPTURE ? (acc_valid ? 5'd13 : 5'd12) :
        state==CALCULATE ? 5'd14 :
        state==UPDATE ? (trace_valid && trace_ready ? 5'd15 : 5'd16) :
        state==FINAL ? 5'd17 : 5'd31;
    assign prof_events={tick_valid && tick_ready,
        event_valid && acc_event_ready && state==PREVIOUS,
        event_valid && acc_event_ready && state==EXTERNAL,prof_acc[2:0]};
"""
FRAME_TAPS="""    wire [4:0] prof_tick_phase;
    wire [5:0] prof_tick_events;
    assign prof_phase=state==LOAD ? (load_valid && load_ready ? 5'd1 : 5'd0) :
                      state==START ? 5'd2 :
                      state==RUN ? prof_tick_phase : 5'd31;
    assign prof_events=state==RUN ? prof_tick_events : 6'd0;
"""
AXI_TAPS="""    wire [4:0] prof_phase;
    wire [5:0] prof_events;
    m08_option_b_pl_profile profile(
        .clk(clk),.cold_resetn(cold_resetn),
        .observe_fault(fault_in || fault || (!enabled && (core_busy || frame_valid))),
        .start(frame_valid && frame_ready),.start_epoch(frame_id),
        .result_valid(frame_result_valid),.result_ready(frame_result_ready),
        .result_epoch(result_frame),.phase(prof_phase),
        .events({prof_events,m_axi_rvalid && !m_axi_rready,
                 m_axi_rvalid && m_axi_rready,m_axi_rready && !m_axi_rvalid,
                 m_axi_arvalid && m_axi_arready,m_axi_arvalid && !m_axi_arready,
                 logical_accept}),
        .profile_valid(profile_valid),.profile_error(profile_error),
        .profile_epoch(profile_epoch),.profile_counts(profile_counts));
"""
TB_TAPS="""    wire profile_valid,profile_error;
    wire [31:0] profile_epoch;
    wire [991:0] profile_counts;
    integer profile_reference,profile_i;
    reg profile_ref_active;
    reg [31:0] profile_axi_ref[0:5];
    wire [5:0] profile_axi_flags={rsp_valid && !rsp_ready,
        rsp_valid && rsp_ready,rsp_ready && !rsp_valid,req_valid && req_ready,
        req_valid && !req_ready,logical_accept};
    always @(posedge clk)begin
        if(!cold_resetn || (frame_valid && frame_ready))begin
            profile_reference<=0;profile_ref_active<=cold_resetn;
            for(profile_i=0;profile_i<6;profile_i=profile_i+1)profile_axi_ref[profile_i]<=0;
        end else if(profile_ref_active && frame_result_valid)profile_ref_active<=0;
        else if(profile_ref_active)begin
            profile_reference<=profile_reference+1;
            for(profile_i=0;profile_i<6;profile_i=profile_i+1)
                if(profile_axi_flags[profile_i])profile_axi_ref[profile_i]<=profile_axi_ref[profile_i]+1;
        end
    end
"""
TB_REPORT="""            if(!profile_valid || profile_error || profile_epoch!=id ||
               profile_counts[31:0]!=profile_reference)$fatal(1,"profile identity/boundary");
            for(g=0;g<6;g=g+1)
                if(profile_counts[32*(19+g)+:32]!==profile_axi_ref[g])
                    $fatal(1,"independent AXI edge count %0d",g);
            $display("M08_OPTION_B_PL_ROW hidden=%0d frame=%0d counts=%h",HIDDEN,id,profile_counts);
"""
def need(ok,reason):
    if not ok:raise ValueError(reason)

def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def original(name,root=RTL):
    raw=(root/name).read_bytes()
    need(blob(raw)==PINS[name],"accepted source drift: "+name)
    return raw.decode("ascii")

def edits(name):
    # Only new output ports, declarations and observation-only port binds.
    # No original line is removed (the insertion anchor remains intact).
    head="    input wire clk,cold_resetn,fault_in,\n"
    conn="        .clk(clk),.cold_resetn(cold_resetn),"
    if name=="m08_option_b_accumulator.v":
        return [(head,"    output wire [5:0] prof_acc,\n"+head),
                ("    genvar lane;","    assign prof_acc={state==CLEAR,state==ROW,state==RMW,\n"
                 "                     reader_valid && consume,bank_read,bank_write};\n\n    genvar lane;")]
    if name=="m08_option_b_tick_engine.v":
        return [(head,BUS+head),
                ("    m08_option_b_accumulator #",TICK_TAPS+"    m08_option_b_accumulator #"),
                (conn,"        .prof_acc(prof_acc),\n"+conn)]
    if name=="m08_option_b_frame_engine.v":
        return [(head,BUS+head),
                ("    m08_option_b_tick_engine #",FRAME_TAPS+"    m08_option_b_tick_engine #"),
                (conn,"        .prof_phase(prof_tick_phase),.prof_events(prof_tick_events),\n"+conn)]
    if name=="m08_option_b_burst_frame.v":
        anchor="    m08_option_b_frame_engine #(.HIDDEN(HIDDEN)) core(\n"
        return [(head,BUS+head),(anchor,anchor+"        .prof_phase(prof_phase),.prof_events(prof_events),\n")]
    if name=="m08_option_b_axi_frame.v":
        anchor="    m08_option_b_burst_frame #(.HIDDEN(HIDDEN)) core(\n"
        return [("    input wire clk,cold_resetn,fault_in,permit,\n",PORTS+"    input wire clk,cold_resetn,fault_in,permit,\n"),
                (anchor,AXI_TAPS+anchor+"        .prof_phase(prof_phase),.prof_events(prof_events),\n")]
    if name=="tb_m08_option_b_axi_frame.sv":
        anchor="    m08_option_b_axi_frame #(.HIDDEN(HIDDEN),.ENABLE(1)) dut(\n"
        return [(anchor,TB_TAPS+anchor+"        .profile_valid(profile_valid),.profile_error(profile_error),\n"
                 "        .profile_epoch(profile_epoch),.profile_counts(profile_counts),\n"),
                ("            frame_result_ready=1;tick();frame_result_ready=0;#1;",
                 TB_REPORT+"            frame_result_ready=1;tick();frame_result_ready=0;#1;\n"
                 "            if(profile_valid||profile_counts||profile_error)$fatal(1,\"profile ack\");"),
                ("            fault_cases=fault_cases+1;",
                 "            if(profile_valid||profile_counts||!profile_error)$fatal(1,\"profile terminal\");\n"
                 "            fault_cases=fault_cases+1;")]
    return []

def project(name,root=RTL):
    s=original(name,root)
    result=s
    for old,new in edits(name):
        need(result.count(old)==1,"projection anchor: "+name+" "+old)
        result=result.replace(old,new)
    reverse=result
    for old,new in reversed(edits(name)):
        need(reverse.count(new)==1,"reverse projection anchor")
        reverse=reverse.replace(new,old)
    need(reverse==s,"original projection mismatch")
    return result

def stage(out,root=RTL):
    # New external directory only, never overwrite original or build/package.
    need(out.is_absolute() and not out.resolve().is_relative_to(ROOT.parents[1]),
         "external source directory required")
    sources={name:project(name,root).encode("ascii") for name in PINS}
    sources[MON]=(root/MON).read_bytes()
    sources[UNIT]=(root/UNIT).read_bytes()
    out.mkdir(exist_ok=False)
    for n,raw in sources.items():(out/n).write_bytes(raw)
    manifest=dict(status="SOURCE_ONLY_NO_NATIVE_OR_PHYSICAL_AUTHORITY",
        original_git_blobs=PINS,source_sha256={n:hashlib.sha256(raw).hexdigest() for n,raw in sources.items()},
        word_order=["total",*PHASES,*EVENTS],physical_authorized=False)
    (out/"source_only.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return manifest

def decode(value,hidden,frame,metric,external,prior):
    need(re.fullmatch(r"[0-9a-fA-F]{248}",value) is not None,"profile vector extent/unknown")
    v=int(value,16)
    words=[(v>>(32*i))&0xffffffff for i in range(31)]
    total=words[0];p=dict(zip(PHASES,words[1:19]));e=dict(zip(EVENTS,words[19:]))
    logical=((hidden+15)//16)*external+prior
    frame_groups=(hidden+15)//16+1
    groups=26*frame_groups
    need(hidden in (32,1000) and frame in (1,2,3) and total>0 and
         total==metric["cycles"]+p["load_wait"]+p["load_accept"] and
         total==sum(p.values()) and all(x<=total for x in e.values()),
         "elapsed partition or nested bound")
    # Neuron counts persist across ticks; only accumulator sums clear per tick.
    expected={"load_accept":25,"frame_launch":1,"neuron_clear":frame_groups,
              "accumulator_clear":groups,"group_capture_accept":groups,
              "neuron_calculate":groups,"group_commit":groups,"tick_accept":26}
    observed={k:(p[k] if k in p else e[k]) for k in expected}
    need(observed==expected,
         f"frame/tick/group conservation hidden={hidden} frame={frame}: "
         f"observed={observed} expected={expected}")
    need(e["external_event"]==external and e["hidden_event"]==prior and
         e["logical_read"]==logical==metric["logical"]==metric["beats"]==e["axi_r_accept"] and
         e["axi_ar_accept"]==metric["backing"] and e["weight_beat_consume"]==logical==p["weight_beat_consume"],
         "oracle work/AXI conservation")
    need(p["scaled_rmw_commit"]==(logical if hidden==1000 else 0) and
         e["scaled_bank_read"]==e["scaled_bank_write"]==(logical+groups if hidden==1000 else 0),
         "bank accounting")
    need((frame==1 and p["trace_backpressure"]>0) or (frame!=1 and p["trace_backpressure"]==0),
         "trace separation")
    if frame==3:
        need(not any(e[k] for k in ("logical_read","axi_ar_wait","axi_ar_accept","axi_r_wait","axi_r_accept","axi_r_backpressure","external_event","hidden_event")),"empty frame traffic")
    else:
        need(e["axi_ar_wait"]>0 and e["axi_r_wait"]>0,"missing stall stimulus")
    return dict(frame=frame,total_cycles=total,exclusive_cycles=p,nested_counts=e,
                exclusive_fraction={k:x/total for k,x in p.items()},baseline_metric=metric)

def simulator():
    need(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus simulator required (not a pass)")

def unit():
    simulator()
    with tempfile.TemporaryDirectory() as tmp:
        exe=Path(tmp)/"unit"
        subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_pl_profile","-o",str(exe),
                        str(RTL/MON),str(RTL/UNIT)],check=True,timeout=30)
        r=subprocess.run(["vvp",str(exe)],check=True,capture_output=True,text=True,timeout=30)
        need("M08_OPTION_B_PL_COUNTER_UNIT_PASS" in r.stdout,"unit marker")
        return r.stdout

def compare(hidden):
    simulator()
    # Reuse existing independently checked scalar oracle, synthetic activity,
    # AXI memory stimulus and all eight terminal/debt cases.
    import m08_option_b_tick_replay as tick
    from neuromorphic_accelerator_v1.m08_application_model import schedule
    from m08_option_b_axi_replay import METRIC
    memory,dense=tick.synthetic(hidden)
    events=schedule(tick.pixels())
    trace,counts,pred,dropped=tick.oracle(dense,hidden,events)
    external=sum(map(len,events))
    prior=sum(sum(r[5] for r in rows[:hidden]) for rows in trace[:-1])
    report=[]
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp);candidate=tmp/"candidate";manifest=stage(candidate)
        data={"MEM":"".join(memory[i:i+16][::-1].hex()+"\n" for i in range(0,len(memory),16)),
              "EVENTS":"".join(f"{sum(1<<i for i in e):0196x}\n" for e in events),
              "EXP":"\n".join(tick.groups(trace,hidden))+"\n",
              "FINAL":f"{(pred<<50)|sum(c<<(5*i) for i,c in enumerate(counts)):014x}\n",
              "DROP":f"{sum(1<<i for i in dropped):x}\n"}
        args=[]
        for key,text in data.items():
            f=tmp/(key+".hex");f.write_text(text);args.append("+"+key+"="+str(f))
        metrics=[]
        for enabled,root in ((False,RTL),(True,candidate)):
            exe=tmp/("candidate.sim" if enabled else "baseline.sim")
            sources=[str(root/name) for name in PINS]
            if enabled:sources.append(str(root/MON))
            subprocess.run(["iverilog","-g2012","-s","tb_m08_option_b_axi_frame",
                            f"-Ptb_m08_option_b_axi_frame.HIDDEN={hidden}","-o",str(exe),*sources],
                           check=True,timeout=30)
            r=subprocess.run(["vvp",str(exe),*args],capture_output=True,text=True,timeout=300)
            marker=f"M08_OPTION_B_AXI_FRAME_PASS hidden={hidden} burst=1 frames=3 ticks=78 neurons={26*(hidden+10)} fields={156*(hidden+10)} fault_cases=8"
            need(r.returncode==0 and marker in r.stdout,"actual RTL failure: "+r.stdout[-4000:]+r.stderr[-4000:])
            rows=[]
            for h,b,i,l,a,n,c in (map(int,m.groups()) for m in METRIC.finditer(r.stdout)):
                need((h,b,i)==(hidden,1,len(rows)+1) and 0<=a<=l==n and c>0,"metric identity")
                rows.append(dict(frame=i,logical=l,backing=a,beats=n,cycles=c))
            need(len(rows)==3,"baseline metric extent")
            metrics.append(rows)
            if enabled:
                need(rows==metrics[0],"instrumentation changed observable execution cycles or traffic")
                matches=re.findall(r"M08_OPTION_B_PL_ROW hidden=(\d+) frame=(\d+) counts=([0-9a-fA-FxXzZ]+)",r.stdout)
                need(len(matches)==3,"snapshot extent")
                for i,(h,f,v) in enumerate(matches,1):
                    need((int(h),int(f))==(hidden,i),"snapshot order")
                    try:
                        report.append(decode(v,hidden,i,rows[i-1],external if i<3 else 0,prior if i<3 else 0))
                    except ValueError as exc:
                        # Preserve the exact failed snapshot in terminal evidence,
                        # without producing an accepted report.
                        raise ValueError(f"hidden={hidden} frame={i} metric={rows[i-1]} "
                                         f"raw_counts={v}: {exc}") from exc
    return dict(hidden=hidden,frames=report,baseline_candidate_metrics_equal=True,
                candidate_source_sha256=manifest["source_sha256"],
                fixture_sha256={k:hashlib.sha256(v.encode("ascii")).hexdigest() for k,v in data.items()},
                fault_cases_per_execution=8,oracle_trace_fields=156*(hidden+10))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    modes=ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--source-out",type=Path)
    modes.add_argument("--out",type=Path)
    a=ap.parse_args()
    if a.source_out is not None:
        stage(a.source_out)
        print("M08_OPTION_B_PL_SOURCE_ONLY_PASS")
        return
    need(a.out.is_absolute() and a.out.parent.is_dir() and not a.out.exists() and
         not a.out.is_symlink() and not a.out.resolve().is_relative_to(ROOT.parents[1]),"fresh external report required")
    print(unit(),end="")
    results={str(h):compare(h) for h in (32,1000)}
    report=dict(schema="m08-option-b-pl-profile-rtl-v1",actual_icarus_RTL=True,
                simulator=subprocess.check_output(["iverilog","-V"],text=True,stderr=subprocess.DEVNULL).splitlines()[0],
                original_git_blobs=PINS,monitor_sha256=hashlib.sha256((RTL/MON).read_bytes()).hexdigest(),
                runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                stimulus="synthetic existing scalar oracle / AXI response model",
                clocks="simulated cycles only; no target frequency conversion",geometries=results,
                native_routed=False,physical_measured=False,physical_authorized=False,official_TEST_accessed=False)
    with a.out.open("x") as f:json.dump(report,f,indent=2);f.write("\n")
    for h,g in results.items():
        for r in g["frames"]:
            print(f"hidden={h} frame={r['frame']} PL cycles={r['total_cycles']} "+str(r["exclusive_cycles"]))
    print("M08_7_2C_PL_PROFILE_RTL_PASS geometries=2 frames=6 fault_cases=32")
    print(a.out)

if __name__=="__main__":main()
