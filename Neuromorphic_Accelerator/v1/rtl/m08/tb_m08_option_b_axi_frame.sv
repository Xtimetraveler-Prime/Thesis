`timescale 1ns/1ps
module tb_m08_option_b_axi_frame;
    localparam integer BURST=1;
    parameter integer HIDDEN=32;
    localparam integer HG=(HIDDEN+15)/16,GROUPS=HG+1;
    localparam integer OUT_IMAGE=((64+784*HG*16+255)/256)*256;
    localparam integer MEM_WORDS=((OUT_IMAGE+64+16*HIDDEN+255)/256)*16;
    reg clk=0;always #5 clk=~clk;
    reg cold_resetn=0,fault_in=0,frame_valid=0,frame_trace=0,load_valid=0;
    reg [31:0] frame_id=0,load_frame=0;
    reg [4:0] load_index=0;
    reg [895:0] load_data=0;
    reg req_ready=0,rsp_valid=0,rsp_error=0,trace_ready=0,frame_result_ready=0;
    reg [127:0] rsp_data=0;
    reg rsp_last=0;
    wire [4:0] req_beats;
    integer beats_left=0,read_index=0,delay_left=0,backing_beats=0;
    wire frame_ready,load_ready,req_valid,rsp_ready,trace_valid,trace_layer,trace_last;
    wire [19:0] req_offset;
    wire [4:0] trace_tick;
    wire [9:0] trace_dest;
    wire [15:0] trace_mask;
    wire [2047:0] trace_data;
    wire frame_result_valid,fault,busy,debt;
    wire [31:0] result_frame;
    wire [49:0] result_counts;
    wire [3:0] prediction;
    wire [HIDDEN-1:0] dropped_hidden;
    reg [127:0] memory[0:MEM_WORDS-1];
    reg [783:0] events[0:25];
    reg [2047:0] expected[0:26*GROUPS-1];
    reg [53:0] final_expected[0:0];
    reg [HIDDEN-1:0] dropped_expected[0:0];
    string mempath,eventpath,exppath,finalpath,droppath;
    integer i,cycles=0,checks=0,groups=0,fault_cases=0,requests=0,first_requests;
    reg pending=0,r_stalled=0;
    reg [127:0] pending_data=0;
    reg accepted_req,accepted_rsp,accepted_trace;
    wire logical_accept;
    integer logical_requests=0,first_logical;
    wire [48:0] araddr;
    wire [7:0] arlen;
    wire [5:0] arid;
    wire [2:0] arsize,arprot;
    wire [1:0] arburst;
    wire arlock,aruser;
    wire [3:0] arcache,arqos;
    assign req_offset=araddr-49'h7fe00000;
    assign req_beats=arlen+1;
    m08_option_b_axi_frame #(.HIDDEN(HIDDEN),.ENABLE(1)) dut(
        .clk(clk),.cold_resetn(cold_resetn),.fault_in(fault_in),.permit(1'b1),
        .frame_valid(frame_valid),.frame_id(frame_id),.frame_trace(frame_trace),.frame_ready(frame_ready),
        .load_valid(load_valid),.load_frame(load_frame),.load_index(load_index),.load_data(load_data),.load_ready(load_ready),
        .m_axi_arid(arid),.m_axi_araddr(araddr),.m_axi_arlen(arlen),.m_axi_arsize(arsize),.m_axi_arburst(arburst),
        .m_axi_arlock(arlock),.m_axi_arcache(arcache),.m_axi_arprot(arprot),.m_axi_arqos(arqos),.m_axi_aruser(aruser),
        .m_axi_arvalid(req_valid),.m_axi_arready(req_ready),.m_axi_rid(6'd0),.m_axi_rdata(rsp_data),
        .m_axi_rresp({rsp_error,1'b0}),.m_axi_rlast(rsp_last),.m_axi_rvalid(rsp_valid),.m_axi_rready(rsp_ready),
        .trace_valid(trace_valid),.trace_ready(trace_ready),.trace_tick(trace_tick),.trace_layer(trace_layer),
        .trace_dest(trace_dest),.trace_mask(trace_mask),.trace_data(trace_data),.trace_last(trace_last),
        .frame_result_valid(frame_result_valid),.frame_result_ready(frame_result_ready),.result_frame(result_frame),
        .result_counts(result_counts),.prediction(prediction),.dropped_hidden(dropped_hidden),
        .fault(fault),.busy(busy),.debt(debt),.logical_accept(logical_accept));
    task tick;begin @(posedge clk);@(negedge clk);end endtask
    task cold;
        begin
            cold_resetn=0;fault_in=0;frame_valid=0;load_valid=0;
            req_ready=0;rsp_valid=0;rsp_error=0;trace_ready=0;frame_result_ready=0;
            pending=0;r_stalled=0;beats_left=0;delay_left=0;rsp_last=0;tick();cold_resetn=1;#1;
            if(!frame_ready||fault||busy||debt||frame_result_valid)$fatal(1,"cold");
        end
    endtask
    task header;
        input integer id,mode;
        begin
            frame_id=id;frame_trace=mode;frame_valid=1;#1;
            if(!frame_ready)$fatal(1,"header");
            tick();frame_valid=0;#1;
        end
    endtask
    task load_row;
        input integer id,n;
        input [895:0] data;
        begin
            load_frame=id;load_index=n;load_data=data;load_valid=1;#1;
            if(!load_ready||req_valid||trace_valid||frame_result_valid)$fatal(1,"load");
            tick();load_valid=0;#1;
        end
    endtask
    task load_frame_rows;
        input integer id,mode,empty;
        integer n;
        begin
            header(id,mode);
            for(n=0;n<25;n=n+1)begin
                if(n%7==0)begin repeat(2)tick();#1;if(req_valid||frame_result_valid)$fatal(1,"partial launch");end
                load_row(id,n,empty?896'd0:{112'd0,events[n]});
            end
        end
    endtask
    task run_frame;
        input integer id,mode,empty;
        integer n,g,l,d,valid;
        reg [15:0] mask;
        begin
            n=0;requests=0;logical_requests=0;cycles=0;backing_beats=0;
            while(!frame_result_valid)begin
                req_ready=cycles%7!=0;
                // Offer independently of RREADY; retain RVALID/data/last while stalled.
                rsp_valid=pending && delay_left==0 && (r_stalled || cycles%5!=0);
                rsp_data=pending ? memory[read_index] : 128'd0;
                rsp_last=beats_left==1;
                trace_ready=mode && cycles%3!=0;
                #1;
                if(fault||frame_ready||load_ready)$fatal(1,"run");
                if(logical_accept)logical_requests=logical_requests+1;
                accepted_req=req_valid && req_ready;
                accepted_rsp=rsp_valid && rsp_ready;
                r_stalled=rsp_valid && !accepted_rsp;
                accepted_trace=trace_valid && trace_ready;
                if(accepted_req)begin
                    if(empty||pending||arid!=0||arsize!=4||arburst!=1||araddr!=49'h7fe00000+req_offset||req_offset%16||req_beats<1||req_beats>16||
                       req_offset/16+req_beats>MEM_WORDS||req_offset[11:0]+16*req_beats>4096)$fatal(1,"request");
                    read_index=req_offset/16;beats_left=req_beats;delay_left=8;
                    pending=1;requests=requests+1;
                end
                if(accepted_rsp)begin
                    backing_beats=backing_beats+1;read_index=read_index+1;beats_left=beats_left-1;
                    if(beats_left==0)pending=0;
                end
                if(pending && delay_left>0)delay_left=delay_left-1;
                if(!mode && (trace_valid||trace_data!==0))$fatal(1,"trace off leak");
                if(trace_valid)begin
                    g=n%GROUPS;l=g==HG;d=l?0:16*g;valid=l?10:HIDDEN-d;if(valid>16)valid=16;
                    mask=16'hffff>>(16-valid);
                    if(n>=26*GROUPS||trace_tick!=n/GROUPS||trace_layer!=l||trace_dest!=d||
                       trace_mask!==mask||trace_last!=l||trace_data!==expected[n])
                        $fatal(1,"trace n=%0d",n);
                    if(accepted_trace)begin n=n+1;groups=groups+1;checks=checks+valid;end
                end
                tick();cycles=cycles+1;
            end
            req_ready=0;rsp_valid=0;trace_ready=0;#1;
            if(pending||debt||fault||result_frame!=id||n!=(mode?26*GROUPS:0))$fatal(1,"final state");
            if({prediction,result_counts}!==(empty?54'd0:final_expected[0])||
               dropped_hidden!==(empty?{HIDDEN{1'b0}}:dropped_expected[0]))$fatal(1,"final values");
            if(requests>logical_requests || backing_beats!=logical_requests || (!BURST && requests!=logical_requests) ||
               (empty && logical_requests!=0))$fatal(1,"traffic accounting");
            $display("M08_OPTION_B_AXI_METRIC hidden=%0d burst=%0d frame=%0d logical=%0d backing=%0d beats=%0d cycles=%0d",HIDDEN,BURST,id,logical_requests,requests,backing_beats,cycles);
            repeat(3)tick();#1;
            if(!frame_result_valid||result_frame!=id||
               {prediction,result_counts}!==(empty?54'd0:final_expected[0]))$fatal(1,"final hold");
            frame_result_ready=1;tick();frame_result_ready=0;#1;
            if(!frame_ready||busy||frame_result_valid)$fatal(1,"retire");
        end
    endtask
    task terminal;
        begin
            repeat(2)tick();#1;
            if(!fault||frame_ready||load_ready||trace_valid||frame_result_valid||
                req_valid||rsp_ready||debt||busy)$fatal(1,"terminal");
            fault_cases=fault_cases+1;
        end
    endtask
    initial begin
        if(!$value$plusargs("MEM=%s",mempath)||!$value$plusargs("EVENTS=%s",eventpath)||
           !$value$plusargs("EXP=%s",exppath)||!$value$plusargs("FINAL=%s",finalpath)||
           !$value$plusargs("DROP=%s",droppath))$fatal(1,"fixture");
        $readmemh(mempath,memory);$readmemh(eventpath,events);$readmemh(exppath,expected);
        $readmemh(finalpath,final_expected);$readmemh(droppath,dropped_expected);
        cold();load_frame_rows(1,1,0);run_frame(1,1,0);first_requests=requests;first_logical=logical_requests;
        load_frame_rows(2,0,0);run_frame(2,0,0);
        if(logical_requests!=first_logical||(!BURST && requests!=first_requests))
            $fatal(1,"trace mode changed logical reads");
        if(requests!=first_requests)$fatal(1,"trace mode changed burst count");
        load_frame_rows(3,0,1);run_frame(3,0,1);
        frame_id=3;frame_valid=1;#1;if(frame_ready)$fatal(1,"repeated epoch");
        tick();frame_valid=0;terminal();
        cold();frame_id=0;frame_valid=1;#1;if(frame_ready)$fatal(1,"zero epoch");
        tick();frame_valid=0;terminal();
        cold();header(1,1);load_frame=2;load_index=0;load_data=0;load_valid=1;
        #1;if(load_ready)$fatal(1,"wrong load epoch");tick();load_valid=0;terminal();
        cold();header(1,1);load_frame=1;load_index=1;load_data=0;load_valid=1;
        #1;if(load_ready)$fatal(1,"wrong load index");tick();load_valid=0;terminal();
        cold();header(1,1);load_row(1,0,0);load_frame=1;load_index=0;load_data=0;load_valid=1;
        #1;if(load_ready)$fatal(1,"duplicate row");tick();load_valid=0;terminal();
        cold();header(1,1);load_frame=1;load_index=0;load_data=0;load_data[784]=1;load_valid=1;
        #1;if(load_ready)$fatal(1,"padding");tick();load_valid=0;terminal();
        cold();header(1,1);load_row(1,0,0);fault_in=1;tick();fault_in=0;terminal();
        cold();header(1,0);for(i=0;i<25;i=i+1)load_row(1,i,i==0?896'd1:896'd0);
        while(!req_valid)begin tick();#1;if(fault)$fatal(1,"missing request");end
        req_ready=1;tick();req_ready=0;#1;
        fault_in=1;tick();fault_in=0;#1;
        if(!fault||!rsp_ready||!debt||frame_result_valid)$fatal(1,"lost debt");
        beats_left=req_beats;
        while(beats_left>0)begin
            while(!rsp_ready)begin rsp_valid=0;tick();#1;end
            rsp_last=beats_left==1;rsp_valid=1;tick();rsp_valid=0;#1;beats_left=beats_left-1;
        end
        rsp_valid=0;rsp_last=0;repeat(6)tick();terminal();
        if(checks!=26*(HIDDEN+10)||groups!=26*GROUPS||fault_cases!=8)$fatal(1,"coverage");
        $display("M08_OPTION_B_AXI_FRAME_PASS hidden=%0d burst=%0d frames=3 ticks=78 neurons=%0d fields=%0d fault_cases=%0d",
                 HIDDEN,BURST,checks,checks*6,fault_cases);
        $finish;
    end
    initial begin #500000000;$fatal(1,"timeout");end
endmodule
