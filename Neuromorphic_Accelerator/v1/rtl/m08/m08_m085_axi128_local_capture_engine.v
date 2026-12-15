// Separate bounded transport candidate; not yet integrated into physical design.
`timescale 1ns/1ps
// SOURCE-ONLY retained single-page transport derived from the original page
// engine. Not wired into accepted neural/BD source. Cold reset is not a
// physical recovery mechanism; do not assert while any bus obligation exists.
// Operational STOP blocks admission only. Faults quarantine results but do
// not cancel presented VALID, outstanding W, BREADY or RREADY.
module m08_m085_axi128_local_capture_engine #(
    parameter integer MAX_WAIT_CYCLES = 128,
    parameter integer ENABLE_SOURCE_TRANSPORT = 0,
    parameter [63:0] POOL_BUS_BASE = 64'd0
)(
    input wire clk,
    input wire retention_resetn, // cold initialization ONLY; never accelerator reset
    input wire local_reset, // operational reset event, sampled while clock continues
    input wire stop,
    output wire admission_closed,
    output wire source_observed_quiet,
    input wire req,
    input wire req_write,
    input wire [63:0] req_addr,
    input wire [2047:0] req_write_page,
    input wire owner_lease_active,
    input wire compute_idle,
    input wire page_bank_idle,
    output reg done,
    output reg read_complete,
    output reg error,
    output wire busy,
    output wire poisoned,
    output wire [2047:0] read_page,
    output reg [31:0] completed_read_bursts,
    output reg [31:0] completed_write_bursts,
    output reg [31:0] completed_axi_bytes,

    output wire [0:0] m_axi_awid,
    output wire [48:0] m_axi_awaddr,
    output wire [7:0] m_axi_awlen,
    output wire [2:0] m_axi_awsize,
    output wire [1:0] m_axi_awburst,
    output wire m_axi_awlock,
    output wire [3:0] m_axi_awcache,
    output wire [2:0] m_axi_awprot,
    output wire [3:0] m_axi_awqos,
    output wire m_axi_awvalid,
    input wire m_axi_awready,
    output wire [127:0] m_axi_wdata,
    output wire [15:0] m_axi_wstrb,
    output wire m_axi_wlast,
    output wire m_axi_wvalid,
    input wire m_axi_wready,
    input wire [0:0] m_axi_bid,
    input wire [1:0] m_axi_bresp,
    input wire m_axi_bvalid,
    output wire m_axi_bready,
    output wire [0:0] m_axi_arid,
    output wire [48:0] m_axi_araddr,
    output wire [7:0] m_axi_arlen,
    output wire [2:0] m_axi_arsize,
    output wire [1:0] m_axi_arburst,
    output wire m_axi_arlock,
    output wire [3:0] m_axi_arcache,
    output wire [2:0] m_axi_arprot,
    output wire [3:0] m_axi_arqos,
    output wire m_axi_arvalid,
    input wire m_axi_arready,
    input wire [0:0] m_axi_rid,
    input wire [127:0] m_axi_rdata,
    input wire [1:0] m_axi_rresp,
    input wire m_axi_rlast,
    input wire m_axi_rvalid,
    output wire m_axi_rready
);
    localparam [2:0] IDLE=0, AW=1, W=2, B=3, AR=4, R=5;
    reg [2:0] state;
    reg [48:0] address_q;
    reg [2047:0] write_page_q, read_staging;
    reg read_page_valid_q;
    // Private data can be sampled in IDLE whether or not a request is legal.
    // Only the original admission FSM can leave IDLE/present AXI VALID.
    // At the accepted request edge, this captures the same 256B as before;
    // it then freezes through AW/W/B or AR/R, including STOP/reset/fault.
    // No reset/lease/fault/request decode feeds the wide write FF enables.
    always @(posedge clk) begin
        if (state==IDLE) write_page_q<=req_write_page;
    end
    // A completed good read exposes exactly the sixteen accepted beats.
    // Invalid, incomplete or faulted reads expose zero as before; only a
    // narrow validity register is cleared, not the wide private storage.
    assign read_page=read_page_valid_q ? read_staging : 2048'd0;
    // All sixteen words are overwritten before useful read publication.
    // This private storage is not authority; malformed/faulted transfers
    // may write it, but cannot set validity or count useful completion.
    always @(posedge clk) begin
        if (r_fire && m_axi_rid==0 && (beat!=4'd15 || m_axi_rlast))
            read_staging[beat*128 +:128]<=m_axi_rdata;
    end
    reg [3:0] beat;
    reg [31:0] wait_count;
    reg armed, closed_q, fault_q, ever_started;
    wire aw_fire=m_axi_awvalid && m_axi_awready;
    wire w_fire=m_axi_wvalid && m_axi_wready;
    wire b_fire=m_axi_bvalid && m_axi_bready;
    wire ar_fire=m_axi_arvalid && m_axi_arready;
    wire r_fire=m_axi_rvalid && m_axi_rready;
    wire progress=aw_fire || w_fire || b_fire || ar_fire || r_fire;
    wire live_owner=owner_lease_active && compute_idle && page_bank_idle;
    // Immutable synthesis-time bus aperture, not a writable CSR. The
    // entire 64KiB pool must be in HP0-low; only slots 0..6 are legal.
    // Zero/default means disabled; no physical bus base chosen yet.
    localparam BASE_VALID=(POOL_BUS_BASE!=0 && POOL_BUS_BASE[15:0]==0 &&
                           POOL_BUS_BASE<=64'h000000007fff0000);
    wire legal_addr=BASE_VALID && req_addr[63:16]==POOL_BUS_BASE[63:16] &&
                    req_addr[15:8]<=8'd6 && req_addr[7:0]==0;
    wire bad_response=(m_axi_bvalid && state!=B) ||
                      (m_axi_rvalid && state!=R) ||
                      (b_fire && (m_axi_bid!=0 || m_axi_bresp!=0)) ||
                      (r_fire && (m_axi_rid!=0 || m_axi_rresp!=0 ||
                                  m_axi_rlast!=(beat==4'd15)));
    wire timed_out=busy && !progress &&
                   (MAX_WAIT_CYCLES<1 || wait_count>=MAX_WAIT_CYCLES-1);
    wire bad_request=req && armed && !stop && !closed_q && !fault_q &&
                    (busy || !live_owner || !legal_addr ||
                     MAX_WAIT_CYCLES<1 || ENABLE_SOURCE_TRANSPORT!=1);
    wire fault_now=local_reset || (ever_started && !live_owner) ||
                   bad_request || bad_response || timed_out;
    assign busy=state!=IDLE;
    // Expose only the edge-qualified sticky fault. After accepting B or
    // final R the peer may legally keep VALID high until its next update;
    // the post-edge FSM state must not manufacture a visible fault pulse.
    assign poisoned=fault_q;
    assign admission_closed=ENABLE_SOURCE_TRANSPORT!=1 || !BASE_VALID || closed_q ||
                            stop || fault_q || fault_now;
    // This is a source-port observation ONLY, not an external drain ACK.
    assign source_observed_quiet=admission_closed && !busy &&
                                 !m_axi_bvalid && !m_axi_rvalid;
    assign m_axi_awid=1'b0;
    assign m_axi_awaddr=address_q;
    assign m_axi_awlen=8'd15;
    assign m_axi_awsize=3'd4; // 16 bytes per beat
    assign m_axi_awburst=2'b01; // INCR
    assign m_axi_awlock=1'b0;
    assign m_axi_awcache=4'b0011; // v3 AXI adapter precedent, requires new PS verification
    assign m_axi_awprot=3'b000;
    assign m_axi_awqos=4'b0;
    assign m_axi_awvalid=(state==AW);
    assign m_axi_wdata=write_page_q[beat*128 +: 128];
    assign m_axi_wstrb=16'hFFFF;
    assign m_axi_wlast=(beat==4'd15);
    assign m_axi_wvalid=(state==W);
    assign m_axi_bready=(state==B);
    assign m_axi_arid=1'b0;
    assign m_axi_araddr=address_q;
    assign m_axi_arlen=8'd15;
    assign m_axi_arsize=3'd4;
    assign m_axi_arburst=2'b01;
    assign m_axi_arlock=1'b0;
    assign m_axi_arcache=4'b0011;
    assign m_axi_arprot=3'b000;
    assign m_axi_arqos=4'b0;
    assign m_axi_arvalid=(state==AR);
    assign m_axi_rready=(state==R);


    always @(posedge clk) begin
        if (!retention_resetn) begin
            state<=IDLE; address_q<=0;
            read_page_valid_q<=0; beat<=0; wait_count<=0;
            armed<=1; closed_q<=0; fault_q<=0; ever_started<=0;
            done<=0; read_complete<=0; error<=0;
            completed_read_bursts<=0; completed_write_bursts<=0;
            completed_axi_bytes<=0;
        end else begin
            done<=0; read_complete<=0; error<=0;
            if (!req) armed<=1;
            else if (armed) armed<=0;
            if (stop || fault_now) closed_q<=1;
            if (fault_now) begin
                fault_q<=1;
                if (!fault_q) error<=1;
                read_page_valid_q<=0;
            end
            if (busy) begin
                if (progress) wait_count<=0;
                else if (wait_count!=32'hffffffff) wait_count<=wait_count+1;
            end
            // No operational fault/reset branch overrides this transport FSM.
            // The captured address/data survive until the channel handshakes.
            case (state)
                IDLE: if (req && armed && !admission_closed) begin
                    // Construct the address from immutable pool prefix + only
                    // the admitted three-bit page index. No untrusted high bits
                    // reach AW/AR. Do not gate previously asserted AXI VALID.
                    address_q<={POOL_BUS_BASE[48:16],5'b0,req_addr[10:8],8'b0};
                    read_page_valid_q<=0; beat<=0; wait_count<=0;
                    ever_started<=1;
                    state<=req_write ? AW : AR;
                end
                AW: if (aw_fire) begin state<=W; beat<=0; end
                W: if (w_fire) begin
                    if (beat==15) state<=B;
                    else beat<=beat+1;
                end
                // Wrong ID cannot satisfy the expected obligation.
                B: if (b_fire && m_axi_bid==0) begin
                    state<=IDLE;
                    if (!fault_q && !fault_now) begin
                        done<=1;
                        completed_write_bursts<=completed_write_bursts+1;
                        completed_axi_bytes<=completed_axi_bytes+256;
                    end
                end
                AR: if (ar_fire) begin state<=R; beat<=0; end
                R: if (r_fire && m_axi_rid==0) begin
                    if (beat==15) begin
                        // Missing final RLAST leaves the transport pending.
                        // Never count a malformed response as useful work.
                        if (m_axi_rlast) begin
                            state<=IDLE;
                            if (!fault_q && !fault_now) begin
                                read_page_valid_q<=1;
                                done<=1; read_complete<=1;
                                completed_read_bursts<=completed_read_bursts+1;
                                completed_axi_bytes<=completed_axi_bytes+256;
                            end
                        end
                    end else begin
                        beat<=beat+1;
                    end
                end
                default: begin fault_q<=1; closed_q<=1; error<=1; end
            endcase
        end
    end
endmodule
