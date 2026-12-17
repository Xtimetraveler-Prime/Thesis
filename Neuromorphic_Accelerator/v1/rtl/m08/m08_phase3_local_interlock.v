// Standalone Phase 3C study. NOT instantiated in the accepted design.
// All inputs except cold reset are synchronous to clk, stable at the edge.
// Fault pulses must be observable at a clk edge. No CDC, clock-loss detector,
// actual AXI controller, PMU witness, or authority to omit LIVE observations.
// start_grant authorizes a NEW local transaction only, never gates existing
// AXI VALID. Completion tracks one abstract debt, not a global drain proof.
module m08_phase3_local_interlock(
    input wire clk, cold_resetn, operational_resetn,
    input wire qualify, cold_cut_ok, authority_live,
    input wire source_fault, downstream_fault, deadline_ok,
    input wire start_req, complete_req, publish_req, result_req,
    input wire [31:0] epoch_in, seq_in,
    input wire bounds_ok, token_ok, response_ok, publication_ok,
    output wire start_grant, publish_grant, result_grant, completion_seen,
    output reg attempted, qualified, fault, outstanding, published, result_taken,
    output reg [7:0] first_cause,
    output reg [31:0] epoch, last_seq, debt_seq
);
    // Requests are edge-sampled pulses. More than one is a protocol fault.
    wire [2:0] requests={2'b0,qualify}+{2'b0,start_req}+
        {2'b0,complete_req}+{2'b0,publish_req}+{2'b0,result_req};
    wire any_new=start_req || publish_req || result_req;
    wire next_seq=last_seq!=32'hffffffff && seq_in==last_seq+32'd1;
    wire same_epoch=epoch_in==epoch;
    wire completion_match=complete_req && outstanding && same_epoch && seq_in==debt_seq;
    wire admission_bad=qualify && (attempted || !cold_cut_ok || !authority_live ||
        !operational_resetn || epoch_in==0 || seq_in!=0);
    wire request_bad=any_new && (!qualified || result_taken ||
        !same_epoch || !next_seq || !bounds_ok || !token_ok ||
        (start_req && (outstanding || published)) ||
        (publish_req && (outstanding || published || !publication_ok)) ||
        (result_req && (!published || outstanding || !publication_ok)));
    wire protocol_bad=requests>1 || admission_bad || request_bad ||
        (complete_req && !completion_match);
    wire reset_loss=qualified && !operational_resetn;
    wire authority_loss=qualified && !authority_live;
    wire deadline_loss=(qualified || qualify) && !deadline_ok;
    wire response_loss=completion_match && !response_ok;
    wire [7:0] causes={1'b0,response_loss,protocol_bad,deadline_loss,
        authority_loss,reset_loss,downstream_fault,source_fault};
    wire unsafe_now=|causes;
    wire live=cold_resetn && qualified && !fault && !unsafe_now &&
        operational_resetn && authority_live && deadline_ok;
    assign start_grant=live && start_req;
    assign publish_grant=live && publish_req;
    assign result_grant=live && result_req;
    // A matching completion retires already-issued abstract debt even after
    // fault. No permission is implied. Ambiguous simultaneous requests cannot
    // retire debt, nor can an unmatched epoch/sequence.
    assign completion_seen=cold_resetn && completion_match && requests==1;
    always @(posedge clk) begin
        if(!cold_resetn) begin
            attempted<=0; qualified<=0; fault<=0; outstanding<=0;
            published<=0; result_taken<=0; first_cause<=0;
            epoch<=0; last_seq<=0; debt_seq<=0;
        end else begin
            if(qualify) attempted<=1;
            if(qualify && !fault && !unsafe_now) begin
                qualified<=1; epoch<=epoch_in;
            end
            if(start_grant) begin
                outstanding<=1; debt_seq<=seq_in; last_seq<=seq_in;
            end
            if(completion_seen) outstanding<=0;
            if(publish_grant) begin published<=1; last_seq<=seq_in; end
            if(result_grant) begin result_taken<=1; last_seq<=seq_in; end
            if(unsafe_now) begin
                fault<=1; attempted<=1;
                if(!fault) first_cause<=causes;
            end
        end
    end
endmodule
