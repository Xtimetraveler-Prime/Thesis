`timescale 1ns/1ps
// Identical public-port test for actual RTL and Vivado functional netlist.
// No internal hierarchy, no forced state, no mock memory primitive.
module tb_m08_option_b_bank_native;
    localparam HIDDEN=1000,HG=63,GROUPS=64,STRIDE=1008;
    localparam OUT_IMAGE=((64+784*STRIDE+255)/256)*256;
    reg clk=0;always #5 clk=~clk;
    reg cold_resetn=0,fault_in=0,start_valid=0,event_valid=0,event_layer=0,finish_valid=0;
    reg [9:0] event_axon=0;
    reg req_ready=0,rsp_valid=0,rsp_error=0,result_ready=0;
    reg [127:0] rsp_data=0;
    wire start_ready,event_ready,finish_ready,req_valid,rsp_ready,result_valid,result_layer,result_last,fault,busy,debt;
    wire [19:0] req_offset;
    wire [9:0] result_dest;
    wire [15:0] result_mask;
    wire [511:0] result_data;
`ifdef M08_BANK_NETLIST
    m08_option_b_accumulator dut(.*);
`else
    m08_option_b_accumulator #(.HIDDEN(HIDDEN)) dut(.*);
`endif
    integer checked=0,beats=0;
    task tick;begin @(posedge clk);@(negedge clk);#1;end endtask
    function integer weight(input integer l,a,d);
        weight=((a*17+d*5+l*3)%101)-50;
    endfunction
    function [127:0] word_for(input integer l,a,g);
        integer k,d;
        begin
            word_for=0;
            for(k=0;k<16;k=k+1)begin
                d=16*g+k;
                if(d<(l?10:1000))word_for[8*k+:8]=weight(l,a,d);
            end
        end
    endfunction
    function integer expected(input integer t,l,d);
        begin
            expected=0;
            if(t==0)begin
                if(l)expected=weight(l,3,d)+weight(l,999,d);
                else expected=weight(l,4,d)+weight(l,627,d)+weight(l,628,d);
            end else if(t==2 && !l)expected=weight(l,628,d);
        end
    endfunction
    task begin_tick;
        begin
            while(!start_ready)tick();
            start_valid=1;tick();start_valid=0;#1;
            while(!event_ready)begin if(fault||result_valid)$fatal(1,"clear fault");tick();end
        end
    endtask
    task launch(input integer l,a);
        begin
            if(!event_ready)$fatal(1,"event refused");
            event_layer=l;event_axon=a;event_valid=1;tick();event_valid=0;#1;
        end
    endtask
    task beat(input integer l,a,g);
        integer offset;
        begin
            offset=l?OUT_IMAGE+64+16*a:64+STRIDE*a+16*g;
            while(!req_valid)begin if(fault||result_valid)$fatal(1,"request fault");tick();end
            if(req_offset!==offset[19:0]||!debt)$fatal(1,"address mismatch");
            tick(); // Offered request must remain stable under stall.
            if(!req_valid||req_offset!==offset[19:0])$fatal(1,"request stall");
            req_ready=1;tick();req_ready=0;#1;
            if(!rsp_ready||!debt)$fatal(1,"response debt");
            rsp_data=word_for(l,a,g);rsp_valid=1;tick();rsp_valid=0;#1;
            beats=beats+1;
        end
    endtask
    task send(input integer l,a);
        integer g;
        begin
            launch(l,a);
            for(g=0;g<(l?1:HG);g=g+1)beat(l,a,g);
            while(!event_ready)begin if(fault||result_valid)$fatal(1,"row fault");tick();end
            if(req_valid||debt)$fatal(1,"row debt");
        end
    endtask
    task finish_tick(input integer t);
        integer g,l,n,k,d;
        reg [511:0] want;
        reg [15:0] mask;
        reg [9:0] want_dest;
        begin
            finish_valid=1;#1;if(!finish_ready)$fatal(1,"finish refused");
            tick();finish_valid=0;#1;
            for(g=0;g<GROUPS;g=g+1)begin
                l=(g==HG);n=l?10:((g==HG-1)?8:16);
                mask=16'hffff>>(16-n);want=0;want_dest=l?0:16*g;
                for(k=0;k<n;k=k+1)begin
                    d=l?k:g*16+k;want[32*k+:32]=expected(t,l,d);
                end
                while(!result_valid)begin if(fault||req_valid)$fatal(1,"result fault");tick();end
                if(result_layer!==l[0]||result_dest!==want_dest||
                   result_mask!==mask||result_last!==l[0]||result_data!==want)
                    $fatal(1,"sum mismatch tick=%0d group=%0d want=%h got=%h",t,g,want,result_data);
                tick();
                if(!result_valid||result_data!==want||result_mask!==mask)$fatal(1,"result stall");
                result_ready=1;tick();result_ready=0;#1;checked=checked+n;
            end
            if(!start_ready||result_valid||debt||fault||busy)$fatal(1,"retirement");
        end
    endtask
    initial begin
        // Xilinx glbl GSR lasts 100ns in functional netlist simulation.
        repeat(20)tick();cold_resetn=1;#1;
        begin_tick();
        send(0,4);send(0,627);send(0,628);send(1,3);send(1,999);
        finish_tick(0);
        begin_tick();finish_tick(1);
        begin_tick();send(0,628);finish_tick(2);
        // Last readout beat consumed; registered write is pending.
        begin_tick();launch(1,3);beat(1,3,0);tick();
        if(event_ready||finish_ready||result_valid||debt)$fatal(1,"staged commit boundary missing");
        fault_in=1;#1;if(result_valid||event_ready||finish_ready)$fatal(1,"late denial");
        tick();fault_in=0;repeat(3)tick();
        if(!fault||busy||debt||result_valid||event_ready||start_ready||req_valid||rsp_ready)$fatal(1,"terminal fault");
        if(checked!=3030||beats!=255)$fatal(1,"coverage");
        $display("M08_OPTION_B_BANK_RMW_PASS groups=192 sums=3030 beats=255 fault_cases=1");
        $finish;
    end
    initial begin #2000000;$fatal(1,"timeout");end
endmodule
