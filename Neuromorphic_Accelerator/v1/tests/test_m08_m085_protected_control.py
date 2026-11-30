"""Real v6 RTL with captured AXI protection attributes; synthetic trust only."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
sys.path.insert(0,str(ROOT/"scripts"))
import m08_paged_m06_lif_fixture as fixture
import test_m08_m085_staged_admission_route_top as previous

SOURCES=tuple(RTL/{
    "m08_m085_retained_axil_control.v":"m08_m085_protected_axil_control.v",
    "m08_m085_staged_admission_managed_candidate.v":"m08_m085_protected_managed_candidate.v",
    "m08_m085_staged_admission_pspl_route_top.v":"m08_m085_protected_pspl_route_top.v",
}.get(p.name,p.name) for p in previous.SOURCES)

class ProtectedControlTests(unittest.TestCase):
    def test_source_keeps_independent_authority(self):
        s=(RTL/"m08_m085_protected_axil_control.v").read_text()
        for x in ("aw_prot_q<=s_axi_awprot","aw_authority_q<=protection_live",
                  "w_authority_q<=protection_live","aw_prot_q==3'b011",
                  "s_axi_arprot==3'b011","accepted_write && work_selected",
                  "(accepted_write || accepted_read) && !work_selected",
                  "csr_trusted && driver_bound_verified && control_route_verified"):
            self.assertIn(x,s)
        top=(RTL/"m08_m085_protected_pspl_route_top.v").read_text()
        for x in ("csr_trusted(csr_trusted)","driver_bound_verified(driver_bound_verified)",
                  "control_route_verified(control_route_verified)","interconnect_drain_ack(interconnect_drain_ack)"):
            self.assertIn(x,top)

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real RTL required")
    def test_protection_and_complete_neural_regression(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            tb=(RTL/"tb_m08_m085_fixed_managed_neural.sv").read_text()
            tb=tb.replace("m08_m085_fixed_managed_neural_candidate #(\n        .GUARD_WAIT_CYCLES(4096),.AXI_STALL_CYCLES(48),\n        .HOST_WAIT_CYCLES(16),.ENABLE_RETAINED_SOURCE(ENABLE),.POOL_BUS_BASE(64'h7fef0000)\n    ) dut(","m08_m085_protected_pspl_route_top dut(")
            tb=tb.replace("dut.lease_active","dut.accel.lease_active").replace("dut.neural.","dut.accel.neural.")
            tb=tb.replace("s_axi_awprot=0,s_axi_arprot=0","s_axi_awprot=3'b011,s_axi_arprot=3'b011")
            tb=tb.replace("    task grant_dma_lease;",r"""
    task probe_read;
        input [11:0] addr;
        input [2:0] prot;
        input [1:0] resp;
        input [31:0] data;
        begin
            @(negedge clk);s_axi_araddr=addr;s_axi_arprot=prot;s_axi_arvalid=1;
            #1;if(!s_axi_arready)$fatal(1,"AR unavailable");
            @(posedge clk);#1;
            @(negedge clk);s_axi_arvalid=0;s_axi_arprot=3'b011;
            repeat(3)begin @(posedge clk);#1;
                if(!s_axi_rvalid || s_axi_rresp!==resp || s_axi_rdata!==data)
                    $fatal(1,"read protection/response changed under backpressure prot=%0d",prot);
            end
            @(negedge clk);s_axi_rready=1;
            @(posedge clk);#1;
            @(negedge clk);s_axi_rready=0;
            if(s_axi_rvalid)$fatal(1,"duplicate R");
        end
    endtask
    task probe_denied_write;
        input [11:0] addr;
        input [2:0] prot;
        input integer order;
        input integer revoke;
        begin
            // AW-first and W-first both legal. Change AWPROT after its
            // handshake; only captured PROT may decide the write.
            @(negedge clk);s_axi_awaddr=addr;s_axi_awprot=prot;
            s_axi_wdata=32'hffffffff;s_axi_wstrb=4'hf;
            if(order==0)s_axi_awvalid=1;else s_axi_wvalid=1;
            #1;
            if(order==0 ? !s_axi_awready : !s_axi_wready)$fatal(1,"first half blocked");
            @(posedge clk);#1;
            @(negedge clk);s_axi_awvalid=0;s_axi_wvalid=0;
            if(revoke)driver_bound_verified=0;
            @(posedge clk);#1;
            @(negedge clk);
            if(revoke)driver_bound_verified=1;
            if(order==0)begin s_axi_awprot=3'b011;s_axi_wvalid=1;end
            else begin s_axi_awprot=prot;s_axi_awvalid=1;end
            #1;
            if(order==0 ? !s_axi_wready : !s_axi_awready)$fatal(1,"second half blocked");
            @(posedge clk);#1;
            @(negedge clk);s_axi_awvalid=0;s_axi_wvalid=0;s_axi_awprot=3'b011;
            repeat(4)begin @(posedge clk);#1;end
            if(!s_axi_bvalid || s_axi_bresp!==2'b11)$fatal(1,"denied write not DECERR");
            repeat(3)begin @(posedge clk);#1;
                if(!s_axi_bvalid || s_axi_bresp!==2'b11)$fatal(1,"B response unstable");
            end
            @(negedge clk);s_axi_bready=1;
            @(posedge clk);#1;
            @(negedge clk);s_axi_bready=0;
            if(s_axi_bvalid)$fatal(1,"duplicate B");
        end
    endtask
    task grant_dma_lease;""")
            tb=tb.replace("        grant_dma_lease();",r"""
        if(case_id==40)begin
            for(i=0;i<8;i=i+1)if(i!=3)begin
                probe_read(12'h004,i,2'b11,0);
                probe_denied_write(12'h010,i,i%2,0);
            end
            // Even correct AxPROT cannot survive an intervening loss of
            // platform authority, in either split-write ordering.
            probe_denied_write(12'h010,3,0,1);
            probe_denied_write(12'h010,3,1,1);
            probe_read(12'h010,3,0,0);
            probe_read(12'h004,3,0,32'h00010002);
            if(poisoned || lease_granted || active_generation!=0 || aw_seen || ar_seen)
                $fatal(1,"denied pregrant access mutated accelerator");
            $display("M085_PROTECTED_PREGRANT_DENIAL_PASS");
            case_id=0;
        end
        grant_dma_lease();
        if(case_id==41)begin
            probe_read(12'h030,0,2'b11,0);
            probe_denied_write(12'h02c,2,0,0);
            probe_denied_write(12'h020,0,1,0);
            probe_read(12'h034,3,0,0);
            if(!lease_granted || poisoned || work_busy || aw_seen || ar_seen)
                $fatal(1,"denied idle RUN access mutated accelerator");
            $display("M085_PROTECTED_RUN_DENIAL_PASS");
            case_id=0;
        end""")
            # After a retained operational reset the managed wrapper removes
            # external CSR trust; the new filter rejects before downstream
            # decode (DECERR, not the older downstream SLVERR). Require
            # the stronger rejection plus unchanged descriptor and bus.
            tb=tb.replace("if(!s_axi_bvalid || s_axi_bresp!=2'b10 || lease_granted)\\n                    $fatal(1,\"reset allowed a new descriptor\");",
                "if(!s_axi_bvalid || s_axi_bresp!=2'b11 || lease_granted ||\\n"
                "                   dut.accel.control_plane.control.base_q!=0 ||\\n"
                "                   aw_seen!=expected_aw || ar_seen!=expected_ar)\\n"
                "                    $fatal(1,\"reset allowed a new descriptor\");")
            self.assertIn("dut.accel.control_plane.control.base_q!=0",tb)
            self.assertIn("m08_m085_protected_pspl_route_top dut(",tb)
            path=d/"tb.sv";path.write_text(tb);exe=d/"sim"
            comp=subprocess.run(["iverilog","-g2012","-s","tb_m08_m085_fixed_managed_neural","-o",str(exe),*[str(p) for p in SOURCES],str(path)],capture_output=True,text=True,timeout=90)
            self.assertEqual(comp.returncode,0,comp.stdout+comp.stderr)
            self.assertEqual(comp.stderr.strip(),"")
            plus=[]
            for name,words in [("golden",fixture.golden_words()),("edge",fixture.edge_words())]+[(f"page{i}",fixture.neural_words(i)) for i in range(6)]:
                f=d/(name+".hex");fixture.write_hex(f,words);plus.append(f"+{name}={f}")
            for case in (0,20,21,22,23,24,25,27,28,29,40,41):
                with self.subTest(case=case):
                    sim=subprocess.run(["vvp",str(exe),f"+CASE={case}",*plus],capture_output=True,text=True,timeout=120)
                    self.assertEqual(sim.returncode,0,sim.stdout+sim.stderr)
                    self.assertEqual(sim.stderr.strip(),"")
                    if case in (0,40,41):
                        self.assertIn(previous.PASS,sim.stdout)
                        if case==40:self.assertIn("M085_PROTECTED_PREGRANT_DENIAL_PASS",sim.stdout)
                        if case==41:self.assertIn("M085_PROTECTED_RUN_DENIAL_PASS",sim.stdout)
                    elif case==28:self.assertIn("M085_TIMING_CORRUPT_READBACK_REJECTED",sim.stdout)
                    elif case==29:self.assertIn("M085_FIXED_WRONG_LEASE_CONTAINED",sim.stdout)
                    else:self.assertIn(f"M085_RETAINED_MANAGED_INTERRUPTION_PASS case={case}",sim.stdout)
