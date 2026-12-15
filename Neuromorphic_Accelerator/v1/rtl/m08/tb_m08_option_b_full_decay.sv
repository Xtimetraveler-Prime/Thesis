`timescale 1ns/1ps
module tb_m08_option_b_full_decay;
    reg signed [31:0] received;
    reg signed [23:0] prior_voltage;
    reg readout;
    wire signed [23:0] v,g_v,g_c;
    wire [15:0] g_r;
    wire spike,g_s;
    integer checks=0,i,j;
    reg [31:0] prng=32'h13579bdf;
    m08_option_b_full_decay_lif dut(.received(received),.readout(readout),.voltage(v),.spike(spike));
    m08_application_lif24 general(
        .current(24'sd0),.voltage(prior_voltage),.threshold(readout?24'sd8:24'sd32),
        .bias(24'sd0),.reset_voltage(24'sd0),.current_decay(16'd4096),
        .voltage_decay(16'd4096),.refractory(16'd0),.refractory_ticks(16'd0),
        .received({{32{received[31]}},received}),.next_current(g_c),.next_voltage(g_v),
        .next_refractory(g_r),.spike(g_s));
    task verify;
        input signed [31:0] x;
        input signed [23:0] prior;
        begin
            received=x;prior_voltage=prior;
            for(j=0;j<2;j=j+1)begin
                readout=j;#1;
                if(v!==g_v||spike!==g_s||g_c!==24'd0||g_r!==16'd0)
                    $fatal(1,"fixed profile mismatch x=%0d prior=%0d readout=%0d",x,prior,j);
                checks=checks+1;
            end
        end
    endtask
    initial begin
        verify(32'sh80000000,24'sh800000);
        verify(-32'sd8388609,24'sh7fffff);
        verify(-32'sd8388608,-24'sd1);
        verify(-32'sd8388607,24'sd1);
        verify(-32'sd128000,24'sd0);
        verify(-32'sd1,24'sh800000);
        verify(32'sd0,24'sh7fffff);
        verify(32'sd7,24'sd8);
        verify(32'sd8,24'sd32);
        verify(32'sd9,-24'sd1);
        verify(32'sd31,24'sd32);
        verify(32'sd32,24'sd0);
        verify(32'sd33,24'sh7fffff);
        verify(32'sd127000,24'sh800000);
        verify(32'sd8388606,24'sd0);
        verify(32'sd8388607,24'sd0);
        verify(32'sd8388608,24'sd0);
        verify(32'sh7fffffff,24'sh800000);
        for(i=0;i<4096;i=i+1)begin
            prng={prng[30:0],prng[31]^prng[21]^prng[1]^prng[0]};
            verify($signed(prng),$signed(prng[23:0]));
            verify($signed({{14{prng[17]}},prng[17:0]}),$signed(prng[31:8]));
        end
        if(checks!=16420)$fatal(1,"coverage");
        $display("M08_OPTION_B_FIXED_DECAY_EQUIVALENCE_PASS cases=%0d",checks);
        $finish;
    end
endmodule
