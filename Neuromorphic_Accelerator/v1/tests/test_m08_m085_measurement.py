"""Measurement start: real inner staged RTL, synthetic DDR, not silicon."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test4_measurement_baseline as baseline
import m08_paged_m06_lif_fixture as fixture
from test_m08_m085_test4_full_native_pack import full_fixture
from test_m08_m085_staged_admission_route_top import SOURCES

class MeasurementTests(unittest.TestCase):
    def test_activity_exact_oracle_and_bad_original(self):
        _,_,data=full_fixture()
        rows,numeric=baseline.activity(data)
        self.assertEqual(numeric["comparisons"],512)
        self.assertEqual([r["emitted_spikes"] for r in rows],[3,2,2,1])
        self.assertEqual([r["nonzero_host_input_buckets"] for r in rows],[5,4,4,3])
        self.assertEqual([r["exact_sparse_reference_evaluations"] for r in rows],[32,32,31,31])
        bad=bytearray(data);bad[-1]^=1
        with self.assertRaises(ValueError):baseline.activity(bytes(bad))
        with self.assertRaises(ValueError):baseline.collect(b"not original")

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real RTL required")
    def test_monitor_on_full_inner_staged_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);tb=d/"tb.sv";exe=d/"sim"
            text=(RTL/"tb_m08_m085_fixed_managed_neural.sv").read_text()
            text=text.replace("m08_m085_fixed_managed_neural_candidate #(\n        .GUARD_WAIT_CYCLES(4096),.AXI_STALL_CYCLES(48),\n        .HOST_WAIT_CYCLES(16),.ENABLE_RETAINED_SOURCE(ENABLE),.POOL_BUS_BASE(64'h7fef0000)\n    ) dut(","m08_m085_staged_admission_pspl_route_top dut(")
            text=text.replace("dut.lease_active","dut.accel.lease_active").replace("dut.neural.","dut.accel.neural.")
            anchor="    task setup_edges;"
            self.assertEqual(text.count(anchor),1)
            text=text.replace(anchor,r"""
    wire mon_started,mon_finished,mon_invalid;
    wire [63:0] window_cycles,busy_cycles,stall_cycles;
    wire [319:0] channel_stalls;
    wire [159:0] terminal_counts;
    wire [31:0] terminal_neurons,terminal_pages;
    wire [4:0] stall_signals={m_axi_awvalid&&!m_axi_awready,
        m_axi_wvalid&&!m_axi_wready,m_axi_bvalid&&!m_axi_bready,
        m_axi_arvalid&&!m_axi_arready,m_axi_rvalid&&!m_axi_rready};
    m08_m085_measure_window mon(.clk(clk),.retention_resetn(retention_resetn),
        .work_busy(work_busy),.work_fault(work_fault),.completed_commands(work_completed_commands),
        .completed_neurons(neural_completed_neurons),.completed_pages(neural_completed_pages),
        .observer_fault(source_observer_fault),.observer_quiet(source_observer_quiet),
        .observer_counts(source_observer_counts),.stalled(stall_signals),
        .started(mon_started),.finished(mon_finished),.invalid(mon_invalid),
        .window_cycles(window_cycles),.busy_cycles(busy_cycles),.stall_cycles(stall_cycles),
        .channel_stall_cycles(channel_stalls),.terminal_counts(terminal_counts),
        .terminal_neurons(terminal_neurons),.terminal_pages(terminal_pages));
    integer ref_window=0,ref_busy=0,ref_stall=0;
    integer ref_channel[0:4];
    integer kmon;
    reg ref_running=0,ref_done=0;
    initial for(integer k=0;k<5;k=k+1)ref_channel[k]=0;
    always @(posedge clk) if(retention_resetn)begin
        if(work_busy)ref_running=1;
        if(work_completed_commands==75 && !work_busy)ref_done=1;
        if(ref_running && !ref_done)begin
            ref_window=ref_window+1;
            if(work_busy)ref_busy=ref_busy+1;
            if(|stall_signals)ref_stall=ref_stall+1;
            for(kmon=0;kmon<5;kmon=kmon+1)
                if(stall_signals[kmon])ref_channel[kmon]=ref_channel[kmon]+1;
        end
    end
    task setup_edges;""",1)
            anchor='              $display("M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS");'
            self.assertEqual(text.count(anchor),1)
            text=text.replace(anchor,r"""              if(!mon_started || !mon_finished || mon_invalid ||
                 terminal_counts!=={32'd25,32'd400,32'd25,32'd50,32'd800} ||
                 terminal_neurons!=128 || terminal_pages!=24 ||
                 window_cycles!=ref_window || busy_cycles!=ref_busy ||
                 stall_cycles!=ref_stall || window_cycles<=busy_cycles ||
                 busy_cycles==0)
                  $fatal(1,"measurement window/physical-count candidate mismatch");
              for(kmon=0;kmon<5;kmon=kmon+1)
                  if(channel_stalls[kmon*64+:64]!=ref_channel[kmon])
                      $fatal(1,"channel stall count mismatch");
              $display("M085_MEASURE_SIM_ONLY window=%0d busy=%0d stalls=%0d",
                       window_cycles,busy_cycles,stall_cycles);
"""+anchor,1)
            tb.write_text(text)
            comp=subprocess.run(["iverilog","-g2012","-s","tb_m08_m085_fixed_managed_neural",
                "-o",str(exe),*[str(p) for p in SOURCES],str(RTL/"m08_m085_measure_window.v"),str(tb)],
                capture_output=True,text=True,timeout=90)
            self.assertEqual(comp.returncode,0,comp.stdout+comp.stderr)
            args=[]
            for n,w in [("golden",fixture.golden_words()),("edge",fixture.edge_words())]+[
                    (f"page{i}",fixture.neural_words(i)) for i in range(6)]:
                path=d/(n+".hex");fixture.write_hex(path,w);args.append(f"+{n}={path}")
            result=subprocess.run(["vvp",str(exe),"+CASE=0",*args],capture_output=True,text=True,timeout=120)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS",result.stdout)
            match=re.search(r"M085_MEASURE_SIM_ONLY window=(\d+) busy=(\d+) stalls=(\d+)",result.stdout)
            self.assertIsNotNone(match)
            print(match.group(0))

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real RTL required")
    def test_monitor_freeze_and_failure(self):
        tb=r"""module test;
        reg clk=0;always #5 clk=~clk;
        reg rst=0,busy=0,fault=0,obs_fault=0,quiet=1;
        reg [31:0] count=0,neurons=0,pages=0;
        reg [159:0] traffic=0;
        reg [4:0] stalled=0;
        wire started,finished,invalid;
        wire [63:0] window,busy_count,stalls;
        wire [319:0] channels;
        wire [159:0] terminal;
        wire [31:0] n,p;
        m08_m085_measure_window #(.COMMANDS(2)) dut(clk,rst,busy,fault,count,neurons,pages,
          obs_fault,quiet,traffic,stalled,started,finished,invalid,window,busy_count,
          stalls,channels,terminal,n,p);
        task step;begin @(posedge clk);#1;@(negedge clk);end endtask
        initial begin
            step;rst=1;step;
            busy=1;stalled=5'b10001;step;
            busy=0;stalled=0;count=1;step;
            busy=1;stalled=5'b00001;step;
            busy=0;stalled=0;count=2;traffic=160'h123;neurons=8;pages=2;step;
            if(!started || !finished || invalid || window!=3 || busy_count!=2 ||
               stalls!=2 || channels[63:0]!=2 || channels[319:256]!=1 ||
               terminal!=160'h123 || n!=8 || p!=2)$fatal(1,"boundary/count");
            repeat(3)step;
            if(window!=3 || invalid)$fatal(1,"snapshot not frozen");
            traffic=0;step;if(!invalid || terminal!=160'h123)$fatal(1,"late transfer not rejected");
            rst=0;step;rst=1;busy=0;count=0;step;
            busy=1;step;busy=0;count=2;quiet=0;step;
            if(!finished || !invalid)$fatal(1,"nonquiet terminal accepted");
            $display("PASS");$finish;
        end
        endmodule"""
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);path=d/"tb.sv";exe=d/"sim";path.write_text(tb)
            subprocess.run(["iverilog","-g2012","-s","test","-o",str(exe),str(RTL/"m08_m085_measure_window.v"),str(path)],check=True)
            run=subprocess.run(["vvp",str(exe)],capture_output=True,text=True,timeout=5)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn("PASS",run.stdout)
