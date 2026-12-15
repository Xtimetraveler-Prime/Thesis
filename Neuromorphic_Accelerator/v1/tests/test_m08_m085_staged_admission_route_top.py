"""Real retained MMIO-neural path, independent numerical oracle and interruptions.
Synthetic DDR and trust only; never physical DMA or release.
"""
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
import m08_paged_m06_lif_fixture as fixture

SOURCES=tuple(RTL/name for name in (
    "m08_host_staged_page_bank.sv",
    "m08_paged_m06_lif_engine.v",
    "m08_m085_staged_page_admission.v",
    "m08_m085_axi128_local_capture_engine.v",
    "m08_m085_axi_retained_observer.v",
    "m08_m085_staged_admission_page_candidate.v",
    "m08_m085_staged_admission_bank_bridge.v",
    "m08_m085_staged_admission_neural_shell.v",
    "m08_m085_kernel_dma_lease_fence.v",
    "m08_m085_trusted_control_abi.v",
    "m08_m085_work_command_sequencer.v",
    "m08_m085_retained_axil_control.v",
    "m08_m085_staged_admission_managed_candidate.v",
    "m08_m085_staged_admission_pspl_route_top.v",
))
PASS="M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS"


class StagedAdmissionRouteTopTests(unittest.TestCase):
    def test_private_pipeline_and_native_scope(self):
        bridge=(RTL/"m08_m085_staged_admission_bank_bridge.v").read_text()
        for term in ("snapshot_write_mask[sw]", "page_snapshot[sw*32 +:32]<=snapshot_write_data;",
                     "LOAD_CAPTURE_FLUSH:", "SAVE_HEADER_CHECK:", "snapshot_write_mask<=64'd0;",
                     "snapshot_write_mask<=64'b1 << word_index;"):
            self.assertIn(term,bridge)
        self.assertNotIn("page_snapshot<=axi_read_page",bridge)
        self.assertNotIn("page_snapshot[word_index*32 +:32]<=",bridge)
        engine=(RTL/"m08_m085_axi128_local_capture_engine.v").read_text()
        self.assertEqual(engine.count("write_page_q<="),1)
        self.assertIn("if (state==IDLE) write_page_q<=req_write_page;",engine)
        self.assertIn("assign read_page=read_page_valid_q ? read_staging : 2048'd0;",engine)
        self.assertEqual(engine.count("read_staging[beat*128 +:128]<="),1)
        self.assertNotIn("read_page<=",engine)
        page=(RTL/"m08_m085_staged_admission_page_candidate.v").read_text()
        self.assertEqual(page.count("staged_write_page<="),1)
        self.assertIn("if (!guard_busy) staged_write_page<=req_write_page;",page)
        admission=(RTL/"m08_m085_staged_page_admission.v").read_text()
        self.assertEqual(admission.count("forward_addr<="),1)
        self.assertEqual(admission.count("forward_tick<="),1)
        self.assertIn("if(state==IDLE) begin",admission)
        self.assertIn("assign forward_req=(state==LAUNCH) && resetn && !poisoned",admission)
        self.assertIn("live_ok && window_unchanged && !collision && !any_response",admission)
        self.assertIn("if(state==LAUNCH || state==WAIT_RESPONSE)",admission)
        builder=(ROOT/"scripts/m08_m085_staged_admission_integrated_v6_bd.tcl").read_text()
        for term in ("m08_m085_staged_admission_pspl_route_top", "m08_m085_staged_admission_bank_bridge",
                     "open_checkpoint $routed", "route_design completed successfully",
                     "REGISTERED_WORD_WRITE_PIPELINE", "LOCAL_IDLE_WRITE_CAPTURE_SINGLE_QUALIFIED_READ_BUFFER", "LOCAL_METADATA_CAPTURE_STATIC_VALIDATE_LIVE_LAUNCH", "clk_pl_0", "100000000"):
            self.assertIn(term,builder)
        for term in ("write_bitstream", "program_hw_devices", "set_false_path",
                     "set_multicycle_path", "CONST_VAL", "ALLOW_COMBINATORIAL_LOOPS"):
            self.assertNotIn(term,builder)
        subprocess.run(["bash","-n",str(ROOT/"scripts/run_m08_m085_staged_admission_integrated_v6_pc.sh")],check=True)

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),
                         "real Icarus required, no mock result")
    def test_new_retained_neural_path_and_interruptions(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            exe=path/"retained_managed.vvp"
            tb=path/"tb_wrapped.sv"
            tb.write_text((RTL/"tb_m08_m085_fixed_managed_neural.sv").read_text()
                .replace("m08_m085_fixed_managed_neural_candidate #(\n        .GUARD_WAIT_CYCLES(4096),.AXI_STALL_CYCLES(48),\n        .HOST_WAIT_CYCLES(16),.ENABLE_RETAINED_SOURCE(ENABLE),.POOL_BUS_BASE(64'h7fef0000)\n    ) dut(", "m08_m085_staged_admission_pspl_route_top dut(")
                .replace("dut.lease_active","dut.accel.lease_active")
                .replace("dut.neural.","dut.accel.neural.")
                .replace("    initial begin\n        if(!$value$plusargs(\"CASE=%d\",case_id))", r"""    integer snapshot_word_commits=0;
    integer admission_launches=0;
    always @(posedge clk) begin
        if(dut.accel.neural.bridge.page_axi.forward_req)begin
            if(!dut.accel.neural.bridge.page_axi.admission.live_ok ||
               !dut.accel.neural.bridge.page_axi.admission.window_unchanged)
                $fatal(1,"launch without current authorization");
            admission_launches=admission_launches+1;
        end
    end
    always @(posedge clk) begin
        if(dut.accel.neural.bridge.snapshot_write_mask!=0)begin
            if(!$onehot(dut.accel.neural.bridge.snapshot_write_mask))
                $fatal(1,"private snapshot write not one-hot");
            snapshot_word_commits=snapshot_word_commits+1;
        end
    end
    initial begin
        if(!$value$plusargs("CASE=%d",case_id))""")
                .replace('              $display("M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS");', r"""              if(snapshot_word_commits!=3200)$fatal(1,"wrong private snapshot word commit count");
              $display("M085_PIPELINED_SNAPSHOT_3200_WORDS_PASS");
              if(admission_launches!=75)$fatal(1,"wrong staged admission launch count");
              $display("M085_STAGED_ADMISSION_75_LAUNCHES_PASS");
              $display("M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS");""")
                .replace("              29:begin", r"""              30,31:begin
                  start_page_request(0,6,0);
                  if(case_id==31)begin
                      wait_bank_transfer(0,6);
                      start_neural_dispatch(6);
                      start_page_request(1,6,0);
                  end
                  for(i=0;i<3500 && !(dut.accel.neural.bridge.snapshot_write_mask!=0 &&
                     dut.accel.neural.bridge.state==(case_id==30 ? 5'd23 : 5'd14));i=i+1)
                      begin @(posedge clk);#1;end
                  if(i==3500)$fatal(1,"missing pending private snapshot write");
                  @(negedge clk);driver_bound_verified=0;
                  repeat(6)begin @(posedge clk);#1;end
                  if(!retained_closed || lease_sealed || !poisoned || done ||
                     completed_save || aw_seen!=0 || ar_seen!=1 ||
                     work_completed_commands!=(case_id==30 ? 0 : 2) ||
                     dut.accel.neural.bridge.snapshot_write_mask!=0)
                      $fatal(1,"private write pipeline escaped revoke");
                  $display("M085_PIPELINED_PRIVATE_REVOKE_PASS case=%0d",case_id);
              end
              32,33,34,35:begin
                  if(case_id>=34)begin
                      start_page_request(0,6,0);
                      wait_bank_transfer(0,6);
                      start_neural_dispatch(6);
                  end
                  write_axil(12'h024,6);write_axil(12'h028,0);
                  fork
                      begin
                          write_axil(12'h02c,case_id>=34 ? 32'd3 : 32'd1);
                      end
                      begin
                          for(i=0;i<3500 &&
                              dut.accel.neural.bridge.page_axi.admission.state!=
                                  (case_id%2==0 ? 2'd1 : 2'd2);i=i+1)
                              begin @(posedge clk);#1;end
                          if(i==3500)$fatal(1,"missing staged guard boundary");
                          @(negedge clk);driver_bound_verified=0;
                          #1;if(dut.accel.neural.bridge.page_axi.forward_req)
                              $fatal(1,"revoked guard presented launch");
                      end
                  join
                  repeat(6)begin @(posedge clk);#1;end
                  if(!retained_closed || lease_sealed || !poisoned || done ||
                     completed_save || aw_seen!=0 || ar_seen!=(case_id>=34 ? 1 : 0) ||
                     w_seen!=0 || r_seen!=(case_id>=34 ? 16 : 0) ||
                     work_completed_commands!=(case_id>=34 ? 2 : 0) ||
                     retained_busy || m_axi_awvalid || m_axi_arvalid)
                      $fatal(1,"prelaunch revoke escaped staged admission");
                  $display("M085_STAGED_PRELAUNCH_REVOKE_PASS case=%0d",case_id);
              end
              29:begin"""))
            self.assertIn("m08_m085_staged_admission_pspl_route_top dut(",tb.read_text())
            self.assertNotIn("m08_m085_fixed_managed_neural_candidate #(",tb.read_text())
            _,net,events,_,_,_,_=fixture.source()
            self.assertEqual(len(events),17)
            self.assertEqual(len(net.synapses),5)
            golden=path/"independent_m02_m03_512_check_only.hex"
            edge=path/"original_m6eg_5_edges.hex"
            fixture.write_hex(golden,fixture.golden_words())
            fixture.write_hex(edge,fixture.edge_words())
            plus=[f"+golden={golden}",f"+edge={edge}"]
            for slot in range(6):
                words=fixture.neural_words(slot)
                self.assertTrue(fixture.audit_page(words,slot,0))
                file=path/f"original_m6nf_slot_{slot}.hex"
                fixture.write_hex(file,words)
                plus.append(f"+page{slot}={file}")
            for enabled,cases in ((1,(0,20,21,22,23,24,25,27,28,29,30,31,32,33,34,35)),):
                comp=subprocess.run(
                    ["iverilog","-g2012","-s","tb_m08_m085_fixed_managed_neural",
                     f"-Ptb_m08_m085_fixed_managed_neural.ENABLE={enabled}",
                     "-o",str(exe),*[str(p) for p in SOURCES],str(tb)],
                    capture_output=True,text=True,timeout=90)
                self.assertEqual(comp.returncode,0,comp.stdout+comp.stderr)
                self.assertEqual(comp.stderr.strip(),"","Icarus warnings not accepted")
                for case in cases:
                    with self.subTest(case=case):
                        sim=subprocess.run(["vvp",str(exe),f"+CASE={case}",*plus],
                            capture_output=True,text=True,timeout=120)
                        self.assertEqual(sim.returncode,0,sim.stdout+sim.stderr)
                        self.assertEqual(sim.stderr.strip(),"")
                        if case==0:
                            for marker in (PASS,
                                "M085_PIPELINED_SNAPSHOT_3200_WORDS_PASS",
                                "M085_STAGED_ADMISSION_75_LAUNCHES_PASS",
                                "M08_5_REAL_LIF_AXI_BANK_M02_M03_512_PARITY_24_DISPATCHES_5_EDGES_PASS",
                                "M08_5_M6EG_SEVENTH_SLOT_FIVE_EDGE_BOOTSTRAP_PASS"):
                                self.assertEqual(sim.stdout.count(marker),1,sim.stdout)
                            self.assertEqual(sim.stdout.count("M08_5_AXIDDR_REAL_SIGNED16_PAGE_PASS tick="),24)
                            self.assertEqual(sim.stdout.count("M08_5_AXIDDR_TICK_BARRIER_PASS tick="),4)
                        elif case in (32,33,34,35):
                            self.assertIn(f"M085_STAGED_PRELAUNCH_REVOKE_PASS case={case}",sim.stdout)
                        elif case in (30,31):
                            self.assertIn(f"M085_PIPELINED_PRIVATE_REVOKE_PASS case={case}",sim.stdout)
                        elif case==29:
                            self.assertIn("M085_FIXED_WRONG_LEASE_CONTAINED",sim.stdout)
                        elif case==28:
                            self.assertIn("M085_TIMING_CORRUPT_READBACK_REJECTED",sim.stdout)
                        elif case==26:
                            self.assertIn("M085_RETAINED_MANAGED_DISABLED_PASS",sim.stdout)
                        else:
                            self.assertIn(f"M085_RETAINED_MANAGED_INTERRUPTION_PASS case={case}",sim.stdout)


if __name__=="__main__":
    unittest.main()
