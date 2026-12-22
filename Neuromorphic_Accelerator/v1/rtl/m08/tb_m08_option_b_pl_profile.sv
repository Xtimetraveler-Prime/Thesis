`timescale 1ns/1ps
module tb_m08_option_b_pl_profile;
    localparam W=3;
    reg clk=0;always #5 clk=~clk;
    reg cold_resetn=0,observe_fault=0,start=0,result_valid=0,result_ready=0;
    reg [31:0] start_epoch=0,result_epoch=0;
    reg [4:0] phase=0;
    reg [11:0] events=0;
    wire profile_valid,profile_error;
    wire [31:0] profile_epoch;
    wire [31*W-1:0] profile_counts;
    reg [31*W-1:0] saved;
    m08_option_b_pl_profile #(.WIDTH(W)) dut(.*);
    task tick;begin @(posedge clk);@(negedge clk);end endtask
    task cold;begin
        cold_resetn=0;observe_fault=0;start=0;result_valid=0;result_ready=0;
        start_epoch=0;result_epoch=0;phase=0;events=0;
        tick();cold_resetn=1;#1;
        if(profile_valid||profile_error||profile_epoch||profile_counts)$fatal(1,"cold");
    end endtask
    task begin_frame(input integer id);begin
        start=1;start_epoch=id;tick();start=0;
    end endtask
    task offer(input integer id);begin
        result_valid=1;result_epoch=id;tick();#1;
    end endtask
    task ack;begin
        result_ready=1;tick();result_ready=0;result_valid=0;#1;
    end endtask
    task failed;begin
        #1;if(!profile_error||profile_valid||profile_epoch||profile_counts)$fatal(1,"bad invalidation");
    end endtask
    initial begin
        cold();begin_frame(1);
        phase=1;events=12'h001;tick();
        phase=14;events=12'h003;tick();
        phase=1;events=12'h000;tick();
        offer(1);
        if(!profile_valid||profile_error||profile_epoch!=1||
           profile_counts[0+:W]!=3||profile_counts[2*W+:W]!=2||
           profile_counts[15*W+:W]!=1||profile_counts[19*W+:W]!=2||
           profile_counts[20*W+:W]!=1)$fatal(1,"partition");
        saved=profile_counts;phase=17;events=12'hfff;
        repeat(3)tick();#1;
        if(!profile_valid||profile_counts!==saved)$fatal(1,"snapshot mutated");
        ack();if(profile_valid||profile_counts||profile_error)$fatal(1,"ack");
        begin_frame(2);phase=5;events=0;tick();offer(2);
        if(!profile_valid||profile_epoch!=2||profile_counts[0+:W]!=1||
           profile_counts[6*W+:W]!=1)$fatal(1,"epoch reset");
        observe_fault=1;#1;if(profile_valid||profile_counts)$fatal(1,"fault leak");
        tick();failed();observe_fault=0;result_valid=0;tick();failed();
        cold();begin_frame(1);phase=0;repeat(7)tick();offer(1);
        if(!profile_valid||profile_counts[0+:W]!=7)$fatal(1,"max legal count");
        ack();
        cold();begin_frame(1);phase=0;repeat(8)tick();failed();offer(1);failed();
        cold();begin_frame(1);phase=31;tick();failed();
        cold();begin_frame(1);offer(2);failed();
        cold();begin_frame(1);begin_frame(2);failed();
        cold();begin_frame(1);phase=0;tick();offer(1);ack();begin_frame(1);failed();
        cold();offer(1);failed();
        cold();begin_frame(1);phase=0;tick();offer(1);result_valid=0;tick();failed();
        cold();begin_frame(1);phase=0;tick();result_ready=1;offer(1);
        if(profile_valid||profile_error||profile_counts)$fatal(1,"immediate ack");
        result_ready=0;result_valid=0;begin_frame(2);phase=0;tick();offer(2);
        if(!profile_valid||profile_epoch!=2)$fatal(1,"next after immediate ack");
        $display("M08_OPTION_B_PL_COUNTER_UNIT_PASS overflow_epoch_fault_snapshot");
        $finish;
    end
    initial begin #100000;$fatal(1,"timeout");end
endmodule
