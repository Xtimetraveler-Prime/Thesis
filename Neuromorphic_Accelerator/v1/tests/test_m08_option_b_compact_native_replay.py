"""Compact native-pin trained differential replay; no board or vendor build.

The pinned native projection is not changed. Only a temporary testbench is
derived from the existing HPM bench. Synthetic CI and owner frozen inputs
are separate; expected records are used only for comparisons.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import m08_option_b_guarded_native as native
import m08_option_b_pl_readout as readout
import m08_option_b_frame_replay as frame
import m08_option_b_tick_replay as tick
import m08_option_b_accumulator_replay as accum
from neuromorphic_accelerator_v1.m08_application_model import schedule

HIDDEN = 32
TOP = "tb_m08_option_b_hpm_control"
BENCH = TOP + ".sv"
HISTORICAL = "6a4ac2ab279d89a30d13c0b90f7feea5f284150e"


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("diagnostic bench anchor: " + old)
    return text.replace(old, new)


def fixtures(memory, dense, pixels):
    events = schedule(pixels)
    trace, counts, pred, dropped = tick.oracle(dense, HIDDEN, events)
    # Independent compact backing-burst sequence: scan external axons, then
    # previous hidden spikes in ascending order; 32-byte input rows cannot
    # cross a 4KiB boundary at these offsets. Output rows are 16 bytes.
    addresses = []
    previous = []
    output = ((64 + 784 * 32 + 255) // 256) * 256 + 64
    for active, records in zip(events, trace):
        addresses.extend((64 + 32 * a, 2) for a in sorted(active))
        addresses.extend((output + 16 * a, 1) for a in previous)
        previous = [i for i, row in enumerate(records[:HIDDEN]) if row[5]]
    external = sum(map(len, events))
    prior = len(addresses) - external
    beats = sum(n for _, n in addresses)
    data = {
        "MEM": "".join(memory[i:i+16][::-1].hex()+"\n" for i in range(0,len(memory),16)),
        "EVENTS": "\n".join(row[::-1].hex() for row in frame.bitmap_rows(pixels))+"\n",
        "EXP": "\n".join(tick.groups(trace,HIDDEN))+"\n",
        "AR": "".join(f"{(off<<8)|n:08x}\n" for off,n in addresses),
    }
    return data, dict(external=external, prior=prior, reads=len(addresses),
                      beats=beats, counts=counts, pred=pred,
                      dropped=sum(1<<i for i in dropped))


def bench(memory_bytes, metrics, guarded, trace_mode, zero_data=False, historical=False):
    raw = (ROOT/"rtl/m08"/BENCH).read_bytes()
    if readout.p.blob(raw) != readout.PINS[BENCH]:
        raise ValueError("diagnostic original bench drift")
    s = raw.decode("ascii")
    s = once(s, "SECURE_USER=16'h0040", "SECURE_USER=16'h0080")
    # Use the real native wrapper's six-bit HP IDs and its actual reviewed
    # master mask, rather than the original artificial HPM master's mask.
    for port in ("awid","arid","bid","rid"):
        s = once(s, "wire [0:0] m_axi_"+port, "wire [5:0] m_axi_"+port)
    start = s.index("    m08_option_b_hpm_control #")
    end = s.index("    // Cycle-by-cycle differential",start)
    s = s[:start] + """    wire [3:0] s_axi_awcache=0,s_axi_arcache=0,s_axi_awqos=0,s_axi_arqos=0;
    wire m_axi_awuser,m_axi_aruser;
    m08_option_b_native_pspl_top #(.HIDDEN(HIDDEN),.TRACE(TRACE),
        .ENABLE_APPLICATION(ENABLE),.EXPLICIT_STARTUP_QUALIFY(1)) dut(
        .operational_ok(resetn),.*);
