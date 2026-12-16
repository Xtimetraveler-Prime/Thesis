// SPDX-License-Identifier: MIT
// Application-only secure full-AXI authority endpoint (derived from retained Test4 endpoint). No normal CSR master
// filter, firmware provider, verified PS route or physical reset proof.
// Full AxUSER is preserved here; no assumed KV260 master ID.
// One AXI4 transaction per direction, 128-bit bus, 32-bit lane-0 MMIO.
// Reject other shapes with protocol-complete DECERR responses.
// Only a trusted secure firmware ARM attests independently reviewed
// cold boot, static lifecycle lock, correct allocation and route identity.
// Two-cut zero observations are necessary, NEVER proof of hidden emptiness.
// All state and AXI obligations survive operational reset (retention reset
// is exclusively for independently verified cold common-interface reset).
`timescale 1ns/1ps
module m08_option_b_secure_authority #(
    parameter integer HIDDEN=32, LANES=8, TRACE=1,
    parameter [63:0] POOL_BASE=0, WINDOW_BYTES=0,
    parameter integer ENABLE_REVIEWED_MASTER=0,
    parameter integer USER_WIDTH=16,
    parameter integer ID_WIDTH=16,
    parameter [USER_WIDTH-1:0] MASTER_MASK=0,
    parameter [USER_WIDTH-1:0] MASTER_VALUE=0,
    // Only the unified HPM bridge can supply retained publication history.
    parameter integer EXPOSURE_STATUS=0,
    parameter integer EXPLICIT_STARTUP_QUALIFY=0
)(
    input wire clk, retention_resetn, operational_resetn,
    input wire publication_seen,
    input wire startup_ready,
    output wire startup_qualify,
    input wire source_quiet, downstream_quiet, source_fault, downstream_fault,
    input wire [159:0] source_counts, downstream_counts,
    input wire [31:0] active_generation,
    output wire authority_live, initial_ack,
    // Generation-qualified runtime permit; no cold-cut observation cone.
    output wire runtime_live,
    output reg consumed, fault, generation_seen,
    input wire [ID_WIDTH-1:0] s_axi_awid,
    input wire [39:0] s_axi_awaddr,
    input wire [USER_WIDTH-1:0] s_axi_awuser,
    input wire [2:0] s_axi_awprot,
    input wire [7:0] s_axi_awlen,
    input wire [2:0] s_axi_awsize,
    input wire [1:0] s_axi_awburst,
    input wire s_axi_awlock, s_axi_awvalid,
    output wire s_axi_awready,
    input wire [127:0] s_axi_wdata,
    input wire [15:0] s_axi_wstrb,
    input wire s_axi_wlast, s_axi_wvalid,
    output wire s_axi_wready,
    output reg [ID_WIDTH-1:0] s_axi_bid,
    output reg [1:0] s_axi_bresp,
    output reg s_axi_bvalid,
    input wire s_axi_bready,
    input wire [ID_WIDTH-1:0] s_axi_arid,
    input wire [39:0] s_axi_araddr,
    input wire [USER_WIDTH-1:0] s_axi_aruser,
    input wire [2:0] s_axi_arprot,
    input wire [7:0] s_axi_arlen,
    input wire [2:0] s_axi_arsize,
    input wire [1:0] s_axi_arburst,
    input wire s_axi_arlock, s_axi_arvalid,
    output wire s_axi_arready,
    output reg [ID_WIDTH-1:0] s_axi_rid,
    output reg [127:0] s_axi_rdata,
    output reg [1:0] s_axi_rresp,
    output wire s_axi_rlast,
    output reg s_axi_rvalid,
    input wire s_axi_rready
);
    localparam [39:0] COMMAND=40'h00a4001000, STATUS=40'h00a4001010;
    // Read-only diagnosis on the unified HPM secure page. It cannot clear
    // faults, acknowledge a drain, or participate in ARM/revoke admission.
    localparam [39:0] STARTUP_DIAG=40'h00a40010f0;
    // Separate address and exact word, never an ARM/revoke command.
    localparam [39:0] STARTUP_GATE=40'h00a40010e0;
    localparam [31:0] QUALIFY_WORD=32'h4d085101;
    localparam [31:0] ARM_WORD=32'h4e424f01;
    localparam [31:0] GEOMETRY=(HIDDEN<<16)|(LANES<<8)|TRACE;
    // Read-only lane-zero descriptor, available to the reviewed secure master
    // before ARM. Not cryptographic attestation; trusted boot binds image bytes.
    wire descriptor_address=s_axi_araddr==40'h00a4001020 || s_axi_araddr==40'h00a4001030 ||
        s_axi_araddr==40'h00a4001040 || s_axi_araddr==40'h00a4001050 ||
        s_axi_araddr==40'h00a4001060 || s_axi_araddr==40'h00a4001070 ||
        s_axi_araddr==40'h00a4001080;
    reg [31:0] descriptor;
    always @* begin
        case(s_axi_araddr)
            40'h00a4001020:descriptor=32'h314f424e; // NBO1
            40'h00a4001030:descriptor=32'h00010000;
            40'h00a4001040:descriptor=GEOMETRY;
            40'h00a4001050:descriptor=WINDOW_BYTES[31:0];
            40'h00a4001060:descriptor=POOL_BASE[31:0];
            40'h00a4001070:descriptor=POOL_BASE[63:32];
            40'h00a4001080:descriptor=32'h00020100; // Option B NWB1 full-decay profile
            default:descriptor=0;
        endcase
    end
    reg startup_committed, write_qualification;
    reg armed, operational_seen;
    reg first_cause_valid;
    reg [12:0] first_cause;
    reg write_open, write_authorized;
    reg [8:0] write_left, read_left;
    wire master_configured=ENABLE_REVIEWED_MASTER==1 && MASTER_MASK!=0 &&
                           (MASTER_VALUE & ~MASTER_MASK)==0;
    function master_ok;
        input [USER_WIDTH-1:0] user_bits;
        begin master_ok=master_configured && (user_bits & MASTER_MASK)==MASTER_VALUE; end
    endfunction
    function shape_ok;
        input [7:0] len;
        input [2:0] size;
        input [1:0] burst;
        input lock;
        begin shape_ok=len==0 && size==2 && (burst==0 || burst==1) && !lock; end
    endfunction
    wire zero_cuts=source_quiet && downstream_quiet &&
                   source_counts==160'd0 && downstream_counts==160'd0;
    // Before generation 1, any presented DDR traffic or counted beat
    // permanently disqualifies this cold attempt, even if it disappears.
    wire unexpected_generation=active_generation>1 ||
        (active_generation!=0 && !armed && !generation_seen) ||
        (generation_seen && active_generation!=1);
    wire reset_loss=operational_seen && !operational_resetn;
    wire dirty_initial_cut=!generation_seen && active_generation==0 && !zero_cuts;
    wire unsafe_now=source_fault || downstream_fault || unexpected_generation ||
        reset_loss || dirty_initial_cut;
    // Capture all predicates present on the FIRST fault edge, including
    // the combinational nonquiet witness before observer sticky faults.
    // Current operational state occupies bits 15:14; first cause is 12:0.
    wire [12:0] fault_context={
        publication_seen,active_generation!=0,operational_seen,operational_resetn,
        downstream_counts!=160'd0,source_counts!=160'd0,
        !downstream_quiet,!source_quiet,dirty_initial_cut,reset_loss,
        unexpected_generation,downstream_fault,source_fault};
    wire [31:0] startup_diag_word={16'h4d08,operational_resetn,
                                  operational_seen,first_cause_valid,first_cause};
    wire startup_ok=EXPLICIT_STARTUP_QUALIFY==0 || startup_committed;
    wire [31:0] startup_gate_word={16'h4d09,14'd0,startup_committed,startup_ready};
    assign authority_live=retention_resetn && operational_resetn && startup_ok && armed &&
                          !fault && !unsafe_now;
    // Algebraically identical to authority_live && active_generation==1:
    // dirty_initial_cut is false at generation 1; unexpected_generation is
    // false when armed at generation 1; operational_resetn excludes reset_loss.
    // Keep the raw fault/reset gates combinational: no delayed denial.
    assign runtime_live=retention_resetn && operational_resetn && startup_ok && armed &&
                        !fault && !source_fault && !downstream_fault && active_generation==1;
    assign initial_ack=authority_live && !generation_seen &&
                       active_generation==0 && zero_cuts;
    wire qualify_possible=EXPLICIT_STARTUP_QUALIFY==1 && retention_resetn &&
        startup_ready && !startup_committed && !operational_resetn && !operational_seen &&
        !consumed && !armed && !fault && !unsafe_now && zero_cuts &&
        active_generation==0 && !generation_seen && !publication_seen;
    wire arm_possible=retention_resetn && operational_resetn && startup_ok && !consumed &&
                      !armed && !fault && !unsafe_now && zero_cuts &&
                      active_generation==0 && !generation_seen &&
                      !(EXPOSURE_STATUS==1 && publication_seen);
    // AXI allows W before AW; backpressure W until the address is captured.
    // Once accepted, an address is consumed even if its permission is denied.
    assign s_axi_awready=retention_resetn && !write_open && !s_axi_bvalid;
    assign s_axi_wready=retention_resetn && write_open;
    assign s_axi_arready=retention_resetn && !s_axi_rvalid;
    assign s_axi_rlast=s_axi_rvalid && read_left==1;
    wire aw_take=s_axi_awready && s_axi_awvalid;
    wire w_take=s_axi_wready && s_axi_wvalid;
    wire ar_take=s_axi_arready && s_axi_arvalid;
    wire aw_allowed=master_ok(s_axi_awuser) && s_axi_awprot==3'b001 &&
                    s_axi_awaddr==COMMAND &&
                    shape_ok(s_axi_awlen,s_axi_awsize,s_axi_awburst,s_axi_awlock);
    wire aw_qualify_allowed=EXPLICIT_STARTUP_QUALIFY==1 &&
                    master_ok(s_axi_awuser) && s_axi_awprot==3'b001 &&
                    s_axi_awaddr==STARTUP_GATE &&
                    shape_ok(s_axi_awlen,s_axi_awsize,s_axi_awburst,s_axi_awlock);
    wire ar_allowed=master_ok(s_axi_aruser) && s_axi_arprot==3'b001 &&
                    (s_axi_araddr==STATUS || descriptor_address ||
                     (EXPOSURE_STATUS==1 && s_axi_araddr==STARTUP_DIAG) ||
                     (EXPLICIT_STARTUP_QUALIFY==1 && s_axi_araddr==STARTUP_GATE)) &&
                    shape_ok(s_axi_arlen,s_axi_arsize,s_axi_arburst,s_axi_arlock);
    wire exact_word=s_axi_wstrb==16'h000f && s_axi_wlast && write_left==1;
    wire qualify_commit=w_take && write_qualification && exact_word &&
                        s_axi_wdata[31:0]==QUALIFY_WORD && qualify_possible;
    assign startup_qualify=qualify_commit;
    wire arm_commit=w_take && write_authorized && exact_word &&
                    s_axi_wdata[31:0]==ARM_WORD && arm_possible;
    wire revoke_commit=w_take && write_authorized && exact_word &&
                       s_axi_wdata[31:0]==32'd2 && operational_resetn && !unsafe_now;
    // Revocation may be issued before arm, but never resets history. No
    // ordinary CSR data, GPIO, VIO or user write drives authorization.
    always @(posedge clk) begin
        if(!retention_resetn)begin
            armed<=0;consumed<=0;fault<=0;generation_seen<=0;operational_seen<=0;
            first_cause_valid<=0;first_cause<=0;
            startup_committed<=0;write_qualification<=0;
            write_open<=0;write_authorized<=0;write_left<=0;read_left<=0;
            s_axi_bid<=0;s_axi_bvalid<=0;s_axi_bresp<=0;
            s_axi_rid<=0;s_axi_rvalid<=0;s_axi_rresp<=0;s_axi_rdata<=0;
        end else begin
            if(qualify_commit)startup_committed<=1;
            if(operational_resetn)operational_seen<=1;
            if(armed && active_generation==1)generation_seen<=1;
            if(arm_commit)begin armed<=1;consumed<=1;end
            if(revoke_commit)begin armed<=0;consumed<=1;end
            // Reset/observation fault wins over every command. Retain
            // AXI channel debt/response, but never reopen authority.
            if(unsafe_now)begin
                armed<=0;consumed<=1;fault<=1;
                if(!first_cause_valid)begin
                    first_cause_valid<=1;first_cause<=fault_context;
                end
            end
            if(aw_take)begin
                write_open<=1;
                write_authorized<=aw_allowed && operational_resetn && startup_ok && !unsafe_now;
                write_qualification<=aw_qualify_allowed && qualify_possible;
                write_left<={1'b0,s_axi_awlen}+9'd1;
                s_axi_bid<=s_axi_awid;
            end
            // No delayed address captured before reset/fault can authorize.
            if(!operational_resetn || unsafe_now)write_authorized<=0;
            // A qualifier AW cannot survive a raw reset loss or a dirty cut.
            if(!qualify_possible)write_qualification<=0;
            if(w_take)begin
                write_left<=write_left-1'b1;
                if(write_left==1)begin
                    write_open<=0;write_authorized<=0;write_qualification<=0;s_axi_bvalid<=1;
                    s_axi_bresp<=(arm_commit || revoke_commit || qualify_commit)?2'b00:2'b11;
                end
            end
            if(s_axi_bvalid && s_axi_bready)s_axi_bvalid<=0;
            if(ar_take)begin
                s_axi_rid<=s_axi_arid;
                s_axi_rvalid<=1;read_left<={1'b0,s_axi_arlen}+9'd1;
                s_axi_rresp<=ar_allowed?2'b00:2'b11;
                s_axi_rdata<=ar_allowed?
                    (descriptor_address ? {96'd0,descriptor} :
                     s_axi_araddr==STARTUP_GATE ? {96'd0,startup_gate_word} :
                     s_axi_araddr==STARTUP_DIAG ? {96'd0,startup_diag_word} :
                    {121'd0,(EXPOSURE_STATUS==1),(EXPOSURE_STATUS==1 && publication_seen),
                     generation_seen,initial_ack,fault,consumed,authority_live}):128'd0;
            end else if(s_axi_rvalid && s_axi_rready)begin
                read_left<=read_left-1'b1;
                if(read_left==1)s_axi_rvalid<=0;
            end
        end
    end
endmodule
