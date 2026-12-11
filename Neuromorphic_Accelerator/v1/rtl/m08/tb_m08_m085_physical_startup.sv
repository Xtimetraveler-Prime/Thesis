`timescale 1ns/1ps
// Actual active native top, same POR + PS reset observer wiring as the
// console BD. PS hard-block pins are stimulated, not a silicon waveform.
module tb_m08_m085_physical_startup #(parameter integer EXPLICIT=0);
    reg clk=0, clock_run=1, ps_resetn=0;
    always #5 if(clock_run) clk=~clk;
    wire retention_resetn,operational_resetn,seen,reset_fault,startup_ready,startup_qualify;
    m08_d3c_fabric_por por(.clk(clk),.aresetn(retention_resetn));
    m08_m085_ps_reset_observe #(.EXPLICIT_STARTUP_QUALIFY(EXPLICIT)) observer(
        .clk(clk),.retention_resetn(retention_resetn),.ps_resetn(ps_resetn),
        .operational_resetn(operational_resetn),.seen(seen),.fault(reset_fault),
        .startup_ready(startup_ready),.startup_qualify(startup_qualify));
    reg hp_bvalid=0,hp_rvalid=0;
    reg [39:0] araddr=40'h00a4001010;
    reg [15:0] aruser=16'h0081;
    reg [2:0] arprot=3'b001;
    reg arvalid=0,rready=0;
    wire arready,rvalid,rlast;
    wire [15:0] rid;
    wire [127:0] rdata;
    wire [1:0] rresp;
    wire awvalid,wvalid,ddr_arvalid,authority_live,authority_consumed,authority_fault;
    wire publication_seen,generation_seen;
    wire [31:0] active_generation;
    wire hp_fault,source_observer_fault;
    wire [159:0] hp_counts,source_observer_counts;
    reg [39:0] awaddr=40'h00a40010e0;
    reg [15:0] awuser=16'h0081,wstrb=16'h000f;
    reg [2:0] awprot=3'b001;
    reg [127:0] wdata=0;
    reg sawvalid=0,swvalid=0,sbready=0;
    wire sawready,swready,sbvalid;
    wire [15:0] sbid;
    wire [1:0] sbresp;
    m08_m085_native_pspl_route_top #(.EXPLICIT_STARTUP_QUALIFY(EXPLICIT)) dut(
        .clk(clk),.retention_resetn(retention_resetn),.operational_ok(operational_resetn),
        .startup_ready(startup_ready),.startup_qualify(startup_qualify),
        .m_axi_awvalid(awvalid),.m_axi_awready(1'b1),
        .m_axi_wvalid(wvalid),.m_axi_wready(1'b1),
        .m_axi_bid(6'd0),.m_axi_bresp(2'd0),.m_axi_bvalid(hp_bvalid),
        .m_axi_arvalid(ddr_arvalid),.m_axi_arready(1'b1),
        .m_axi_rid(6'd0),.m_axi_rdata(128'd0),.m_axi_rresp(2'd0),
        .m_axi_rlast(1'b1),.m_axi_rvalid(hp_rvalid),
        .authority_live(authority_live),.authority_consumed(authority_consumed),
        .authority_fault(authority_fault),.publication_seen(publication_seen),
        .generation_seen(generation_seen),.active_generation(active_generation),
        .hp_fault(hp_fault),.source_observer_fault(source_observer_fault),
        .hp_counts(hp_counts),.source_observer_counts(source_observer_counts),

        .s_axi_awid(16'h5678),.s_axi_awaddr(awaddr),.s_axi_awuser(awuser),
        .s_axi_awprot(awprot),.s_axi_awcache(4'd0),.s_axi_awqos(4'd0),
        .s_axi_awlen(8'd0),.s_axi_awsize(3'd2),.s_axi_awburst(2'd1),
        .s_axi_awlock(1'b0),.s_axi_awvalid(sawvalid),.s_axi_awready(sawready),
        .s_axi_wdata(wdata),.s_axi_wstrb(wstrb),.s_axi_wlast(1'b1),
        .s_axi_wvalid(swvalid),.s_axi_wready(swready),.s_axi_bready(sbready),
        .s_axi_bvalid(sbvalid),.s_axi_bid(sbid),.s_axi_bresp(sbresp),
        .s_axi_arid(16'h1234),.s_axi_araddr(araddr),.s_axi_aruser(aruser),
        .s_axi_arprot(arprot),.s_axi_arcache(4'd0),.s_axi_arqos(4'd0),
        .s_axi_arlen(8'd0),.s_axi_arsize(3'd2),.s_axi_arburst(2'd1),
        .s_axi_arlock(1'b0),.s_axi_arvalid(arvalid),.s_axi_arready(arready),
        .s_axi_rid(rid),.s_axi_rdata(rdata),.s_axi_rresp(rresp),
        .s_axi_rlast(rlast),.s_axi_rvalid(rvalid),.s_axi_rready(rready));
    task read_word;
        input [39:0] addr;
        input [1:0] response;
        output reg [31:0] word;
        begin
            @(negedge clk);araddr=addr;arvalid=1;
            #1;if(arready!==1'b1)$fatal(1,"HPM AR not accepted");
            @(negedge clk);arvalid=0;
            repeat(2)@(negedge clk);
            if(rvalid!==1'b1 || rlast!==1'b1 || rid!==16'h1234 ||
               rresp!==response || rdata[127:32]!==96'd0)
                $fatal(1,"HPM R mismatch resp=%h data=%h",rresp,rdata);
            word=rdata[31:0];
            rready=1;@(negedge clk);rready=0;
        end
    endtask
    task address_word;
        input [39:0] addr;
        begin
            @(negedge clk);awaddr=addr;sawvalid=1;
            #1;if(sawready!==1'b1)$fatal(1,"HPM AW not accepted");
            @(negedge clk);sawvalid=0;
        end
    endtask
    task data_word;
        input [31:0] value;
        input [1:0] response;
        begin
            @(negedge clk);wdata={96'd0,value};swvalid=1;
            #1;if(swready!==1'b1)$fatal(1,"HPM W not accepted");
            @(negedge clk);swvalid=0;
            repeat(2)@(negedge clk);
            if(sbvalid!==1'b1 || sbid!==16'h5678 || sbresp!==response)
                $fatal(1,"HPM B mismatch resp=%h expected=%h",sbresp,response);
            sbready=1;@(negedge clk);sbready=0;
        end
    endtask
    task write_word;
        input [39:0] addr;
        input [31:0] value;
        input [1:0] response;
        begin address_word(addr);data_word(value,response);end
    endtask
    task qualify;
        begin
            write_word(40'h00a40010e0,32'h4d085101,0);
            repeat(8)@(negedge clk);
            if(!operational_resetn || !seen || reset_fault)$fatal(1,"qualify failed");
            read_word(40'h00a40010e0,0,again);
            if(again!==32'h4d090003)$fatal(1,"qualified gate mismatch %h",again);
        end
    endtask
    integer scenario=0;
    reg [31:0] status,diag,again;
    reg [12:0] must_have;
    reg expect_fault;
    always @(posedge clk) if(retention_resetn) begin
        if(awvalid!==1'b0 || wvalid!==1'b0 || ddr_arvalid!==1'b0 ||
           authority_live!==1'b0 || publication_seen!==1'b0)
            $fatal(1,"unarmed startup exposed DDR or descriptor");
    end
    initial begin
        if(!$value$plusargs("CASE=%d",scenario))$fatal(1,"CASE required");
        ps_resetn=(scenario!=1 && scenario!=3 && scenario!=4);
        if(scenario==7)begin
            clock_run=0;#5000;
            if(retention_resetn!==0 || arready!==0)$fatal(1,"POR released without clock");
            clock_run=1;
        end
        repeat(255)@(negedge clk);
        if(retention_resetn!==0)$fatal(1,"POR released early");
        @(negedge clk);
        if(retention_resetn!==1)$fatal(1,"POR did not release on edge 256");
        repeat(8)@(negedge clk);
        expect_fault=0;must_have=0;
        if(EXPLICIT)begin
            if(operational_resetn || seen || reset_fault)$fatal(1,"prequal operational exposure");
            read_word(40'h00a40010f0,0,diag);
            if(diag!==32'h4d080000)$fatal(1,"prequal diag=%h",diag);
        end
        case(scenario)
        0,7: begin end
        1: begin
            if(operational_resetn!==0 || seen!==0)$fatal(1,"initial low not held");
            read_word(40'h00a40010f0,0,diag);
            if(diag!==32'h4d080000)$fatal(1,"unqualified startup looks ready");
            ps_resetn=1;repeat(8)@(negedge clk);
        end
        2: begin
            // Generated FSBL final GPIO pulse after configuration/POR;
            // 1 us low at nominal 100 MHz. Staging duration is compressed.
            if(!operational_resetn || !seen)$fatal(1,"first high not observed");
            ps_resetn=0;repeat(100)@(negedge clk);
            ps_resetn=1;repeat(8)@(negedge clk);
            expect_fault=1;must_have=13'h408;
            if(!reset_fault || operational_resetn)$fatal(1,"reset loss escaped");
        end
        3,4: begin
            // Physical cut inputs only; orphan response precedes PS release.
            if(scenario==3)hp_bvalid=1;else hp_rvalid=1;
            repeat(2)@(negedge clk);hp_bvalid=0;hp_rvalid=0;
            ps_resetn=1;repeat(8)@(negedge clk);
            expect_fault=1;must_have=13'h070;
            if(!hp_fault || !source_observer_fault)$fatal(1,"orphan not retained at both cuts");
        end
        5: begin
            // Explicit fault injection, not a physical PS waveform:
            // an otherwise quiet source cut with pre-generation count debt.
            force dut.core.core.authority.source_counts=160'd1;
            repeat(2)@(negedge clk);
            release dut.core.core.authority.source_counts;
            expect_fault=1;must_have=13'h090;
        end
        6: begin
            force dut.core.core.authority.active_generation=32'd2;
            repeat(2)@(negedge clk);
            release dut.core.core.authority.active_generation;
            expect_fault=1;must_have=13'h804;
        end
        8: begin
            // Clock stops after first high; asynchronous synchronizer
            // catches the low while clock is stopped in this ideal RTL.
            clock_run=0;#10;ps_resetn=0;#100;ps_resetn=1;#10;
            if(retention_resetn!==1)$fatal(1,"retention lost on clock stop");
            clock_run=1;repeat(8)@(negedge clk);
            expect_fault=1;must_have=13'h408;
        end
        9: begin
            // Physical failure waveform: high before vendor reset, low pulse,
            // final high, then the explicit secure post-handoff command.
            if(!EXPLICIT)$fatal(1,"explicit case");
            read_word(40'h00a40010e0,0,again);
            if(again!==32'h4d090001)$fatal(1,"prequal gate=%h",again);
            write_word(40'h00a4001000,1,3); // no ARM before qualification
            awuser=16'h0041;write_word(40'h00a40010e0,32'h4d085101,3);awuser=16'h0081;
            awprot=3'b011;write_word(40'h00a40010e0,32'h4d085101,3);awprot=3'b001;
            wstrb=16'h0007;write_word(40'h00a40010e0,32'h4d085101,3);wstrb=16'h000f;
            write_word(40'h00a40010e0,1,3);
            aruser=16'h0041;read_word(40'h00a40010e0,3,again);aruser=16'h0081;
            arprot=3'b011;read_word(40'h00a40010e0,3,again);arprot=3'b001;
            ps_resetn=0;repeat(100)@(negedge clk);
            read_word(40'h00a40010e0,0,again);
            if(again!==32'h4d090000)$fatal(1,"raw low gate=%h",again);
            write_word(40'h00a40010e0,32'h4d085101,3);
            ps_resetn=1;repeat(8)@(negedge clk);
            if(operational_resetn || seen || reset_fault || authority_fault)$fatal(1,"initial pulse qualified/faulted");
            qualify();
            write_word(40'h00a40010e0,32'h4d085101,3); // no replay
        end
        10: begin
            qualify();
            ps_resetn=0;repeat(100)@(negedge clk);ps_resetn=1;repeat(8)@(negedge clk);
            expect_fault=1;must_have=13'h408;
            write_word(40'h00a40010e0,32'h4d085101,3);
            if(!reset_fault || operational_resetn)$fatal(1,"postqual loss escaped");
        end
        11: begin
            hp_bvalid=1;repeat(2)@(negedge clk);hp_bvalid=0;repeat(4)@(negedge clk);
            write_word(40'h00a40010e0,32'h4d085101,3);
            expect_fault=1;must_have=13'h070;
        end
        12: begin
            address_word(40'h00a40010e0);
            ps_resetn=0;repeat(8)@(negedge clk);ps_resetn=1;repeat(8)@(negedge clk);
            data_word(32'h4d085101,3); // stale AW across raw loss
            if(operational_resetn || seen)$fatal(1,"stale qualifier committed");
            qualify();
        end
        13: begin
            force dut.core.core.authority.source_counts=160'd1;
            repeat(2)@(negedge clk);
            release dut.core.core.authority.source_counts;
            write_word(40'h00a40010e0,32'h4d085101,3);
            expect_fault=1;must_have=13'h090;
        end
        14: begin
            qualify();
            clock_run=0;#10;ps_resetn=0;#100;ps_resetn=1;#10;
            clock_run=1;repeat(8)@(negedge clk);
            expect_fault=1;must_have=13'h408;
        end
        default:$fatal(1,"unknown scenario");
        endcase
        repeat(8)@(negedge clk);
        read_word(40'h00a4001010,0,status);
        read_word(40'h00a40010f0,0,diag);
        if(expect_fault)begin
            if(status!==32'h46 || !authority_fault || !authority_consumed ||
               diag[31:16]!==16'h4d08 || diag[13]!==1'b1 ||
               (diag[12:0]&must_have)!==must_have)
                $fatal(1,"wrong first cause case=%0d status=%h diag=%h mask=%h",
                       scenario,status,diag,must_have);
            // Later independent activity cannot replace first-edge causes.
            hp_bvalid=1;repeat(2)@(negedge clk);hp_bvalid=0;
            repeat(4)@(negedge clk);
            read_word(40'h00a40010f0,0,again);
            if(again[13:0]!==diag[13:0])$fatal(1,"first cause overwritten");
            read_word(40'h00a4001010,0,again);
            if(again!==32'h46)$fatal(1,"fault cleared by observation");
        end else if(status!==32'h40 || diag!==32'h4d08c000 ||
                    authority_fault || authority_consumed ||
                    generation_seen || active_generation!=0)
            $fatal(1,"cold idle mismatch status=%h diag=%h",status,diag);
        // The same narrow secure filter guards the diagnostic read.
        aruser=16'h0041;read_word(40'h00a40010f0,3,again);
        if(again!==0)$fatal(1,"wrong MID diagnostic leak");
        aruser=16'h0081;arprot=3'b011;read_word(40'h00a40010f0,3,again);
        if(again!==0)$fatal(1,"normal-world diagnostic leak");
        $display("M085_PHYSICAL_STARTUP_PASS case=%0d status=%h diag=%h",scenario,status,diag);
        $finish;
    end
    initial begin #100000;$fatal(1,"startup watchdog");end
endmodule
