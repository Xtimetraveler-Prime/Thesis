`timescale 1ns/1ps
module tb_m08_option_b_tick_engine;
    parameter integer HIDDEN=32;
    localparam integer HG=(HIDDEN+15)/16,GROUPS=HG+1;
    localparam integer OUT_IMAGE=((64+784*HG*16+255)/256)*256;
    localparam integer MEM_WORDS=((OUT_IMAGE+64+16*HIDDEN+255)/256)*16;
    reg clk=0;always #5 clk=~clk;
    reg cold_resetn=0,fault_in=0,frame_valid=0,tick_valid=0;
    reg [31:0] frame_id=0,tick_frame=0;
    reg [4:0] tick_id=0;
    reg [783:0] external_bitmap=0;
    reg req_ready=0,rsp_valid=0,rsp_error=0,trace_ready=0,frame_result_ready=0;
    reg [127:0] rsp_data=0;
    wire frame_ready,tick_ready,req_valid,rsp_ready,trace_valid,trace_layer,trace_last;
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
    integer ti,g,cycles=0,checks=0,groups=0,fault_cases=0,requests=0;
    reg pending=0;
    reg [127:0] pending_data=0;
    reg accepted_req,accepted_rsp,accepted_trace;
    m08_option_b_tick_engine #(.HIDDEN(HIDDEN)) dut(.*);
    reg [49:0] arg_counts=0;
    wire [3:0] arg_prediction;
    m08_option_b_first_argmax argmax_test(.counts(arg_counts),.prediction(arg_prediction));
    integer a,b,v,k,expected_class,best_count,arg_cases=0;
    task check_argmax;
        begin
            expected_class=0;best_count=0;
            for(k=0;k<10;k=k+1)
                if(arg_counts[5*k+:5]>best_count)begin
                    best_count=arg_counts[5*k+:5];expected_class=k;
                end
            #1;
            if(arg_prediction!==expected_class[3:0])$fatal(1,"first argmax");
            arg_cases=arg_cases+1;
        end
    endtask
    task tick;begin @(posedge clk);@(negedge clk);end endtask
    task cold;
        begin
            cold_resetn=0;fault_in=0;frame_valid=0;tick_valid=0;
            req_ready=0;rsp_valid=0;rsp_error=0;trace_ready=0;frame_result_ready=0;
            pending=0;tick();cold_resetn=1;#1;
            if(!frame_ready||fault||busy||debt||frame_result_valid)$fatal(1,"cold");
        end
    endtask
    task frame;
        input integer id;
        begin
            frame_id=id;frame_valid=1;#1;
            if(!frame_ready)$fatal(1,"frame refused");
            tick();frame_valid=0;#1;
            while(!tick_ready)begin tick();#1;if(fault)$fatal(1,"frame clear");end
        end
    endtask
    task begin_tick;
        input integer id,t;
        input [783:0] bitmap;
        begin
            tick_frame=id;tick_id=t;external_bitmap=bitmap;tick_valid=1;#1;
            if(!tick_ready)$fatal(1,"tick refused");
            tick();tick_valid=0;#1;
        end
    endtask
    task pump;
        input integer t,compare;
        integer n,d,l,valid;
        reg [15:0] mask;
        begin
            n=0;
            while(n<GROUPS)begin
                req_ready=(cycles%7!=0);
                rsp_valid=pending && cycles%5!=0;
                rsp_data=pending_data;
                trace_ready=(cycles%3!=0);
                #1;
                if(fault||frame_result_valid)$fatal(1,"premature fault/result");
                accepted_req=req_valid && req_ready;
                accepted_rsp=rsp_valid && rsp_ready;
                accepted_trace=trace_valid && trace_ready;
                if(accepted_req)begin
                    if(pending||req_offset%16||req_offset/16>=MEM_WORDS)$fatal(1,"request");
                    pending_data=memory[req_offset/16];
                    pending=1;requests=requests+1;
                end
                if(accepted_rsp)pending=0;
                if(trace_valid)begin
                    l=n==HG;d=l?0:16*n;valid=l?10:HIDDEN-d;if(valid>16)valid=16;
                    mask=16'hffff>>(16-valid);
                    if(trace_tick!=t||trace_layer!=l||trace_dest!=d||trace_mask!==mask||
                       trace_last!=l)$fatal(1,"trace metadata");
                    if(compare && trace_data!==expected[t*GROUPS+n])
                        $fatal(1,"trace data tick=%0d group=%0d",t,n);
                    if(accepted_trace)begin
                        n=n+1;
                        if(compare)begin groups=groups+1;checks=checks+valid;end
                    end
                end
                tick();cycles=cycles+1;
            end
            req_ready=0;rsp_valid=0;trace_ready=0;#1;
            if(pending||debt||fault)$fatal(1,"tick debt");
            if(t<25 && !tick_ready)$fatal(1,"tick barrier");
        end
    endtask
    task terminal;
        begin
            repeat(2)tick();#1;
            if(!fault||frame_ready||tick_ready||trace_valid||frame_result_valid||
                req_valid||rsp_ready||debt||busy)$fatal(1,"terminal");
            fault_cases=fault_cases+1;
        end
    endtask
    initial begin
        if(!$value$plusargs("MEM=%s",mempath)||!$value$plusargs("EVENTS=%s",eventpath)||
           !$value$plusargs("EXP=%s",exppath)||!$value$plusargs("FINAL=%s",finalpath)||
           !$value$plusargs("DROP=%s",droppath))$fatal(1,"fixture missing");
        $readmemh(mempath,memory);$readmemh(eventpath,events);$readmemh(exppath,expected);
        $readmemh(finalpath,final_expected);$readmemh(droppath,dropped_expected);
        // Check all tied class pairs and unique maxima over the full
        // five-bit range, including all-zero and all-equal vectors.
        for(v=0;v<32;v=v+1)begin
            arg_counts={10{v[4:0]}};check_argmax();
            for(a=0;a<10;a=a+1)begin
                arg_counts=0;arg_counts[5*a+:5]=v;check_argmax();
                for(b=a+1;b<10;b=b+1)begin
                    arg_counts=0;arg_counts[5*a+:5]=v;arg_counts[5*b+:5]=v;check_argmax();
                end
            end
        end
        if(arg_cases!=1792)$fatal(1,"argmax coverage");
        $display("M08_OPTION_B_FIRST_ARGMAX_PASS cases=%0d",arg_cases);
        cold();frame(1);
        for(ti=0;ti<26;ti=ti+1)begin begin_tick(1,ti,events[ti]);pump(ti,1);end
        if(!frame_result_valid||result_frame!=1||
           {prediction,result_counts}!==final_expected[0]||
           dropped_hidden!==dropped_expected[0])$fatal(1,"final result");
        repeat(3)tick();#1;
        if(!frame_result_valid||{prediction,result_counts}!==final_expected[0])$fatal(1,"final stall");
        frame_result_ready=1;tick();frame_result_ready=0;#1;
        if(!frame_ready||frame_result_valid)$fatal(1,"frame retire");
        // Second fresh frame without cold reset checks prior spike/count clear.
        frame(2);begin_tick(2,0,0);
        trace_ready=0;
        while(!trace_valid)begin tick();#1;if(req_valid||fault)$fatal(1,"fresh frame leaked events");end
        if(trace_data!==0)$fatal(1,"fresh counts");
        fault_in=1;#1;if(trace_valid)$fatal(1,"fault trace");
        tick();fault_in=0;terminal();
        cold();frame_id=0;frame_valid=1;#1;if(frame_ready)$fatal(1,"zero epoch");
        tick();frame_valid=0;terminal();
        cold();frame(1);tick_frame=2;tick_id=0;tick_valid=1;
        #1;if(tick_ready)$fatal(1,"wrong epoch");tick();tick_valid=0;terminal();
        cold();frame(1);tick_frame=1;tick_id=1;tick_valid=1;
        #1;if(tick_ready)$fatal(1,"wrong tick");tick();tick_valid=0;terminal();
        cold();frame(1);for(ti=0;ti<25;ti=ti+1)begin begin_tick(1,ti,0);pump(ti,0);end
        tick_frame=1;tick_id=25;external_bitmap=1;tick_valid=1;
        #1;if(tick_ready)$fatal(1,"nonempty drain");tick();tick_valid=0;terminal();
        cold();frame(1);begin_tick(1,0,1);
        while(!req_valid)begin tick();#1;if(fault)$fatal(1,"missing request");end
        req_ready=1;tick();req_ready=0;#1;
        fault_in=1;tick();fault_in=0;#1;
        if(!fault||!debt||!rsp_ready||trace_valid)$fatal(1,"retained debt");
        rsp_valid=1;tick();rsp_valid=0;terminal();
        // A completed empty frame is still provisional. Fault cancels
        // prediction/count publication before acknowledgement.
        cold();frame(1);
        for(ti=0;ti<26;ti=ti+1)begin begin_tick(1,ti,0);pump(ti,0);end
        if(!frame_result_valid||prediction!==0||result_counts!==0)$fatal(1,"empty final");
        fault_in=1;frame_result_ready=1;#1;
        if(frame_result_valid||prediction!==0||result_counts!==0)$fatal(1,"fault final publication");
        tick();fault_in=0;frame_result_ready=0;terminal();
        cold();rsp_valid=1;tick();rsp_valid=0;terminal();
        if(checks!=26*(HIDDEN+10)||groups!=26*GROUPS||fault_cases!=8)$fatal(1,"coverage");
        $display("M08_OPTION_B_CAUSAL_TICK_PASS hidden=%0d ticks=26 groups=%0d neurons=%0d fields=%0d fault_cases=%0d",
            HIDDEN,groups,checks,checks*6,fault_cases);
        $finish;
    end
    initial begin #100000000;$fatal(1,"timeout");end
endmodule
