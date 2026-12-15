// Standalone study: source-sampled sticky invalidation, level CDC and
// challenge/echo watchdog. Not a physical authority or AXI gate.
// Both cold resets must belong to the same genuine cold attempt and be
// released synchronously in their respective domains. No independent clear.
// Source events and operational_resetn are synchronous to src_clk.
// dst_fault_retained is the registered fault from the destination interlock.
// ASYNC_REG marks the synchronizers; implementation/MTBF/CDC remain unproved.
module m08_phase3_fault_bridge #(
    parameter integer TIMEOUT_CYCLES=32
)(
    input wire src_clk, dst_clk,
    input wire src_cold_resetn, dst_cold_resetn,
    input wire src_operational_resetn, src_event, invalidate_req,
    input wire dst_fault_retained,
    output reg src_invalid, intent_seen,
    output wire mutation_permitted,
    output wire dst_ready, dst_fault,
    output reg watchdog_fault
);
    reg challenge, waiting, ready_seen;
    reg [31:0] age;
    (* ASYNC_REG="TRUE" *) reg challenge_meta, challenge_sync;
    reg echo;
    (* ASYNC_REG="TRUE" *) reg echo_meta, echo_sync;
    (* ASYNC_REG="TRUE" *) reg invalid_meta, invalid_sync;
    (* ASYNC_REG="TRUE" *) reg ack_meta, ack_sync;
    // Acknowledgment means source invalidation has crossed AND the existing
    // consumer has latched a fault. It does not certify global DMA drain.
    wire dst_ack=invalid_sync && dst_fault_retained;
    assign mutation_permitted=src_cold_resetn && intent_seen && src_invalid && ack_sync;
    // The timeout edge itself denies new local admission, not one cycle later.
    wire timeout_now=waiting && echo_sync!=challenge && age>=TIMEOUT_CYCLES-1;
    assign dst_fault=invalid_sync || watchdog_fault || timeout_now;
    assign dst_ready=dst_cold_resetn && ready_seen && !dst_fault;

    always @(posedge src_clk) begin
        if(!src_cold_resetn) begin
            src_invalid<=0; intent_seen<=0;
            challenge_meta<=0; challenge_sync<=0; echo<=0;
            ack_meta<=0; ack_sync<=0;
        end else begin
            challenge_meta<=challenge; challenge_sync<=challenge_meta;
            echo<=challenge_sync;
            ack_meta<=dst_ack; ack_sync<=ack_meta;
            if(src_event || invalidate_req || !src_operational_resetn) src_invalid<=1;
            if(invalidate_req) intent_seen<=1;
        end
    end
    always @(posedge dst_clk) begin
        if(!dst_cold_resetn) begin
            invalid_meta<=0; invalid_sync<=0; echo_meta<=0; echo_sync<=0;
            challenge<=0; waiting<=0; ready_seen<=0; age<=0; watchdog_fault<=0;
        end else begin
            invalid_meta<=src_invalid; invalid_sync<=invalid_meta;
            echo_meta<=echo; echo_sync<=echo_meta;
            if(!watchdog_fault) begin
                if(!waiting) begin
                    challenge<=~challenge; waiting<=1; age<=0;
                end else if(echo_sync==challenge) begin
                    ready_seen<=1; waiting<=0; age<=0;
                end else if(timeout_now) begin
                    watchdog_fault<=1;
                end else age<=age+1'b1;
            end
        end
    end
endmodule
