"""Real full-AXI secure endpoint and protected neural integration.

Master mapping, firmware actions, and downstream DDR bus are synthetic.
No physical route, cold recovery, kernel binding or authority is claimed.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from test_m08_m085_protected_control import SOURCES, fixture, previous

ROOT = Path(__file__).resolve().parents[1]
RTL = ROOT / "rtl/m08"
AUTH = RTL / "m08_m085_secure_authority.v"
TOP = RTL / "m08_m085_authorized_route_candidate.v"
REAL_RTL = shutil.which("iverilog") and shutil.which("vvp")


def run(cmd, timeout=90):
    r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True,
                       timeout=timeout)
    if r.returncode or r.stderr.strip():
        raise AssertionError(f"{cmd[0]} rc={r.returncode}\n{r.stdout}\n{r.stderr}")
    return r.stdout


class SecureAuthorityTests(unittest.TestCase):
    def test_no_external_trust_or_release_inputs(self):
        s = TOP.read_text()
        self.assertNotIn("input wire csr_trusted", s)
        self.assertNotIn("input wire driver_bound_verified", s)
        self.assertNotIn("input wire control_route_verified", s)
        self.assertNotIn("input wire interconnect_drain_ack", s)
        for token in ("ENABLE_REVIEWED_MASTER=0", "MASTER_MASK=0",
                      "m08_m085_axi_retained_observer hp_observer",
                      ".csr_trusted(authority_live)", ".driver_bound_verified(authority_live)",
                      ".control_route_verified(authority_live)",
                      ".interconnect_drain_ack(initial_ack)",
                      ".source_counts(source_observer_counts)", ".downstream_counts(hp_counts)"):
            self.assertIn(token, s)
        for token in ("s_axi_awuser", "s_axi_aruser", "MASTER_MASK!=0",
                      "s_axi_awprot==3'b001", "s_axi_arprot==3'b001",
                      "write_left<={1'b0,s_axi_awlen}+9'd1", "if(unsafe_now)"):
            self.assertIn(token, AUTH.read_text())

    @unittest.skipUnless(REAL_RTL, "real RTL required")
    def test_full_axi_authority_protocol_and_faults(self):
        tb = RTL / "tb_m08_m085_secure_authority.sv"
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "sim"
            for enable, marker in ((0, "M085_SECURE_DEFAULT_DENY_PASS"),
                                   (1, "M085_SECURE_AUTHORITY_PASS cases=33")):
                run(["iverilog", "-g2012", "-s", "tb_m08_m085_secure_authority",
                     f"-Ptb_m08_m085_secure_authority.ENABLE={enable}",
                     "-o", exe, AUTH, tb])
                self.assertIn(marker, run(["vvp", exe]))

    @unittest.skipUnless(REAL_RTL, "real RTL required")
    def test_authority_drives_actual_neural_control(self):
        tb = (RTL / "tb_m08_m085_fixed_managed_neural.sv").read_text()
        tb = tb.replace("m08_m085_fixed_managed_neural_candidate #(\n"
                        "        .GUARD_WAIT_CYCLES(4096),.AXI_STALL_CYCLES(48),\n"
                        "        .HOST_WAIT_CYCLES(16),.ENABLE_RETAINED_SOURCE(ENABLE),.POOL_BUS_BASE(64'h7fef0000)\n"
                        "    ) dut(",
                        "m08_m085_authorized_route_candidate #(\n"
                        "        .ENABLE_REVIEWED_MASTER(ENABLE),.MASTER_MASK(16'hffff),"
                        ".MASTER_VALUE(16'hbeef)\n    ) dut(")
        tb = tb.replace("dut.lease_active", "dut.accel.lease_active").replace(
            "dut.neural.", "dut.accel.neural.")
        tb = tb.replace("s_axi_awprot=0,s_axi_arprot=0",
                        "s_axi_awprot=3'b011,s_axi_arprot=3'b011")
        tb = tb.replace("    reg csr_trusted=1,driver_bound_verified=1,control_route_verified=1;", r"""
    reg csr_trusted=1,driver_bound_verified=1,control_route_verified=1;
    reg secure_awvalid=0,secure_wvalid=0,secure_bready=0;
    reg [15:0] secure_user=16'hbeef;
    reg [127:0] secure_word=1;
    wire secure_awready,secure_wready,secure_bvalid;
    wire [1:0] secure_bresp;
    wire [15:0] secure_bid;
    wire authority_live,initial_ack,authority_consumed,authority_fault,generation_seen;
    wire hp_quiet,hp_fault;
    wire [159:0] hp_counts;
