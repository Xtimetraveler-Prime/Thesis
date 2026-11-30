`timescale 1ns/1ps
// M08.5 SOURCE-ONLY signed16 page-transaction admission before a FUTURE AXI
// master. Inspired by the v3 P02 DDR range/owner gates, not reused Loihi
// signed24/512KiB RTL. NO DDR, DMA, AXI converter or PS endpoint is connected.
// A high owner_lease_active input is a *simulation signal*, NEVER proof that
// Linux/kernel firmware granted physical DDR ownership. The future connected
// design must drive it only from independently authenticated admission.
// Default empty window rejects EVERY request even when this input is high.
module m08_m085_staged_page_admission #(
    parameter [63:0] WINDOW_BEGIN = 64'd0,
    parameter [63:0] WINDOW_END   = 64'd0, // exclusive
    parameter integer MAX_WAIT_CYCLES = 32,
    parameter integer LOGICAL_PAGES = 6,
    parameter integer LOGICAL_TICKS = 4,
    parameter integer USE_RUNTIME_WINDOW = 0
)(
    input wire clk,
    input wire resetn,
    input wire owner_lease_active,
    input wire [63:0] runtime_window_begin,
    input wire [63:0] runtime_window_end,
    input wire compute_idle,
    input wire page_bank_idle,
    input wire req,
    input wire req_write,
    input wire [63:0] req_addr,
    input wire [15:0] req_size_bytes,
    input wire [31:0] req_logical_page,
    input wire [31:0] req_tick,
    output wire forward_req,
    output reg forward_write,
    output reg [63:0] forward_addr,
    output reg [15:0] forward_size_bytes,
    output reg [31:0] forward_logical_page,
    output reg [31:0] forward_tick,
    input wire downstream_done,
    input wire downstream_error,
    input wire downstream_rvalid,
    output reg ack,
    output reg error,
    output wire busy,
    output reg poisoned,
    output reg [31:0] completed_page,
    output reg [31:0] completed_tick,
    output reg completed_write,
    output reg [31:0] completed_page_transfers
);
    // The metadata registers are private while forward_req is false.
    // They capture on local IDLE, independent of live control, then hold
    // through validation, launch and completion. No wide metadata CE is
    // driven by the combinational ownership/fault/range-validation chain.
    localparam [1:0] IDLE=0, VALIDATE=1, LAUNCH=2, WAIT_RESPONSE=3;
    reg [1:0] state;
    reg armed;
    wire [63:0] effective_begin = USE_RUNTIME_WINDOW != 0 ?
        runtime_window_begin : WINDOW_BEGIN;
    wire [63:0] effective_end = USE_RUNTIME_WINDOW != 0 ?
        runtime_window_end : WINDOW_END;
    reg [63:0] begin_q,end_q;
    always @(posedge clk) begin
        if(state==IDLE) begin
            forward_write<=req_write;
            forward_addr<=req_addr;
            forward_size_bytes<=req_size_bytes;
            forward_logical_page<=req_logical_page;
            forward_tick<=req_tick;
            begin_q<=effective_begin;
            end_q<=effective_end;
        end
    end
    // Only validate captured metadata. 65-bit exclusive end cannot wrap.
    // Size equality is checked independently, so adding the fixed 256B
    // instead of a variable size is exactly equivalent for legal requests.
    wire [64:0] last_exclusive={1'b0,forward_addr}+65'd256;
    wire legal_window=(end_q>begin_q) &&
        (begin_q[63:49]==15'd0) && (end_q[63:49]==15'd0) &&
        (forward_addr[63:49]==15'd0) && (forward_addr[7:0]==8'd0) &&
        (forward_size_bytes==16'd256) &&
        (LOGICAL_PAGES>0) && (LOGICAL_TICKS>0) &&
        (forward_logical_page<LOGICAL_PAGES) &&
        (forward_tick<LOGICAL_TICKS) &&
        (forward_addr>=begin_q) && (last_exclusive<={1'b0,end_q});
    wire live_ok=owner_lease_active && compute_idle && page_bank_idle;
    wire window_unchanged=(effective_begin==begin_q && effective_end==end_q);
    wire collision=req && armed;
    wire any_response=downstream_done || downstream_error || downstream_rvalid;
    // Permission is NEVER delayed. The launch token only records the
    // successful static check; current authority, exact window and idle
    // conditions must also hold at the actual transport acceptance edge.
    assign forward_req=(state==LAUNCH) && resetn && !poisoned &&
        live_ok && window_unchanged && !collision && !any_response;
    assign busy=(state!=IDLE);

    // Narrow local-state timer. No raw control/fault net fans into its
    // reset/enable. Counts launch edge and response wait edges, as the
    // previous guard counted from its forward pulse. MAX_WAIT<2 is denied
    // because it cannot safely accommodate the launch/response boundary.
    localparam integer WAIT_WIDTH=MAX_WAIT_CYCLES>1 ?
        $clog2(MAX_WAIT_CYCLES) : 1;
    reg [WAIT_WIDTH-1:0] wait_count;
    always @(posedge clk) begin
        if(state==LAUNCH || state==WAIT_RESPONSE) begin
            if(wait_count<MAX_WAIT_CYCLES-1)wait_count<=wait_count+1'b1;
        end else wait_count<=0;
    end

    always @(posedge clk) begin
        if(!resetn) begin
            state<=IDLE;armed<=1;
            ack<=0;error<=0;poisoned<=0;
            completed_page<=0;completed_tick<=0;completed_write<=0;
            completed_page_transfers<=0;
        end else begin
            ack<=0;error<=0;
            if(!req)armed<=1;
            if(poisoned)state<=IDLE;
            else case(state)
                IDLE: begin
                    if(any_response)begin poisoned<=1;error<=1;end
                    else if(req && armed)begin
                        armed<=0;
                        if(!live_ok || MAX_WAIT_CYCLES<2)begin
                            poisoned<=1;error<=1;
                        end else state<=VALIDATE;
                    end
                end
                VALIDATE:begin
                    if(!live_ok || !window_unchanged || collision ||
                       any_response || !legal_window)begin
                        poisoned<=1;error<=1;state<=IDLE;
                    end else state<=LAUNCH;
                end
                LAUNCH:begin
                    if(!forward_req)begin poisoned<=1;error<=1;state<=IDLE;end
                    else state<=WAIT_RESPONSE;
                end
                WAIT_RESPONSE:begin
                    // A fault may invalidate useful completion, never the
                    // retained transport's already presented bus obligations.
                    if(!live_ok || !window_unchanged || collision ||
                       downstream_error || (downstream_rvalid && !downstream_done))begin
                        poisoned<=1;error<=1;state<=IDLE;
                    end else if(downstream_done)begin
                        state<=IDLE;
                        if((!forward_write && !downstream_rvalid) ||
                           (forward_write && downstream_rvalid))begin
                            poisoned<=1;error<=1;
                        end else begin
                            ack<=1;
                            completed_page<=forward_logical_page;
                            completed_tick<=forward_tick;
                            completed_write<=forward_write;
                            completed_page_transfers<=completed_page_transfers+1'b1;
                        end
                    end else if(wait_count>=MAX_WAIT_CYCLES-1)begin
                        poisoned<=1;error<=1;state<=IDLE;
                    end
                end
                default:begin poisoned<=1;error<=1;state<=IDLE;end
            endcase
        end
    end
endmodule
