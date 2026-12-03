`timescale 1ns/1ps
// Observation only: PS pl_resetn0 is NOT a retained AXI reset.
// Asynchronously capture a low pulse in the synchronizer; consume
// synchronously and latch loss after first observed high. No live clock
// or short-pulse capture guarantee, cold proof, or hardware release claim.
module m08_m085_ps_reset_observe #(
    parameter integer EXPLICIT_STARTUP_QUALIFY=0
)(
    input wire clk, retention_resetn, ps_resetn,
    input wire startup_qualify,
    output wire startup_ready,
    output reg operational_resetn=0,
    output reg seen=0, fault=0
);
    (* ASYNC_REG = "TRUE" *) reg [1:0] sync_q=0;
    always @(posedge clk or negedge ps_resetn)
        if(!ps_resetn) sync_q<=0;
        else sync_q<={sync_q[0],1'b1};
    // Before the explicit secure qualifier, expose synchronized raw readiness
    // only. Neither a transient high nor its loss starts operational life.
    assign startup_ready=retention_resetn && sync_q[1] && !fault;
    always @(posedge clk) begin
        if(!retention_resetn)begin
            operational_resetn<=0;seen<=0;fault<=0;
        end else if(!sync_q[1])begin
            operational_resetn<=0;
            if(seen)fault<=1;
        end else if(!fault && (EXPLICIT_STARTUP_QUALIFY==0 || seen || startup_qualify))begin
            operational_resetn<=1;seen<=1;
        end else operational_resetn<=0;
    end
endmodule
