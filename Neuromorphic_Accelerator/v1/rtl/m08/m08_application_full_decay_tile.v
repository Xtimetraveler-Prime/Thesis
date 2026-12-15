// Source-only parallel full-decay tile. No AXI, scheduler, or physical authority.
// Each lane has a fixed role; verify actual fresh NPA1 record at frame admission.
// Thereafter only counts and frame/tick identity persist. Voltage is observation only.
// A complete tile commits atomically on a valid tick; no work on a rejected tick.
module m08_application_full_decay_tile #(
    parameter integer LANES=7,
    parameter integer HIDDEN_LANES=7
)(
    input wire clk, resetn, frame_start, tick_start,
    input wire [31:0] frame_id,
    input wire [4:0] tick,
    input wire [256*LANES-1:0] initial_records,
    input wire [64*LANES-1:0] received,
    output reg active, done, fault,
    output reg [LANES-1:0] spikes,
    output reg [5*LANES-1:0] counts,
    output reg [24*LANES-1:0] voltages,
    output reg [4:0] next_tick
);
    reg [31:0] epoch;
    wire [LANES-1:0] admitted, fired;
    wire [24*LANES-1:0] observed_voltage;
    wire [5*LANES-1:0] updated_counts;
    genvar i;
    generate for(i=0;i<LANES;i=i+1)begin: lane
        localparam signed [63:0] THRESHOLD=(i<HIDDEN_LANES)?64'sd32:64'sd8;
        // Record: initial current, voltage, refractory state/config, count,
        // threshold, bias, reset, decays. Require a genuinely fresh frame.
        wire [255:0] record=initial_records[i*256+:256];
        assign admitted[i]=record=={32'h10001000,32'd0,32'd0,
                                    THRESHOLD[31:0],128'd0};
        wire signed [63:0] sum=$signed(received[i*64+:64]);
        wire signed [23:0] work=(sum>64'sd8388607)?24'sh7fffff:
                                (sum< -64'sd8388608)?24'sh800000:sum[23:0];
        assign fired[i]=sum>THRESHOLD;
        assign observed_voltage[i*24+:24]=fired[i]?24'd0:work;
        assign updated_counts[i*5+:5]=counts[i*5+:5]+{4'd0,fired[i]};
    end endgenerate
    always @(posedge clk)begin
        if(!resetn)begin
            active<=0;done<=0;fault<=0;epoch<=0;next_tick<=0;
            spikes<=0;counts<=0;voltages<=0;
        end else begin
            done<=0;
            if(!fault)begin
                if(frame_start && tick_start)begin fault<=1;active<=0;end
                else if(frame_start)begin
                    if(active || frame_id==0 || frame_id<=epoch || tick!=0 ||
                       HIDDEN_LANES<0 || HIDDEN_LANES>LANES || LANES<1 ||
                       admitted!={LANES{1'b1}})begin fault<=1;active<=0;end
                    else begin
                        epoch<=frame_id;active<=1;next_tick<=0;
                        spikes<=0;counts<=0;voltages<=0;
                    end
                end else if(tick_start)begin
                    if(!active || frame_id!=epoch || tick!=next_tick || tick>=26)
                        begin fault<=1;active<=0;end
                    else begin
                        spikes<=fired;counts<=updated_counts;voltages<=observed_voltage;
                        next_tick<=tick+5'd1;done<=1;
                        if(tick==25)active<=0;
                    end
                end
            end
        end
    end
endmodule