""" + s[end:]
    s = s.replace("dut.runtime_live","dut.core.runtime_live").replace("dut.permit","dut.core.permit")
    if historical:
        s = once(s, '        if(dut.core.runtime_live !== (authority_live && active_generation==1))\n'
                    '            $fatal(1,"runtime authority differential");\n', "")
    start = s.index("    function [127:0] weight_beat")
    end = s.index("    always @(posedge clk)begin",start)
    s = s[:start] + f"""    localparam MEM_BYTES={memory_bytes}, READS={metrics['reads']},
        BEATS={metrics['beats']};
    reg [127:0] memory[0:MEM_BYTES/16-1];
    reg [895:0] events[0:24];
    reg [2047:0] expected[0:77];
    reg [31:0] expected_ar[0:READS-1];
    string file_name;
    assign m_axi_rdata={"128'd0" if zero_data else "memory[address/16]"};
""" + s[end:]
    s = once(s, "                address<=m_axi_araddr-BASE;",
        """                if(actual_ar>=READS)$fatal(1,"extra AR index=%0d address=%h",actual_ar,m_axi_araddr);
                if(m_axi_araddr-BASE !== (expected_ar[actual_ar]>>8) ||
                   m_axi_arlen+1 != expected_ar[actual_ar][7:0])
                    $fatal(1,"first AR divergence index=%0d got=%h beats=%0d expected=%h",
                        actual_ar,m_axi_araddr,m_axi_arlen+1,expected_ar[actual_ar]);
                if(m_axi_araddr-BASE+16*(m_axi_arlen+1)>MEM_BYTES)
                    $fatal(1,"read outside original weight image");
                address<=m_axi_araddr-BASE;""")
    s = once(s,"normal_read(12,SIZE);normal_read(16,1);",
        "normal_read(12,SIZE);normal_read(16,1);normal_read(4,32'h"+("00020000" if guarded else "00010000")+");")
    s = once(s, "nonzero&&q==0&&w==0?1:0", "events[q][32*w+:32]")
    # Retain the tested bus tasks and cold grant. Replace only the synthetic
    # fixture-specific result expectations and subsequent negative scenarios.
    start = s.index("    task finish_result;")
    s = s[:start] + f"""    integer pi;
    reg [991:0] snapshot;
    reg [31:0] phase_sum;
    initial begin
        if(!$value$plusargs("MEM=%s",file_name))$fatal(1,"MEM");
        $readmemh(file_name,memory);
        if(!$value$plusargs("EVENTS=%s",file_name))$fatal(1,"EVENTS");
        $readmemh(file_name,events);
        if(!$value$plusargs("EXP=%s",file_name))$fatal(1,"EXP");
        $readmemh(file_name,expected);
        if(!$value$plusargs("AR=%s",file_name))$fatal(1,"AR");
        $readmemh(file_name,expected_ar);
        reset();grant();stage({trace_mode},1);
        if({trace_mode})begin
            for(t=0;t<26;t=t+1)for(g=0;g<HG+1;g=g+1)begin
                watchdog=0;
                while(!dut.core.trace_valid&&!fault&&watchdog<1000000)begin cycle;watchdog=watchdog+1;end
                if(!dut.core.trace_valid||fault)$fatal(1,"trace wait tick=%0d group=%0d",t,g);
                l=g==HG;dest=l?0:16*g;valid=l?10:HIDDEN-dest;if(valid>16)valid=16;
                mask=16'hffff>>(16-valid);
                want={{mask,dest[9:0],l[0],t[4:0]}};normal_read(12'h034,want);
                // Inspect actual trace before the first comparison failure.
                if(dut.core.trace_data!==expected[t*(HG+1)+g])
                    $fatal(1,"first neural divergence tick=%0d group=%0d actual=%h expected=%h",
                        t,g,dut.core.trace_data,expected[t*(HG+1)+g]);
                for(j=0;j<16;j=j+1)begin
                    record=expected[t*(HG+1)+g][128*j+:128];
                    for(k=0;k<4;k=k+1)normal_read(12'h080,record[32*k+:32]);
                    if(j<valid)checks=checks+1;
                end
            end
        end
        watchdog=0;
        while(!result_valid&&!fault&&watchdog<1000000)begin cycle;watchdog=watchdog+1;end
        if(!result_valid||fault||result_frame!=1||result_generation!=1||
           result_tick!=25||!source_observer_quiet||!hp_quiet||
           source_observer_counts!==hp_counts)$fatal(1,"result");
        if(actual_ar!=READS||actual_r!=BEATS||completed_read_bursts!=READS||
           completed_write_bursts!=0||completed_axi_bytes!=16*BEATS)
            $fatal(1,"traffic got reads=%0d beats=%0d expected=%0d/%0d",actual_ar,actual_r,READS,BEATS);
        normal_read(16,2);normal_read(20,1);normal_read(24,1);normal_read(28,25);
        normal_read(12'h040,READS);normal_read(12'h044,0);normal_read(12'h048,16*BEATS);
""" 
    for i,count in enumerate(metrics["counts"]):
        s += f"        normal_read(12'h{0x50+4*i:03x},{count});\n"
    s += f"""        normal_read(12'h078,{metrics['pred']});
        normal_read(12'h100,32'h{metrics['dropped']:08x});
        for(j=1;j<32;j=j+1)normal_read(12'h100+4*j,0);
"""
    if guarded:
        s += f"""        normal_read(12'h180,1);
        if(!dut.core.profile_valid||dut.core.profile_error||dut.core.profile_epoch!=1)
            $fatal(1,"profile identity");
        snapshot=dut.core.profile_counts;phase_sum=0;
        for(pi=0;pi<31;pi=pi+1)begin
            normal_read(12'h184+4*pi,snapshot[32*pi+:32]);
            if(pi>=1&&pi<=18)phase_sum=phase_sum+snapshot[32*pi+:32];
            if(dut.core.profile_counts!==snapshot)$fatal(1,"profile changed");
        end
        if(snapshot[31:0]==0||phase_sum!=snapshot[31:0]||
           snapshot[32*19+:32]!=BEATS||snapshot[32*21+:32]!=READS||
           snapshot[32*23+:32]!=BEATS||snapshot[32*28+:32]!={metrics['external']}||
           snapshot[32*29+:32]!={metrics['prior']}||snapshot[32*30+:32]!=26)
            $fatal(1,"profile work divergence");
        normal_read(12'h180,1);
"""
    s += f"""        normal_write(12'h07c,1,0);cycle;
        if(!ready||result_valid||fault||checks!=({trace_mode}?1092:0))$fatal(1,"retire");
"""
    if guarded:
        s += """        read_word(NORMAL+40'h180,NORMAL_USER,3'b011,0,3);
        read_word(NORMAL+40'h184,NORMAL_USER,3'b011,0,3);
"""
    s += f"""        $display("M08_COMPACT_NATIVE_REPLAY_PASS guarded={int(guarded)} trace={trace_mode} reads=%0d beats=%0d records=%0d",actual_ar,actual_r,checks);
        $finish;
    end
    initial begin #100000000;$fatal(1,"timeout");end
endmodule
"""
    return s


def replay(memory, dense, pixels, *, guarded, trace_mode, zero_data=False, historical=False):
    if not shutil.which("iverilog") or not shutil.which("vvp"):
        raise RuntimeError("real Icarus required")
    data, metrics = fixtures(memory, dense, pixels)
    if not metrics["reads"]:
        raise ValueError("nonempty fixture required")
    projected, _, _ = native.sources(HIDDEN)
    if historical and guarded:
        raise ValueError("historical is uninstrumented")
    if guarded:
        rtl = projected
    elif historical:
        rtl = {Path(name).name: subprocess.check_output(
            ["git","show",HISTORICAL+":Neuromorphic_Accelerator/v1/"+name],
            cwd=ROOT) for name in native.base.SOURCES}
    else:
        rtl = {Path(name).name:(ROOT/name).read_bytes() for name in native.base.SOURCES}
    print("SOURCE_VARIANT", "historical" if historical else "guarded" if guarded else "current",
          "trace", trace_mode, flush=True)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for name, raw in rtl.items():
            (root/name).write_bytes(raw)
        args = []
        for key, value in data.items():
            path = root/(key+".hex")
            path.write_text(value)
            args.append("+"+key+"="+str(path))
        tb = root/BENCH
        tb.write_text(bench(len(memory), metrics, guarded, trace_mode, zero_data, historical))
        exe = root/"sim"
        subprocess.run(["iverilog","-g2012","-s",TOP,"-o",str(exe),
                        *(str(root/name) for name in rtl),str(tb)],
                       check=True,timeout=60)
        r = subprocess.run(["vvp",str(exe),*args],capture_output=True,text=True,timeout=180)
        marker = f"M08_COMPACT_NATIVE_REPLAY_PASS guarded={int(guarded)} trace={trace_mode} reads={metrics['reads']} beats={metrics['beats']} records={1092 if trace_mode else 0}"
        if zero_data:
            if r.returncode == 0 or "first neural divergence" not in r.stdout:
                raise RuntimeError("zero-data negative not detected: "+r.stdout+r.stderr)
        elif r.returncode or marker not in r.stdout:
            raise RuntimeError(r.stdout+r.stderr)
        print(r.stdout,end="")
    return metrics


class CompactNativeReplayTests(unittest.TestCase):
    def test_fixture_traffic_and_bench(self):
        memory, dense = tick.synthetic(HIDDEN)
        data, m = fixtures(memory,dense,tick.pixels())
        self.assertEqual(m["beats"],2*m["external"]+m["prior"])
        self.assertEqual(len(data["EXP"].splitlines()),78)
        self.assertEqual(len(data["EVENTS"].splitlines()),25)
        self.assertIn("m08_option_b_native_pspl_top #",bench(len(memory),m,True,1))
        self.assertIn("first AR divergence",bench(len(memory),m,False,0))

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
    def test_synthetic_native_differential_and_zero_data(self):
        memory,dense = tick.synthetic(HIDDEN)
        pixels = tick.pixels()
        for guarded in (False,True):
            for mode in (0,1):
                replay(memory,dense,pixels,guarded=guarded,trace_mode=mode)
        replay(memory,dense,pixels,guarded=True,trace_mode=1,zero_data=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--images",type=Path,required=True)
    ap.add_argument("--pixels",type=Path,required=True)
    a = ap.parse_args()
    memory,dense = accum.admitted(a.images,HIDDEN)
    pixels = frame.frozen_pixel(a.pixels,0)
    if hashlib.sha256(memory).hexdigest()!="702fc63eb1686a1da03392a481b0db6d32ba0dbc1c632df1bb9476f85a0d8781":
        raise ValueError("original compact packed weight identity")
    _, m = fixtures(memory,dense,pixels)
    if (m["external"],m["prior"],m["reads"],m["beats"],m["pred"],tuple(m["counts"])) != (
            1212,201,1413,2625,1,(0,25,0,0,0,0,0,0,0,0)):
        raise ValueError("ordinal0 independent oracle differs from accepted anchor")
    for mode in (0,1):
        replay(memory,dense,pixels,guarded=False,trace_mode=mode,historical=True)
    for guarded in (False,True):
        for mode in (0,1):
            replay(memory,dense,pixels,guarded=guarded,trace_mode=mode)
    print("M08_COMPACT_TRAINED_NATIVE_DIFFERENTIAL_PASS ordinal=0 frames=6 reads=1413 bytes=42000 KEEP_96 NO_BOARD")


if __name__ == "__main__":
    if "--images" in sys.argv or "--pixels" in sys.argv:
        main()
    else:
        unittest.main()
