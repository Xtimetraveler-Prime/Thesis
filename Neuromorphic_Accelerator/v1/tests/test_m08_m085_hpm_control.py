"""Full HPM control candidate: artificial master IDs and synthetic DDR only."""
from pathlib import Path
import tempfile
import unittest
from test_m08_m085_secure_authority import SOURCES, fixture, previous, AUTH, RTL, REAL_RTL, run

BRIDGE = RTL / "m08_m085_normal_control_bridge.v"
HPM = RTL / "m08_m085_hpm_control_candidate.v"
DIRECT = RTL / "m08_m085_direct_pspl_candidate.v"

class HpmControlTests(unittest.TestCase):
    def test_source_retained_and_default_deny(self):
        top=HPM.read_text()
        for term in ("ENABLE_NORMAL_MASTER=0", "NORMAL_MASK=0",
                     "write_secure<=", "read_secure<=", ".resetn(retention_resetn)",
                     ".operational_resetn(resetn)", ".authority_live(authority_live)"):
            self.assertIn(term,top)
        self.assertNotIn("input wire csr_trusted",top)
        self.assertNotIn("input wire interconnect_drain_ack",top)

    def test_direct_pspl_source_contract(self):
        top = DIRECT.read_text()
        for term in ("ENABLE_REVIEWED_MASTER=0", "ENABLE_NORMAL_MASTER=0",
                     "AWUSER_WIDTH 16, ARUSER_WIDTH 16", "ADDR_WIDTH 49, ID_WIDTH 6",
                     "ADDR_WIDTH 40, ID_WIDTH 16", "ASSOCIATED_RESET retention_resetn",
                     "assign m_axi_awid={5'b0,engine_awid}",
                     ".m_axi_bid((|m_axi_bid))", ".m_axi_rid((|m_axi_rid))",
                     ".hp_b_payload({|m_axi_bid,m_axi_bresp})",
                     ".hp_r_payload({|m_axi_rid,m_axi_rdata,m_axi_rresp,m_axi_rlast})"):
            self.assertIn(term, top)
        self.assertNotIn("input wire hp_",top)
        self.assertNotIn("input wire csr_trusted",top)

    @unittest.skipUnless(REAL_RTL, "real RTL required")
    def test_normal_full_axi_lanes_denials_and_debt(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"sim"
            for enable,marker in ((0,"M085_NORMAL_DEFAULT_DENY_PASS"),
                                  (1,"M085_NORMAL_BRIDGE_PASS cases=46")):
                run(["iverilog","-g2012","-s","tb_m08_m085_normal_control_bridge",
                     f"-Ptb_m08_m085_normal_control_bridge.ENABLE={enable}",
                     "-o",exe,BRIDGE,RTL/"tb_m08_m085_normal_control_bridge.sv"])
                self.assertIn(marker,run(["vvp",exe]))

    @unittest.skipUnless(REAL_RTL, "real RTL required")
    def test_single_hpm_full_inference(self):
        self.run_hpm_fixture(False)

    @unittest.skipUnless(REAL_RTL, "real RTL required")
    def test_direct_pspl_full_width_inference_and_id_faults(self):
        self.run_hpm_fixture(True)

    @unittest.skipUnless(REAL_RTL, "real RTL required")
    def test_actual_native_route_top_apu_class_inference(self):
        self.run_hpm_fixture(True,route=True)

    @unittest.skipUnless(REAL_RTL, "real RTL required")
    def test_native_explicit_qualified_route_full_oracle(self):
        self.run_hpm_fixture(True,route=True,explicit=True)

    def run_hpm_fixture(self, direct,route=False,explicit=False):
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

        # Replace both old test fixture ports with one actual full HPM bus.
        tb = tb.replace("m08_m085_authorized_route_candidate #(",
                        "m08_m085_hpm_control_candidate #(")
        tb = tb.replace(".MASTER_VALUE(16'hbeef)\n    ) dut(",
                        ".MASTER_VALUE(16'hbeef),.ENABLE_NORMAL_MASTER(ENABLE),"
                        ".NORMAL_MASK(16'hffff),.NORMAL_VALUE(16'hcafe)\n    ) dut(")
        start = tb.index("        .s_axi_awaddr(s_axi_awaddr)")
        end = tb.index("        .authority_live(authority_live)", start)
        tb = tb[:start] + tb[end:]
        start = tb.index("        .secure_axi_awid(")
        end = tb.index("        .drain_request(", start)
        tb = tb[:start] + r"""
        .s_axi_awid(16'h1111),.s_axi_awaddr(secure_mode ? 40'h00a4001000 :
                                           {28'h00a4000,s_axi_awaddr}),
        .s_axi_awuser(secure_mode ? secure_user : normal_user),
        .s_axi_awprot(secure_mode ? 3'b001:s_axi_awprot),
        .s_axi_awlen(8'd0),.s_axi_awsize(3'd2),.s_axi_awburst(2'd1),
        .s_axi_awlock(1'b0),.s_axi_awvalid(secure_mode ? secure_awvalid:s_axi_awvalid),
        .s_axi_awready(hpm_awready),
        .s_axi_wdata(secure_mode ? secure_word:({96'd0,s_axi_wdata} << (32*s_axi_awaddr[3:2]))),
        .s_axi_wstrb(secure_mode ? 16'hf:(16'hf << (4*s_axi_awaddr[3:2]))),
        .s_axi_wlast(1'b1),.s_axi_wvalid(secure_mode ? secure_wvalid:s_axi_wvalid),
        .s_axi_wready(hpm_wready),
        .s_axi_bid(secure_bid),.s_axi_bresp(hpm_bresp),.s_axi_bvalid(hpm_bvalid),
        .s_axi_bready(secure_mode ? secure_bready:s_axi_bready),
        .s_axi_arid(16'h2222),.s_axi_araddr(secure_mode ? 40'h00a4001010 : {28'h00a4000,s_axi_araddr}),
        .s_axi_aruser(secure_mode ? secure_user : normal_user),.s_axi_arprot(secure_mode ? 3'b001:s_axi_arprot),
        .s_axi_arlen(8'd0),.s_axi_arsize(3'd2),.s_axi_arburst(2'd1),
        .s_axi_arlock(1'b0),.s_axi_arvalid(s_axi_arvalid),
        .s_axi_arready(s_axi_arready),.s_axi_rid(),.s_axi_rdata(hpm_rdata),
        .s_axi_rresp(s_axi_rresp),.s_axi_rlast(),.s_axi_rvalid(s_axi_rvalid),
        .s_axi_rready(s_axi_rready),
""" + tb[end:]
        tb = tb.replace("    reg secure_awvalid=0", r"""
    reg secure_mode=0;
    reg [15:0] normal_user=16'hcafe;
    wire hpm_awready,hpm_wready,hpm_bvalid;
    wire [1:0] hpm_bresp;
    wire [127:0] hpm_rdata;
    assign s_axi_awready=!secure_mode && hpm_awready;
    assign s_axi_wready=!secure_mode && hpm_wready;
    assign s_axi_bvalid=!secure_mode && hpm_bvalid;
    assign s_axi_bresp=hpm_bresp;
    assign secure_awready=secure_mode && hpm_awready;
    assign secure_wready=secure_mode && hpm_wready;
    assign secure_bvalid=secure_mode && hpm_bvalid;
    assign secure_bresp=hpm_bresp;
    assign s_axi_rdata=hpm_rdata[32*s_axi_araddr[3:2] +:32];
    reg secure_awvalid=0""")
        tb = tb.replace("@(negedge clk);secure_user=mid;",
                        "@(negedge clk);secure_mode=1;secure_user=mid;")
        tb = tb.replace("secure_bready=1;@(negedge clk);secure_bready=0;",
                        "secure_bready=1;@(negedge clk);secure_bready=0;secure_mode=0;")
        # Full AXI AW precedes W; read pipeline now requires waiting for R.
        tb = tb.replace("s_axi_wdata=data;s_axi_wstrb=4'hf;s_axi_wvalid=1;",
                        "s_axi_wdata=data;s_axi_wstrb=4'hf;")
        tb = tb.replace("if(!s_axi_awready || !s_axi_wready)",
                        "if(!s_axi_awready)")
        tb = tb.replace("@(negedge clk);s_axi_awvalid=0;s_axi_wvalid=0;\n"
                        "            for(cycles=0;",
                        "@(negedge clk);s_axi_awvalid=0;s_axi_wvalid=1;\n"
                        "            #1;if(!s_axi_wready)$fatal(1,\"HPM W blocked\");\n"
                        "            @(negedge clk);s_axi_wvalid=0;\n"
                        "            for(cycles=0;")
        tb = tb.replace("s_axi_arvalid=0;\n            #1;\n"
                        "            if(!s_axi_rvalid",
                        "s_axi_arvalid=0;\n"
                        "            repeat(6)@(negedge clk);\n"
                        "            #1;\n            if(!s_axi_rvalid")
        tb = tb.replace("s_axi_awvalid=1;s_axi_wvalid=1;\n"
                        "            @(negedge clk);s_axi_awvalid=0;s_axi_wvalid=0;\n"
                        "            repeat(3)@(negedge clk);",
                        "s_axi_awvalid=1;\n"
                        "            @(negedge clk);s_axi_awvalid=0;s_axi_wvalid=1;\n"
                        "            @(negedge clk);s_axi_wvalid=0;\n"
                        "            repeat(3)@(negedge clk);")
        # Retained CSR is deliberately not reset by operational fault.
        tb = tb.replace("    task denied_descriptor;\n        begin",
                        "    task denied_descriptor;\n        reg [63:0] prior_base;\n"
                        "        begin\n            prior_base=dut.accel.control_plane.control.base_q;")
        tb = tb.replace("dut.accel.control_plane.control.base_q!=0",
                        "dut.accel.control_plane.control.base_q!=prior_base")
        tb = tb.replace("        if(case_id==50)begin",
                        "        normal_user=16'hcaff;denied_descriptor();normal_user=16'hcafe;\n"
                        "        if(case_id==50)begin")
        tb = tb.replace("    task grant_dma_lease;", r"""
    task fw_status;
        input [31:0] expected;
        begin
            @(negedge clk);secure_mode=1;secure_user=16'hbeef;s_axi_arvalid=1;
            #1;if(!s_axi_arready)$fatal(1,"secure status AR blocked");
            @(negedge clk);s_axi_arvalid=0;
            repeat(2)@(negedge clk);
            #1;if(!s_axi_rvalid || s_axi_rresp!==0 || hpm_rdata!=={96'd0,expected})
                $fatal(1,"secure status got=%h expected=%h",hpm_rdata,expected);
            s_axi_rready=1;@(negedge clk);s_axi_rready=0;secure_mode=0;
        end
    endtask
    task grant_dma_lease;""")
        tb = tb.replace("        secure_cmd(1,16'hbeef,0);",
                        "        fw_status(32'h40);\n        secure_cmd(1,16'hbeef,0);\n        fw_status(32'h4b);")
        tb = tb.replace("        if(case_id==50)begin\n",
                        "        fw_status(32'h4b);\n"
                        "        if(case_id==51)begin\n"
                        "            secure_cmd(2,16'hbeef,0);fw_status(32'h42);\n"
                        "            denied_descriptor();secure_cmd(1,16'hbeef,3);fw_status(32'h42);\n"
                        "            $display(\"M085_FW_PREPUBLICATION_REVOKE_PASS\");$finish;\n"
                        "        end\n"
                        "        if(case_id==52)begin\n"
                        "            write_axil(12'h010,32'h7fef0000);fw_status(32'h6b);\n"
                        "            secure_cmd(2,16'hbeef,0);fw_status(32'h62);\n"
                        "            denied_descriptor();secure_cmd(1,16'hbeef,3);fw_status(32'h62);\n"
                        "            $display(\"M085_FW_POSTPUBLICATION_RETAIN_PASS\");$finish;\n"
                        "        end\n"
                        "        if(case_id==50)begin\n")
        tb = tb.replace("            write_axil(12'h010,32'h7fef0000);\n            @(negedge clk);resetn=0;",
                        "            write_axil(12'h010,32'h7fef0000);fw_status(32'h6b);\n"
                        "            @(negedge clk);resetn=0;")
        tb = tb.replace("            if(authority_live || initial_ack || !authority_fault || !authority_consumed)",
                        "            fw_status(32'h66);\n"
                        "            if(authority_live || initial_ack || !authority_fault || !authority_consumed)")
        tb = tb.replace("        grant_dma_lease();\n        if(initial_ack",
                        "        grant_dma_lease();fw_status(32'h73);\n        if(initial_ack")
        self.assertIn("M085_FW_PREPUBLICATION_REVOKE_PASS",tb)
        self.assertIn("m08_m085_hpm_control_candidate #(", tb)
        self.assertIn(".ENABLE_NORMAL_MASTER(ENABLE)", tb)

        self.assertIn("M085_AUTHORIZED_ROUTE_FULL_PASS", tb)
        if direct:
            tb = tb.replace("m08_m085_hpm_control_candidate #(",
                            "m08_m085_direct_pspl_candidate #(")
            start = tb.index("        // In this synthetic fixture only")
            end = tb.index("        .s_axi_awid(16'h1111)", start)
            tb = tb[:start] + tb[end:]
            tb = tb.replace("dut.accel.", "dut.core.accel.")
            for name in ("awid", "arid", "bid", "rid"):
                tb = tb.replace("[0:0] m_axi_"+name, "[5:0] m_axi_"+name)
            tb = tb.replace("m_axi_rid=1'b0;", "m_axi_rid=case_id==53 ? 6'h20 : 6'h00;")
            tb = tb.replace("m_axi_bid=1'b0;", "m_axi_bid=case_id==54 ? 6'h10 : 6'h00;")
            tb = tb.replace("        if(case_id>=20)begin", r"""
        if(case_id==53 || case_id==54)begin
            start_page_request(0,6,0);
            if(case_id==54)begin
                wait_bank_transfer(0,6);
                start_neural_dispatch(6);
                start_page_request(1,6,0);
            end
            for(i=0;i<4000 && !authority_fault;i=i+1)begin @(posedge clk);#1;end
            repeat(3)begin @(posedge clk);#1;end
            if(!authority_fault || authority_live || !hp_fault ||
               !source_observer_fault || initial_ack || lease_sealed ||
               work_completed_commands!==(case_id==53?0:2))
                $fatal(1,"upper HP0 response ID bits escaped rejection case=%0d",case_id);
            $display("M085_DIRECT_HP0_UPPER_ID_FAULT_PASS case=%0d",case_id);$finish;
        end
        if(case_id>=20)begin""")
            self.assertIn("6'h20", tb)
            self.assertIn("6'h10", tb)
            self.assertIn("M085_DIRECT_HP0_UPPER_ID_FAULT_PASS", tb)
        route_sources=[]
        if route:
            start=tb.index("m08_m085_direct_pspl_candidate #(")
            end=tb.index(") dut(",start)+len(") dut(")
            tb=tb[:start]+"m08_m085_native_pspl_route_top dut("+tb[end:]
            tb=tb.replace(".resetn(resetn)",".operational_ok(resetn)")
            tb=tb.replace("dut.core.accel.","dut.core.core.accel.")
            for old,new in (("16'hbeef","16'h0081"),("16'hbeee","16'h0041"),
                            ("16'hcafe","16'h00bf"),("16'hcaff","16'h00c0")):
                tb=tb.replace(old,new)
            route_sources=[RTL/"m08_m085_native_pspl_route_top.v"]
            if explicit:
                tb=tb.replace("m08_m085_native_pspl_route_top dut(",
                    "m08_m085_native_pspl_route_top #(.EXPLICIT_STARTUP_QUALIFY(1)) dut(")
                tb=tb.replace(".operational_ok(resetn)",
                    ".operational_ok(qualified_resetn),.startup_ready(startup_ready),.startup_qualify(startup_qualify)")
                tb=tb.replace("    reg secure_mode=0;",r"""
    wire qualified_resetn,startup_ready,startup_qualify;
    m08_m085_ps_reset_observe #(.EXPLICIT_STARTUP_QUALIFY(1)) observer(
        .clk(clk),.retention_resetn(retention_resetn),.ps_resetn(resetn),
        .operational_resetn(qualified_resetn),.seen(),.fault(),
        .startup_ready(startup_ready),.startup_qualify(startup_qualify));
    reg [39:0] secure_addr=40'h00a4001000;
    reg secure_mode=0;""")
                tb=tb.replace("secure_mode ? 40'h00a4001000 :", "secure_mode ? secure_addr :")
                anchor="        secure_cmd(1,16'h0081,0);"
                self.assertEqual(tb.count(anchor),1)
                tb=tb.replace(anchor,r"""
        secure_cmd(1,16'h0081,3);denied_descriptor();
        // Expected FSBL reset pulse while unqualified, then separate secure qualifier.
        @(negedge clk);resetn=0;repeat(100)@(negedge clk);
        resetn=1;repeat(8)@(negedge clk);
        secure_addr=40'h00a40010e0;secure_cmd(32'h4d085101,16'h0081,0);
        secure_addr=40'h00a4001000;repeat(8)@(negedge clk);
        if(!qualified_resetn || authority_live || authority_consumed || authority_fault || initial_ack)
            $fatal(1,"qualification improperly armed/faulted");
        denied_descriptor();
        $display("M085_EXPLICIT_QUALIFICATION_BEFORE_ORACLE_PASS");
        secure_cmd(1,16'h0081,0);""")
                route_sources.append(RTL/"m08_m085_ps_reset_observe.v")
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
                                       (50, "M085_AUTHORIZED_PREGRANT_RESET_PASS"),
                                       (51, "M085_FW_PREPUBLICATION_REVOKE_PASS"),
                                       (52, "M085_FW_POSTPUBLICATION_RETAIN_PASS")])):
                if route and not enable:
                    continue
                if explicit:
                    cases=[(0,"M085_AUTHORIZED_ROUTE_FULL_PASS")]
                if direct and enable and not explicit:
                    cases += [(53, "M085_DIRECT_HP0_UPPER_ID_FAULT_PASS case=53"),
                              (54, "M085_DIRECT_HP0_UPPER_ID_FAULT_PASS case=54")]
                run(["iverilog", "-g2012", "-s", "tb_m08_m085_fixed_managed_neural",
                     f"-Ptb_m08_m085_fixed_managed_neural.ENABLE={enable}", "-o", exe,
                     *SOURCES, AUTH, BRIDGE, HPM, DIRECT, *route_sources, path])
                for case, marker in cases:
                    with self.subTest(enable=enable, case=case):
                        result = run(["vvp", exe, f"+CASE={case}", *plus], timeout=120)
                        self.assertIn(marker, result)
                        if enable and case == 0:
                            self.assertIn(previous.PASS, result)
                            if explicit:self.assertIn("M085_EXPLICIT_QUALIFICATION_BEFORE_ORACLE_PASS",result)
