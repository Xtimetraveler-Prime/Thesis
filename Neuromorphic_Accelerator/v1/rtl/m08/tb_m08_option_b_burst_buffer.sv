`timescale 1ns/1ps
module tb_m08_option_b_burst_buffer;
    reg clk=0;always #5 clk=~clk;
    reg cold_resetn=0,fault_in=0,u_req_valid=0,u_rsp_ready=0,d_req_ready=0,d_rsp_valid=0,d_rsp_error=0,d_rsp_last=0;
    reg [19:0] u_req_offset=0;
    reg [127:0] d_rsp_data=0;
    wire u_req_ready,u_rsp_valid,u_rsp_error,d_req_valid,d_rsp_ready,fault,busy,debt;
    wire [127:0] u_rsp_data;
    wire [19:0] d_req_offset;
    wire [4:0] d_req_beats;
    integer cases=0,i,requests=0;
    m08_option_b_burst_buffer #(.HIDDEN(1000)) dut(.*);
    task tick;begin @(posedge clk);@(negedge clk);end endtask
    task cold;
        begin
            cold_resetn=0;fault_in=0;u_req_valid=0;u_rsp_ready=0;
            d_req_ready=0;d_rsp_valid=0;d_rsp_error=0;d_rsp_last=0;
            tick();cold_resetn=1;#1;if(fault||busy||debt)$fatal(1,"cold");
        end
    endtask
    task offer;
        input integer a;
        begin u_req_offset=a;u_req_valid=1;#1;if(!u_req_ready)$fatal(1,"offer");
            tick();u_req_valid=0;#1;end
    endtask
    task accept_down;
        input integer a,n;
        begin
            if(!d_req_valid||!debt||d_req_offset!=a||d_req_beats!=n)$fatal(1,"burst geometry");
            tick();#1;if(!d_req_valid||d_req_offset!=a||d_req_beats!=n)$fatal(1,"hold");
            d_req_ready=1;tick();d_req_ready=0;#1;requests=requests+1;
        end
    endtask
    task beat;
        input integer value,last,err;
        begin
            if(!d_rsp_ready||!debt)$fatal(1,"beat debt");
            d_rsp_data=value;d_rsp_last=last;d_rsp_error=err;d_rsp_valid=1;
            tick();d_rsp_valid=0;d_rsp_last=0;d_rsp_error=0;#1;
        end
    endtask
    task consume;
        input integer value,err;
        begin
            if(!u_rsp_valid||u_rsp_data!=={96'd0,value[31:0]}||u_rsp_error!=err)$fatal(1,"upstream");
            tick();#1;if(!u_rsp_valid||u_rsp_data!=={96'd0,value[31:0]}||u_rsp_error!=err)$fatal(1,"upstream hold");
            u_rsp_ready=1;tick();u_rsp_ready=0;#1;
        end
    endtask
    task normal;
        input integer a,n;
        begin
            offer(a);accept_down(a,n);
            for(i=0;i<n;i=i+1)beat(a+16*i,i==n-1,0);
            consume(a,0);
            for(i=1;i<n;i=i+1)begin offer(a+16*i);if(d_req_valid)$fatal(1,"buffer miss");consume(a+16*i,0);end
        end
    endtask
    task terminal;
        input integer poisoned;
        begin
            tick();#1;if(!fault||debt!=poisoned||d_req_valid||d_rsp_ready||u_rsp_valid)$fatal(1,"terminal");
            cases=cases+1;
        end
    endtask
    initial begin
        cold();normal(64,16);normal(64+62*16,1);normal(4080,1);normal(4096,16);
        normal(790592,1);
        cold();offer(0);consume(0,1);terminal(0);
        cold();offer(65);consume(0,1);terminal(0);
        cold();offer(64);fault_in=1;tick();fault_in=0;#1;accept_down(64,16);
        for(i=0;i<16;i=i+1)beat(i,i==15,0);
        consume(0,1);terminal(0);
        cold();offer(64);accept_down(64,16);beat(1,0,0);fault_in=1;tick();fault_in=0;
        repeat(5)tick();#1;if(!debt||!d_rsp_ready)$fatal(1,"lost debt");
        for(i=1;i<16;i=i+1)beat(i,i==15,0);
        consume(0,1);terminal(0);
        cold();offer(64);accept_down(64,16);for(i=0;i<16;i=i+1)beat(i,i==15,i==3);
        consume(0,1);terminal(0);
        cold();offer(64);accept_down(64,16);beat(1,1,0);consume(0,1);terminal(1);
        cold();offer(790592);accept_down(790592,1);beat(1,0,0);consume(0,1);terminal(1);
        cold();d_rsp_valid=1;tick();d_rsp_valid=0;terminal(0);
        if(cases!=8||requests!=10)$fatal(1,"coverage");
        $display("M08_OPTION_B_BURST_BUFFER_PASS requests=10 fault_cases=8 poisoned=2");$finish;
    end
    initial begin #100000;$fatal(1,"timeout");end
endmodule
