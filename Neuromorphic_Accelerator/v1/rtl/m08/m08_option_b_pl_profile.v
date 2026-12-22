// Passive frame attribution, single clock, no feedback into accelerator.
// Boundary: after header handshake, through cycle before first result offer.
// Counters are provisional; only visible while matching result is offered.
// No CSR, DMA, publication, authority, debt or lifetime decision.
module m08_option_b_pl_profile #(
    parameter integer WIDTH=32
)(
    input wire clk,cold_resetn,observe_fault,
    input wire start,
    input wire [31:0] start_epoch,
    input wire result_valid,result_ready,
    input wire [31:0] result_epoch,
    input wire [4:0] phase,
    input wire [11:0] events,
    output wire profile_valid,
    output reg profile_error,
    output wire [31:0] profile_epoch,
    output wire [31*WIDTH-1:0] profile_counts
);
    reg active,complete;
    reg [31:0] epoch;
    reg [WIDTH-1:0] total;
    reg [WIDTH-1:0] phases[0:17];
    reg [WIDTH-1:0] nested[0:11];
    integer i;
    assign profile_valid=cold_resetn && complete && !profile_error &&
        !observe_fault && result_valid && result_epoch==epoch;
    assign profile_epoch=profile_valid ? epoch : 32'd0;
    assign profile_counts[0+:WIDTH]=profile_valid ? total : {WIDTH{1'b0}};
    genvar g;
    generate
        for(g=0;g<18;g=g+1)begin: phase_words
            assign profile_counts[(g+1)*WIDTH+:WIDTH]=profile_valid ? phases[g] : {WIDTH{1'b0}};
        end
        for(g=0;g<12;g=g+1)begin: nested_words
            assign profile_counts[(g+19)*WIDTH+:WIDTH]=profile_valid ? nested[g] : {WIDTH{1'b0}};
        end
    endgenerate
    always @(posedge clk)begin
        if(!cold_resetn)begin
            active<=0;complete<=0;epoch<=0;total<=0;profile_error<=0;
            for(i=0;i<18;i=i+1)phases[i]<=0;
            for(i=0;i<12;i=i+1)nested[i]<=0;
        end else if(observe_fault || profile_error ||
                    (start && (active || complete || start_epoch==0 || start_epoch<=epoch || result_valid)) ||
                    (result_valid && (!active && !complete || result_epoch!=epoch)) ||
                    (complete && !result_valid) ||
                    (active && !result_valid && (phase>=18 || (&total))))begin
            // Total bounds every subset counter: no individual count can
            // wrap before total. Invalid observation never stalls work.
            active<=0;complete<=0;profile_error<=1;
        end else if(start)begin
            active<=1;complete<=0;epoch<=start_epoch;total<=0;
            for(i=0;i<18;i=i+1)phases[i]<=0;
            for(i=0;i<12;i=i+1)nested[i]<=0;
        end else if(result_valid)begin
            // First offer is excluded, as are all result-hold cycles.
            // Immediate ACK produces no externally visible snapshot.
            active<=0;complete<=!result_ready;
        end else if(active)begin
            total<=total+1'b1;
            for(i=0;i<18;i=i+1)
                if(phase==i)phases[i]<=phases[i]+1'b1;
            for(i=0;i<12;i=i+1)
                if(events[i])nested[i]<=nested[i]+1'b1;
        end
    end
endmodule
