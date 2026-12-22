`timescale 1ns/1ps
module tb_m08_option_b_weight_cache;
    reg clk=0;always #5 clk=~clk;
    reg cold_resetn=0,fault_in=0,u_req_valid=0,u_rsp_ready=0,d_req_ready=0,d_rsp_valid=0,d_rsp_error=0;
    reg [19:0] u_req_offset=0;
    reg [127:0] d_rsp_data=0;
    wire u_req_ready,u_rsp_valid,u_rsp_error,d_req_valid,d_rsp_ready,fault,busy,debt;
    wire [127:0] u_rsp_data;
    wire [19:0] d_req_offset;
    integer cases=0,misses=0,hits=0;
    // Small input partition forces collisions without changing legal geometry.
    m08_option_b_weight_cache #(.HIDDEN(32),.INPUT_LINES(4)) dut(.*);
    task tick;begin @(posedge clk);@(negedge clk);end endtask
    task cold;
        begin
            cold_resetn=0;fault_in=0;u_req_valid=0;u_rsp_ready=0;
            d_req_ready=0;d_rsp_valid=0;d_rsp_error=0;tick();cold_resetn=1;#1;
            if(fault||busy||debt||!u_req_ready)$fatal(1,"cold");
        end
    endtask
    task offer;
        input integer a;
        begin
            u_req_offset=a;u_req_valid=1;#1;
            if(!u_req_ready)$fatal(1,"upstream refusal");
            tick();u_req_valid=0;#1;
        end
    endtask
    task accept_down;
        begin
            if(!d_req_valid||!debt)$fatal(1,"missing downstream request");
            d_req_ready=1;tick();d_req_ready=0;#1;
            if(!d_rsp_ready||!debt)$fatal(1,"missing downstream response debt");
        end
    endtask
    task respond_down;
        input [127:0] value;
        input integer err;
        begin
            d_rsp_data=value;d_rsp_error=err;d_rsp_valid=1;tick();
            d_rsp_valid=0;d_rsp_error=0;#1;
        end
    endtask
    task consume;
        input [127:0] value;
        input integer err;
        begin
            if(!u_rsp_valid||u_rsp_data!==value||u_rsp_error!=err||debt)$fatal(1,"response");
            tick();#1;
            if(!u_rsp_valid||u_rsp_data!==value||u_rsp_error!=err)$fatal(1,"response hold");
            u_rsp_ready=1;tick();u_rsp_ready=0;#1;
        end
    endtask
    task read_miss;
        input integer a;
        input [127:0] value;
        begin
            offer(a);tick();#1;
            if(d_req_offset!=a||!d_req_valid)$fatal(1,"miss address");
            tick();#1;if(d_req_offset!=a||!d_req_valid)$fatal(1,"request hold");
            accept_down();respond_down(value,0);consume(value,0);misses=misses+1;
        end
    endtask
    task read_hit;
        input integer a;
        input [127:0] value;
        begin
            offer(a);tick();#1;
            if(d_req_valid||debt)$fatal(1,"hit external request");
            consume(value,0);hits=hits+1;
        end
    endtask
    task terminal;
        begin
            tick();#1;
            if(!fault||busy||debt||d_req_valid||d_rsp_ready||u_rsp_valid)$fatal(1,"terminal");
            cases=cases+1;
        end
    endtask
    initial begin
        cold();
        read_miss(64,128'h1111);read_hit(64,128'h1111);
        read_miss(25344+64,128'h2222);read_hit(25344+64,128'h2222);
        read_miss(128,128'h3333);read_hit(128,128'h3333);
        read_miss(64,128'h1111);read_hit(25344+64,128'h2222);
        cold();read_miss(64,128'h4444);read_hit(64,128'h4444);
        cold();offer(0);consume(0,1);terminal();
        cold();offer(65);consume(0,1);terminal();
        cold();offer(25152);consume(0,1);terminal();
        cold();offer(25920);consume(0,1);terminal();
        cold();offer(64);fault_in=1;tick();fault_in=0;#1;
        if(d_req_valid||debt)$fatal(1,"lookup fault launched");
        consume(0,1);terminal();
        cold();offer(64);tick();fault_in=1;tick();fault_in=0;#1;
        if(!fault||!d_req_valid||!debt||d_req_offset!=64)$fatal(1,"offered debt");
        accept_down();respond_down(128'hffff,0);consume(0,1);terminal();
        cold();offer(64);tick();#1;accept_down();fault_in=1;tick();fault_in=0;
        repeat(4)tick();#1;if(!fault||!debt||!d_rsp_ready)$fatal(1,"accepted debt");
        respond_down(128'hffff,0);consume(0,1);terminal();
        cold();offer(64);tick();#1;accept_down();respond_down(128'hffff,1);consume(0,1);terminal();
        cold();d_rsp_valid=1;tick();d_rsp_valid=0;terminal();
        cold();offer(64);tick();#1;accept_down();respond_down(128'h55,0);
        fault_in=1;tick();fault_in=0;#1;
        // Already offered upstream response must remain stable; fault is separate.
        consume(128'h55,0);terminal();
        if(misses!=5||hits!=5||cases!=10)$fatal(1,"coverage");
        $display("M08_OPTION_B_WEIGHT_CACHE_PASS misses=5 hits=5 fault_cases=10");
        $finish;
    end
    initial begin #100000;$fatal(1,"timeout");end
endmodule
