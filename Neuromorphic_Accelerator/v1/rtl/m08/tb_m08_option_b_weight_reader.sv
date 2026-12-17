`timescale 1ns/1ps
module tb_m08_option_b_weight_reader;
    parameter integer HIDDEN=32;
    localparam integer STRIDE=((HIDDEN+15)/16)*16;
    localparam integer OUT_IMAGE=((64+784*STRIDE+255)/256)*256;
    reg clk=0;always #5 clk=~clk;
    reg cold_resetn=0,fault_in=0,row_valid=0,row_layer=0,req_ready=0;
    reg [9:0] row_axon=0;
    reg rsp_valid=0,rsp_error=0,out_ready=0;
    reg [127:0] rsp_data=0;
    wire row_ready,req_valid,rsp_ready,out_valid,out_last,fault,busy,debt;
    wire [19:0] req_offset;
    wire [127:0] out_data;
    wire [15:0] out_mask;
    wire [9:0] out_dest;
    integer layer,axon,k,beats=0,rows=0,cases=0;
    m08_option_b_weight_reader #(.HIDDEN(HIDDEN)) dut(.*);
    task tick;begin @(posedge clk);@(negedge clk);end endtask
    task cold;
        begin
            cold_resetn=0;fault_in=0;row_valid=0;req_ready=0;
            rsp_valid=0;rsp_error=0;out_ready=0;rsp_data=0;
            tick();cold_resetn=1;#1;
            if(!row_ready||fault||busy||debt)$fatal(1,"cold state");
        end
    endtask
    function [127:0] value;
        input integer l,a,b,d;
        integer i,n;
        begin
            value=0;
            for(i=0;i<16;i=i+1)
                if(16*b+i<d)begin
                    n=(a+3*(16*b+i)+11*l)%63-31;
                    value[8*i+:8]=n;
                end
        end
    endfunction
    task launch;
        input integer l,a;
        begin
            row_layer=l;row_axon=a;row_valid=1;
            #1;if(!row_ready)$fatal(1,"row refusal");
            tick();row_valid=0;#1;
        end
    endtask
    task request;
        begin
            if(!req_valid||!debt)$fatal(1,"missing request");
            req_ready=1;tick();req_ready=0;#1;
            if(!rsp_ready||!debt||req_valid)$fatal(1,"missing response debt");
        end
    endtask
    task response;
        input [127:0] data;
        input integer error;
        begin
            rsp_data=data;rsp_error=error;rsp_valid=1;
            tick();rsp_valid=0;rsp_error=0;#1;
        end
    endtask
    task row;
        input integer l,a;
        integer b,d,n,base,valid;
        reg [127:0] expected;
        reg [15:0] mask;
        begin
            d=l?10:HIDDEN;n=(d+15)/16;base=l?OUT_IMAGE+64+a*16:64+a*STRIDE;
            launch(l,a);
            for(b=0;b<n;b=b+1)begin
                if(!req_valid||req_offset!=base+16*b||!debt)$fatal(1,"offset");
                if((a+b)%11==0)begin
                    tick();#1;
                    if(!req_valid||req_offset!=base+16*b)$fatal(1,"request stall");
                end
                request();
                if((a+b)%13==0)begin tick();#1;if(!rsp_ready||out_valid)$fatal(1,"response stall");end
                expected=value(l,a,b,d);
                response(expected,0);
                valid=d-16*b;if(valid>16)valid=16;
                mask=16'hffff>>(16-valid);
                if(!out_valid||out_data!==expected||out_mask!==mask||out_dest!=16*b||
                    out_last!=(b==n-1)||fault||debt)$fatal(1,"beat content");
                if((a+b)%17==0)begin
                    tick();#1;
                    if(!out_valid||out_data!==expected||out_mask!==mask||out_dest!=16*b)
                        $fatal(1,"output stall");
                end
                out_ready=1;tick();out_ready=0;#1;
                beats=beats+1;
            end
            if(!row_ready||busy||fault)$fatal(1,"row end");
            rows=rows+1;
        end
    endtask
    task terminal;
        begin
            repeat(2)tick();#1;
            if(!fault||row_ready||req_valid||rsp_ready||out_valid||busy||debt)$fatal(1,"terminal");
            cases=cases+1;
        end
    endtask
    initial begin
        cold();
        // Every source row at both layers, all destinations and tail masks.
        for(layer=0;layer<2;layer=layer+1)
            for(axon=0;axon<(layer?HIDDEN:784);axon=axon+1)row(layer,axon);
        cold();launch(0,784);terminal();
        cold();launch(1,HIDDEN);terminal();
        cold();launch(0,0);request();response(0,1);terminal();
        cold();launch(1,0);request();response(128'h01000000000000000000000000000000,0);terminal();
        // Fault while request stalled: retain stable request through acceptance.
        cold();launch(0,0);fault_in=1;tick();fault_in=0;#1;
        if(!fault||!debt||!req_valid||req_offset!=64||out_valid)$fatal(1,"stalled debt");
        request();response(0,0);terminal();
        // Fault while waiting: no timeout-driven debt clear; late response retires only local beat.
        cold();launch(0,0);request();fault_in=1;tick();fault_in=0;
        repeat(8)tick();#1;
        if(!fault||!debt||!rsp_ready||out_valid||row_ready)$fatal(1,"waiting debt");
        response(0,0);terminal();
        // Fault cancels provisional output, not a global release.
        cold();launch(0,0);request();response(0,0);
        fault_in=1;out_ready=1;#1;if(out_valid)$fatal(1,"fault output");
        tick();fault_in=0;out_ready=0;terminal();
        cold();rsp_valid=1;tick();rsp_valid=0;terminal();
        if(rows!=784+HIDDEN||beats!=784*(STRIDE/16)+HIDDEN)$fatal(1,"coverage");
        $display("M08_OPTION_B_WEIGHT_READER_PASS hidden=%0d rows=%0d beats=%0d fault_cases=%0d",
                  HIDDEN,rows,beats,cases);
        $finish;
    end
    initial begin #10000000;$fatal(1,"timeout");end
endmodule
