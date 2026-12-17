`timescale 1ns/1ps
// Directed real CSR endpoint tests; fault inputs are synthetic, not PS evidence.
module tb_m08_option_b_status #(parameter integer HIDDEN=32);
    reg clk=0;always #5 clk=~clk;
    reg retention_resetn=0,authority_live=0,engine_fault=0;
    reg engine_ready=0,engine_result=0,load_ready=0,trace_valid=0;
    reg [31:0] result_frame=1,completed_read_bursts=0,completed_axi_bytes=0;
    reg [49:0] result_counts=0;
    reg [3:0] prediction=0;
    reg [HIDDEN-1:0] dropped_hidden=0;
    reg [4:0] trace_tick=0;
    reg trace_layer=0;
    reg [9:0] trace_dest=0;
    reg [15:0] trace_mask=0;
    reg [2047:0] trace_data=0;
    wire frame_valid,frame_trace,load_valid,trace_ready,result_ready,stop,fault;
    wire [31:0] frame_id;
    wire [4:0] load_index;
    wire [895:0] load_data;
    reg [11:0] s_axi_awaddr=0,s_axi_araddr=0;
    reg [2:0] s_axi_awprot=3'b011,s_axi_arprot=3'b011;
    reg s_axi_awvalid=0,s_axi_wvalid=0,s_axi_arvalid=0;
    wire s_axi_awready,s_axi_wready,s_axi_arready;
    reg [31:0] s_axi_wdata=0;
    reg [3:0] s_axi_wstrb=4'hf;
    wire [1:0] s_axi_bresp,s_axi_rresp;
    wire s_axi_bvalid,s_axi_rvalid;
    reg s_axi_bready=0,s_axi_rready=0;
    wire [31:0] s_axi_rdata;
    integer cases=0;
    m08_option_b_frame_control #(.HIDDEN(HIDDEN)) dut(.*);
    task step;begin @(posedge clk);#1;@(negedge clk);end endtask
    task cold;begin
        retention_resetn=0;authority_live=0;engine_fault=0;
        engine_ready=0;engine_result=0;trace_valid=0;load_ready=0;
        s_axi_awvalid=0;s_axi_wvalid=0;s_axi_arvalid=0;
        s_axi_bready=0;s_axi_rready=0;s_axi_arprot=3'b011;
        step;retention_resetn=1;authority_live=1;#1;
        if(!s_axi_arready||s_axi_rvalid||dut.status_pending)$fatal(1,"cold");
    end endtask
    task capture(input [2:0] prot);begin
        s_axi_araddr=12'h010;s_axi_arprot=prot;s_axi_arvalid=1;#1;
        if(!s_axi_arready)$fatal(1,"status admission");
        step;s_axi_arvalid=0;#1;
        if(s_axi_rvalid||s_axi_arready||!dut.status_pending)
            $fatal(1,"capture stage");
    end endtask
    task check_response(input [1:0] resp,input [31:0] data);begin
        if(!s_axi_rvalid||s_axi_arready||dut.status_pending||
           s_axi_rresp!==resp||s_axi_rdata!==data||trace_ready)
            $fatal(1,"status response got %h/%b want %h/%b",s_axi_rdata,s_axi_rresp,data,resp);
    end endtask
    task retire(input [1:0] resp,input [31:0] data);begin
        check_response(resp,data);
        repeat(3)begin step;check_response(resp,data);end
        s_axi_rready=1;step;s_axi_rready=0;#1;
        if(s_axi_rvalid||!s_axi_arready||trace_ready)$fatal(1,"retirement");
        cases=cases+1;
    end endtask
    initial begin
        // AR-edge snapshot must survive changed ready and a second address.
        cold();engine_ready=1;capture(3'b011);
        engine_ready=0;engine_result=1;s_axi_araddr=12'h000;s_axi_arvalid=1;
        step;s_axi_arvalid=0;retire(0,1);
        // Result and trace status are captured together.
        cold();engine_result=1;trace_valid=1;capture(3'b011);
        engine_result=0;trace_valid=0;step;retire(0,18);
        // Denied capture cannot be rescued by later authority.
        cold();authority_live=0;engine_ready=1;capture(3'b011);
        authority_live=1;step;retire(3,0);
        // New engine fault or authority loss before publication.
        cold();engine_ready=1;capture(3'b011);engine_fault=1;
        step;retire(3,0);
        cold();engine_ready=1;capture(3'b011);authority_live=0;
        step;retire(3,0);
        // Wrong access protection.
        cold();engine_ready=1;capture(3'b001);step;retire(3,0);
        // A committed STOP concurrent with capture wins before RVALID.
        cold();engine_ready=1;s_axi_awaddr=12'h028;s_axi_wdata=32'h53544f50;
        s_axi_awvalid=1;s_axi_wvalid=1;step;s_axi_awvalid=0;s_axi_wvalid=0;
        capture(3'b011);
        if(!stop||!s_axi_bvalid||s_axi_bresp!=0)$fatal(1,"STOP commit");
        step;retire(3,0);
        // Already offered response must stay stable, even if live drops;
        // the enclosing HPM bridge independently denies at its capture.
        cold();engine_ready=1;capture(3'b011);step;check_response(0,1);
        engine_fault=1;authority_live=0;retire(0,1);
        if(cases!=8)$fatal(1,"coverage");
        $display("M08_OPTION_B_STATUS_SNAPSHOT_PASS hidden=%0d cases=%0d",HIDDEN,cases);
        $finish;
    end
    initial begin #100000;$fatal(1,"timeout");end
endmodule
