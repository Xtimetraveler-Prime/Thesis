`timescale 1ns/1ps
module tb_m08_option_b_accumulator;
    parameter integer HIDDEN=32;
    localparam integer HG=(HIDDEN+15)/16, GROUPS=HG+1, STRIDE=HG*16;
    localparam integer OUT_IMAGE=((64+784*STRIDE+255)/256)*256;
    localparam integer MEM_WORDS=((OUT_IMAGE+64+16*HIDDEN+255)/256)*16;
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
    reg [127:0] memory [0:MEM_WORDS-1];
    reg [511:0] expected [0:4*GROUPS-1];
    string mempath,exppath;
    // Match raw storage width; avoid signed-extension ambiguity in comparisons.
    reg [((HIDDEN==1000)?18:32)-1:0] stale_bank;
    integer actual=0,tick_id,axon,layer,rows=0,beats=0,checks=0,fault_cases=0;
    m08_option_b_accumulator #(.HIDDEN(HIDDEN)) dut(.*);
    wire [((HIDDEN==1000)?18:32)-1:0] debug_bank0,debug_readout;
    generate if(HIDDEN==1000)begin
        assign debug_bank0=dut.scaled_storage.bank[0].mem[0];
        assign debug_readout=dut.scaled_storage.bank[0].mem[HG];
    end else begin
        assign debug_bank0=dut.sums[0][0];
        assign debug_readout=dut.sums[0][HG];
    end endgenerate
    task tick;begin @(posedge clk);@(negedge clk);end endtask
    // Diagnostic only: sparse checkpoints, flushed so a wall-clock timeout
    // reports the last actual simulated time and protocol state.
    task progress(input string phase);
        begin
            if(HIDDEN==1000)begin
                $display("M08_OPTION_B_ACCUMULATOR_PROGRESS phase=%s sim_ns=%0d tick=%0d rows=%0d beats=%0d acc=%0d reader=%0d group=%0d req=%b rsp=%b result=%b fault=%b",
                    phase,$time,tick_id,rows,beats,dut.state,dut.reader.state,dut.group_index,
                    req_valid,rsp_ready,result_valid,fault);
                $fflush();
            end
        end
    endtask
    function integer weight;
        input integer l,a,d;
        // Two destinations reach the worst legal sums on the all-active
        // tick; others still exercise mixed signed weights and cancellation.
        begin
            if(d==0)weight=-128;
            else if(d==1)weight=127;
            else weight=(a*5+d*7+l*31)%256-128;
        end
    endfunction
    function integer selected;
        input integer t,l,a;
        begin
            case(t)
                0:selected=0;
                1:selected=1;
                2:selected=l?(a%3==0):(a%7==0);
                3:selected=l?(a==HIDDEN-1):(a==783);
                default:selected=0;
            endcase
        end
    endfunction
    function [127:0] synthetic_beat;
        input integer l,a,b;
        integer i,d;
        begin
            synthetic_beat=0;
            for(i=0;i<16;i=i+1)begin
                d=b*16+i;
                if(d<(l?10:HIDDEN))synthetic_beat[i*8+:8]=weight(l,a,d);
            end
        end
    endfunction
    function [511:0] synthetic_result;
        input integer t,g;
        integer i,a,d,l,s;
        begin
            synthetic_result=0;l=g==HG;
            for(i=0;i<16;i=i+1)begin
                d=l?i:g*16+i;
                s=0;
                if(d<(l?10:HIDDEN))
                    for(a=0;a<(l?HIDDEN:784);a=a+1)
                        if(selected(t,l,a))s=s+weight(l,a,d);
                synthetic_result[i*32+:32]=s;
            end
        end
    endfunction
    task cold;
        begin
            cold_resetn=0;fault_in=0;start_valid=0;event_valid=0;finish_valid=0;
            req_ready=0;rsp_valid=0;rsp_error=0;result_ready=0;rsp_data=0;
            tick();cold_resetn=1;#1;
            if(!start_ready||fault||busy||debt||result_valid)$fatal(1,"cold");
        end
    endtask
    task start_tick;

        integer clear_cycles;
        begin
            progress("tick-start");
            if(!start_ready)$fatal(1,"start");
            start_valid=1;tick();start_valid=0;#1;
            clear_cycles=0;
            while(!event_ready)begin
                if(fault||result_valid||req_valid)$fatal(1,"clear");
                if(clear_cycles>=GROUPS+2)$fatal(1,"clear cycle bound acc=%0d reader=%0d",dut.state,dut.reader.state);
                tick();#1;clear_cycles=clear_cycles+1;
            end
            if(dut.group_valid!==0)$fatal(1,"stale group valid");
            progress("clear-complete");
        end
    endtask
    task launch;
        input integer l,a;
        begin
            event_layer=l;event_axon=a;event_valid=1;
            #1;if(!event_ready)$fatal(1,"event refusal");
            tick();event_valid=0;#1;
        end
    endtask
    task request;
        begin
            if(!req_valid||!debt)$fatal(1,"request");
            req_ready=1;tick();req_ready=0;#1;
            if(!rsp_ready||!debt||req_valid)$fatal(1,"response debt");
        end
    endtask
    task response;
        input [127:0] data;
        input integer err;
        begin
            rsp_data=data;rsp_valid=1;rsp_error=err;tick();
            rsp_valid=0;rsp_error=0;#1;
        end
    endtask
    task send;
        input integer l,a;
        input integer count_coverage;
        integer b,n,base;
        reg [127:0] word;
        begin
            launch(l,a);
            n=l?1:HG;base=l?OUT_IMAGE+64+16*a:64+STRIDE*a;
            for(b=0;b<n;b=b+1)begin
                if(!req_valid||req_offset!=base+16*b||result_valid)$fatal(1,"fetch");
                if((a+b)%11==0)begin tick();#1;if(!req_valid||req_offset!=base+16*b)$fatal(1,"stall");end
                word=actual?memory[req_offset>>4]:synthetic_beat(l,a,b);
                request();
                if((a+b)%13==0)begin tick();#1;end
                response(word,0);
                tick();#1;
                if(HIDDEN==1000)begin
                    if(!dut.bank_write||event_ready||result_valid)$fatal(1,"missing staged write");
                    tick();#1;
                end
                if(fault||result_valid)$fatal(1,"early result or fault");
                if(count_coverage)begin
                    beats=beats+1;
                    if(beats%4096==0)progress("beat-checkpoint");
                end
            end
            if(!event_ready||debt||req_valid)$fatal(1,"row not retired");
            if(count_coverage)rows=rows+1;
        end
    endtask
    task finish_tick;
        input integer t;
        integer g,l,d,valid;
        reg [15:0] mask;
        reg [511:0] want;
        begin

            progress("result-start");
            finish_valid=1;#1;if(!finish_ready)$fatal(1,"finish");
            tick();finish_valid=0;#1;
            for(g=0;g<GROUPS;g=g+1)begin
                l=g==HG;d=l?0:g*16;
                valid=l?10:HIDDEN-d;if(valid>16)valid=16;
                mask=16'hffff>>(16-valid);
                want=actual?expected[t*GROUPS+g]:synthetic_result(t,g);
                if(HIDDEN==1000)begin
                    if(result_valid)$fatal(1,"result before synchronous read");
                    tick();#1;
                end
                if(!result_valid||result_layer!=l||result_dest!=d||result_mask!==mask||
                    result_last!=l||result_data!==want||fault)$fatal(1,"result t=%0d g=%0d",t,g);
                tick();#1;
                if(!result_valid||result_data!==want||result_mask!==mask)$fatal(1,"result stall");
                result_ready=1;tick();result_ready=0;#1;
                checks=checks+valid;
            end
            if(!start_ready||result_valid||fault||busy||debt)$fatal(1,"tick retired");
            progress("result-complete");
        end
    endtask
    task terminal;
        begin
            repeat(2)tick();#1;
            if(!fault||start_ready||event_ready||finish_ready||result_valid||
                req_valid||rsp_ready||busy||debt)$fatal(1,"terminal");
            fault_cases=fault_cases+1;
        end
    endtask
    initial begin
        if($value$plusargs("MEM=%s",mempath))begin
            if(!$value$plusargs("EXP=%s",exppath))$fatal(1,"expected file required");
            actual=1;$readmemh(mempath,memory);$readmemh(exppath,expected);
        end
        progress("simulation-start");
        cold();
        for(tick_id=0;tick_id<4;tick_id=tick_id+1)begin
            start_tick();
            for(layer=0;layer<2;layer=layer+1)begin
                if(tick_id==2)begin
                    for(axon=(layer?HIDDEN:784)-1;axon>=0;axon=axon-1)
                        if(selected(tick_id,layer,axon))send(layer,axon,1);
                end else begin
                    for(axon=0;axon<(layer?HIDDEN:784);axon=axon+1)
                        if(selected(tick_id,layer,axon))send(layer,axon,1);
                end
            end
            finish_tick(tick_id);
        end
        // Populated-to-empty: compact validity hides stale storage; scaled
        // actual per-group clears initialize the RAM through its write port.
        stale_bank=debug_bank0;
        start_tick();
        if(HIDDEN==1000)begin
            if(debug_bank0!==0||debug_readout!==0)$fatal(1,"scaled RAM clear");
        end else if(debug_bank0!==stale_bank)$fatal(1,"compact raw bank changed");
        finish_tick(0);
        progress("fault-tests-start");
        cold();start_tick();send(0,0,0);event_layer=0;event_axon=0;event_valid=1;
        #1;if(event_ready)$fatal(1,"duplicate accepted");tick();event_valid=0;terminal();
        cold();start_tick();send(1,0,0);event_layer=1;event_axon=0;event_valid=1;
        #1;if(event_ready)$fatal(1,"duplicate hidden");tick();event_valid=0;terminal();
        cold();start_tick();event_layer=0;event_axon=784;event_valid=1;
        #1;if(event_ready)$fatal(1,"bad axon accepted");tick();event_valid=0;terminal();
        cold();start_tick();event_layer=1;event_axon=HIDDEN;event_valid=1;
        #1;if(event_ready)$fatal(1,"bad hidden accepted");tick();event_valid=0;terminal();
        cold();start_tick();event_layer=0;event_axon=0;event_valid=1;finish_valid=1;
        #1;if(event_ready||finish_ready)$fatal(1,"ambiguous close");tick();event_valid=0;finish_valid=0;terminal();
        cold();start_tick();launch(0,0);fault_in=1;tick();fault_in=0;#1;
        if(!fault||!req_valid||!debt||req_offset!=64||result_valid)$fatal(1,"held request");
        request();response(0,0);terminal();
        cold();start_tick();launch(0,0);request();fault_in=1;tick();fault_in=0;
        repeat(5)tick();#1;if(!fault||!debt||!rsp_ready||result_valid)$fatal(1,"held response");
        response(0,0);terminal();
        cold();start_tick();launch(0,0);request();response(0,1);terminal();
        cold();start_tick();finish_valid=1;tick();finish_valid=0;#1;
        if(HIDDEN==1000)begin tick();#1;end
        if(!result_valid)$fatal(1,"missing provisional result");
        fault_in=1;result_ready=1;#1;if(result_valid)$fatal(1,"fault publication");
        tick();fault_in=0;result_ready=0;terminal();
        // A valid returned beat is waiting to update the bank. Fault on
        // that precise edge must block the internal write, not only result.
        cold();start_tick();launch(0,0);request();response({16{8'h7f}},0);
        stale_bank=debug_bank0;
        if(!dut.reader_valid || dut.group_valid[0]!==0)$fatal(1,"bank edge setup");
        fault_in=1;#1;
        if(dut.consume||result_valid||event_ready)$fatal(1,"late bank fault admission");
        tick();fault_in=0;#1;
        if(debug_bank0!==stale_bank || dut.group_valid[0]!==0)
            $fatal(1,"fault-edge bank write or validity commit");
        terminal();
        if(HIDDEN==1000)begin
            // Last readout beat has been consumed and there is no DDR debt,
            // but its registered RAM commit has not occurred. Late fault
            // must cancel the actual write, not just public result_valid.
            cold();start_tick();launch(1,0);request();response(synthetic_beat(1,0,0),0);
            stale_bank=debug_readout;
            tick();#1;
            if(!dut.bank_write||event_ready||debt||result_valid)$fatal(1,"RMW fault setup");
            fault_in=1;#1;
            if(dut.bank_write||result_valid||event_ready)$fatal(1,"faulted staged commit");
            tick();fault_in=0;#1;
            if(debug_readout!==stale_bank)$fatal(1,"fault wrote staged RAM");

            terminal();
            // Unsolicited response on the staged commit edge must also
            // cancel the write immediately, before reader_fault registers.
            cold();start_tick();launch(1,0);request();response(synthetic_beat(1,0,0),0);
            stale_bank=debug_readout;
            tick();#1;
            if(!dut.bank_write||rsp_ready||debt)$fatal(1,"unsolicited commit setup");
            rsp_valid=1;#1;
            if(dut.bank_write||result_valid||event_ready)$fatal(1,"unsolicited commit admission");
            tick();rsp_valid=0;#1;
            if(debug_readout!==stale_bank)$fatal(1,"unsolicited response wrote RAM");
            terminal();
        end
        cold();rsp_valid=1;tick();rsp_valid=0;terminal();
        if(checks!=5*(HIDDEN+10)||fault_cases!=(HIDDEN==1000?13:11))$fatal(1,"coverage");
        $display("M08_OPTION_B_ACCUMULATOR_PASS hidden=%0d trained=%0d rows=%0d beats=%0d sums=%0d fault_cases=%0d",
                  HIDDEN,actual,rows,beats,checks,fault_cases);
        $finish;
    end
    initial begin
        #20000000;
        progress("simulated-time-watchdog");
        $fatal(1,"timeout");
    end
endmodule
