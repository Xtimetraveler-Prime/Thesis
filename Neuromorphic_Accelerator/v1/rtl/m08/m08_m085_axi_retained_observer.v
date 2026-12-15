`timescale 1ns/1ps
// Passive retained fixed-shape AXI4 observation at ONE boundary.
// No output is a physical DMA release/ACK. Use a second instance at the
// downstream cut only if ID/width/burst shape has been independently proven.
// Cold initialization requires external assurance of an empty bus.
module m08_m085_axi_retained_observer(
    input wire clk, retention_resetn, local_reset,
    input wire awvalid, awready, wvalid, wready, bvalid, bready,
    input wire arvalid, arready, rvalid, rready,
    input wire [74:0] aw_payload, ar_payload,
    input wire [144:0] w_payload,
    input wire [2:0] b_payload,
    input wire [131:0] r_payload,
    output reg aw_open,
    output reg [4:0] w_beats, r_remaining,
    output reg fault,
    output wire quiet,
    output wire [159:0] counts
);
    reg [31:0] aw_count,w_count,b_count,ar_count,r_count;
    reg [4:0] stalled;
    reg [74:0] aw_q,ar_q;
    reg [144:0] w_q;
    reg [2:0] b_q;
    reg [131:0] r_q;
    wire af=awvalid && awready, wf=wvalid && wready,
         bf=bvalid && bready, arf=arvalid && arready, rf=rvalid && rready;
    assign counts={aw_count,w_count,b_count,ar_count,r_count};
    assign quiet=!aw_open && w_beats==0 && r_remaining==0 && stalled==0 &&
                 !(awvalid || wvalid || bvalid || arvalid || rvalid);
    function legal_address;
        input [74:0] p;
        begin
            legal_address=p[74]==0 && p[32:25]==0 &&
                          p[24:17]==15 && p[16:14]==4 &&
                          p[13:12]==1 && p[11]==0;
        end
    endfunction
    always @(posedge clk) begin
        if (!retention_resetn) begin
            aw_open<=0; w_beats<=0; r_remaining<=0; fault<=0; stalled<=0;
            aw_q<=0; ar_q<=0; w_q<=0; b_q<=0; r_q<=0;
            aw_count<=0; w_count<=0; b_count<=0; ar_count<=0; r_count<=0;
        end else begin
            if (local_reset) fault<=1;
            if ((stalled[0] && (!awvalid || aw_payload!=aw_q)) ||
                (stalled[1] && (!wvalid || w_payload!=w_q)) ||
                (stalled[2] && (!bvalid || b_payload!=b_q)) ||
                (stalled[3] && (!arvalid || ar_payload!=ar_q)) ||
                (stalled[4] && (!rvalid || r_payload!=r_q))) fault<=1;
            stalled<={rvalid&&!rready,arvalid&&!arready,bvalid&&!bready,
                      wvalid&&!wready,awvalid&&!awready};
            aw_q<=aw_payload; w_q<=w_payload; b_q<=b_payload;
            ar_q<=ar_payload; r_q<=r_payload;
            if ((awvalid && !legal_address(aw_payload)) ||
                (arvalid && !legal_address(ar_payload))) fault<=1;
            if (af) begin
                if (aw_count==32'hffffffff) fault<=1;
                else aw_count<=aw_count+1;
                if (aw_open) fault<=1;
                aw_open<=1;
            end
            if (wf) begin
                if (w_count==32'hffffffff) fault<=1;
                else w_count<=w_count+1;
                if (w_beats>=16 || w_payload[16:1]!=16'hffff ||
                    w_payload[0]!=(w_beats==15)) fault<=1;
                if (w_beats<16) w_beats<=w_beats+1;
            end
            // B must follow previously accepted AW and all 16 W beats.
            if (bvalid && (!aw_open || w_beats!=16 || b_payload!=0)) fault<=1;
            if (bf) begin
                if (b_count==32'hffffffff) fault<=1;
                else b_count<=b_count+1;
                if (aw_open && w_beats==16 && b_payload[2]==0 &&
                    !af && !wf) begin aw_open<=0; w_beats<=0; end
                else fault<=1;
            end
            if (arf) begin
                if (ar_count==32'hffffffff) fault<=1;
                else ar_count<=ar_count+1;
                if (r_remaining!=0) fault<=1;
                else r_remaining<=16;
            end
            if (rvalid && (r_remaining==0 || r_payload[131]!=0 ||
                           r_payload[2:1]!=0 ||
                           r_payload[0]!=(r_remaining==1))) fault<=1;
            if (rf) begin
                if (r_count==32'hffffffff) fault<=1;
                else r_count<=r_count+1;
                if (r_remaining!=0 && r_payload[131]==0 && !arf)
                    r_remaining<=r_remaining-1;
                else fault<=1;
            end
        end
    end
endmodule

// Necessary observation-only predicate, NOT sufficient for physical release.
// A real interconnect may transform bursts, buffer transactions, or contain
// unobserved queues. No hidden-empty/physical isolation witness exists here.
module m08_m085_axi_two_cut_observation(
    input wire admission_closed, source_quiet, downstream_quiet,
    input wire source_fault, downstream_fault,
    input wire [159:0] source_counts, downstream_counts,
    output wire observed_quiet
);
    assign observed_quiet=admission_closed && source_quiet && downstream_quiet &&
                          !source_fault && !downstream_fault &&
                          source_counts==downstream_counts;
endmodule