""")
        tb = tb.replace("""        .csr_trusted(csr_trusted),
        .driver_bound_verified(driver_bound_verified),
        .control_route_verified(control_route_verified),
        .interconnect_drain_ack(interconnect_drain_ack),""", r"""
        .authority_live(authority_live),.initial_ack(initial_ack),
        .authority_consumed(authority_consumed),.authority_fault(authority_fault),
        .generation_seen(generation_seen),
        .hp_quiet(hp_quiet),.hp_fault(hp_fault),.hp_counts(hp_counts),
        // In this synthetic fixture only, downstream equals source bus.
        .hp_awvalid(m_axi_awvalid),.hp_awready(m_axi_awready),
        .hp_wvalid(m_axi_wvalid),.hp_wready(m_axi_wready),
        .hp_bvalid(m_axi_bvalid),.hp_bready(m_axi_bready),
        .hp_arvalid(m_axi_arvalid),.hp_arready(m_axi_arready),
        .hp_rvalid(m_axi_rvalid),.hp_rready(m_axi_rready),
        .hp_aw_payload({m_axi_awid,m_axi_awaddr,m_axi_awlen,m_axi_awsize,
                        m_axi_awburst,m_axi_awlock,m_axi_awcache,m_axi_awprot,m_axi_awqos}),
        .hp_ar_payload({m_axi_arid,m_axi_araddr,m_axi_arlen,m_axi_arsize,
                        m_axi_arburst,m_axi_arlock,m_axi_arcache,m_axi_arprot,m_axi_arqos}),
        .hp_w_payload({m_axi_wdata,m_axi_wstrb,m_axi_wlast}),
        .hp_b_payload({m_axi_bid,m_axi_bresp}),
        .hp_r_payload({m_axi_rid,m_axi_rdata,m_axi_rresp,m_axi_rlast}),
        .secure_axi_awid(16'h1111),.secure_axi_awaddr(40'h00a4001000),
        .secure_axi_awuser(secure_user),.secure_axi_awprot(3'b001),
        .secure_axi_awlen(8'd0),.secure_axi_awsize(3'd2),.secure_axi_awburst(2'd1),
        .secure_axi_awlock(1'b0),.secure_axi_awvalid(secure_awvalid),
        .secure_axi_awready(secure_awready),.secure_axi_wdata(secure_word),
        .secure_axi_wstrb(16'h000f),.secure_axi_wlast(1'b1),
        .secure_axi_wvalid(secure_wvalid),.secure_axi_wready(secure_wready),
        .secure_axi_bid(secure_bid),.secure_axi_bresp(secure_bresp),
        .secure_axi_bvalid(secure_bvalid),.secure_axi_bready(secure_bready),
        .secure_axi_arid(16'd0),.secure_axi_araddr(40'd0),.secure_axi_aruser(16'd0),
        .secure_axi_arprot(3'd0),.secure_axi_arlen(8'd0),.secure_axi_arsize(3'd2),
        .secure_axi_arburst(2'd1),.secure_axi_arlock(1'b0),.secure_axi_arvalid(1'b0),
        .secure_axi_arready(),.secure_axi_rid(),.secure_axi_rdata(),
        .secure_axi_rresp(),.secure_axi_rlast(),.secure_axi_rvalid(),
        .secure_axi_rready(1'b0),""")
        tb = tb.replace("    task grant_dma_lease;", r"""
    task secure_cmd;
        input [31:0] cmd;
        input [15:0] mid;
        input [1:0] resp;
        begin
            @(negedge clk);secure_user=mid;secure_word=cmd;secure_awvalid=1;
            #1;if(!secure_awready)$fatal(1,"secure AW blocked");
            @(negedge clk);secure_awvalid=0;secure_wvalid=1;
            #1;if(!secure_wready)$fatal(1,"secure W blocked");
            @(negedge clk);secure_wvalid=0;
            #1;if(!secure_bvalid || secure_bresp!==resp || secure_bid!==16'h1111)
                $fatal(1,"secure command response mismatch");
            secure_bready=1;@(negedge clk);secure_bready=0;
        end
    endtask
    task denied_descriptor;
        begin
            @(negedge clk);s_axi_awaddr=12'h010;s_axi_wdata=32'h7fef0000;
            s_axi_awvalid=1;s_axi_wvalid=1;
            @(negedge clk);s_axi_awvalid=0;s_axi_wvalid=0;
            repeat(3)@(negedge clk);
            if(!s_axi_bvalid || s_axi_bresp!=3 || lease_granted || active_generation!=0 ||
               dut.accel.control_plane.control.base_q!=0 || aw_seen!=0 || ar_seen!=0)
                $fatal(1,"unarmed descriptor not denied");
            s_axi_bready=1;@(negedge clk);s_axi_bready=0;
        end
    endtask
    task grant_dma_lease;""")
        tb = tb.replace("        grant_dma_lease();", r"""
        denied_descriptor();
        secure_cmd(1,16'hbeee,3);denied_descriptor();
        if(ENABLE==0)begin
            secure_cmd(1,16'hbeef,3);denied_descriptor();
            $display("M085_AUTHORIZED_ROUTE_DEFAULT_DENY_PASS");$finish;
        end
        secure_cmd(1,16'hbeef,0);
        if(!authority_live || !initial_ack || !authority_consumed || authority_fault)
            $fatal(1,"secure arm did not reach CSR");
        if(case_id==50)begin
            write_axil(12'h010,32'h7fef0000);
            @(negedge clk);resetn=0;repeat(2)@(negedge clk);resetn=1;
            secure_cmd(1,16'hbeef,3);denied_descriptor();
            if(authority_live || initial_ack || !authority_fault || !authority_consumed)
                $fatal(1,"reset after descriptor before generation reopened");
            $display("M085_AUTHORIZED_PREGRANT_RESET_PASS");$finish;
        end
        grant_dma_lease();
        if(initial_ack || !generation_seen || !authority_live)
            $fatal(1,"initial witness survived first grant");""")
        tb = tb.replace("              write_axil(12'h020,32'd2);",
                        "              if(hp_counts!==source_observer_counts || !hp_quiet || hp_fault)\n"
                        "                  $fatal(1,\"second cut diverged\");\n"
                        "              write_axil(12'h020,32'd2);")
        tb = tb.replace('              $display("M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS");',
                        '              if(initial_ack || !authority_consumed)\n'
                        '                  $fatal(1,"STOP reopened cold witness");\n'
                        '              secure_cmd(2,16\'hbeef,0);secure_cmd(1,16\'hbeef,3);\n'
                        '              if(authority_live || lease_sealed || initial_ack)\n'
                        '                  $fatal(1,"secure revoke/rearm boundary failed");\n'
                        '              $display("M085_AUTHORIZED_ROUTE_FULL_PASS");\n'
                        '              $display("M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS");')
        self.assertIn("m08_m085_authorized_route_candidate #(", tb)
        self.assertIn("M085_AUTHORIZED_ROUTE_FULL_PASS", tb)
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            path = d / "tb.sv"
            path.write_text(tb)
            exe = d / "sim"
            plus = []
            for name, words in [("golden", fixture.golden_words()), ("edge", fixture.edge_words())] + [
                    (f"page{i}", fixture.neural_words(i)) for i in range(6)]:
                f = d / (name + ".hex")
                fixture.write_hex(f, words)
                plus.append(f"+{name}={f}")
            for enable, cases in ((0, [(0, "M085_AUTHORIZED_ROUTE_DEFAULT_DENY_PASS")]),
                                  (1, [(0, "M085_AUTHORIZED_ROUTE_FULL_PASS"),
                                       (50, "M085_AUTHORIZED_PREGRANT_RESET_PASS")])):
                run(["iverilog", "-g2012", "-s", "tb_m08_m085_fixed_managed_neural",
                     f"-Ptb_m08_m085_fixed_managed_neural.ENABLE={enable}", "-o", exe,
                     *SOURCES, AUTH, TOP, path])
                for case, marker in cases:
                    with self.subTest(enable=enable, case=case):
                        result = run(["vvp", exe, f"+CASE={case}", *plus], timeout=120)
                        self.assertIn(marker, result)
                        if enable and case == 0:
                            self.assertIn(previous.PASS, result)
