// M08.5.3 source candidate: time-multiplexed full-decay lanes and two resident banks.
// Command interface is a synchronous pulse protocol, NOT AXI. No DDR or owner authority.
// Only committed banks are externally readable. All groups of a tick must succeed
// before the bank-select/epoch/tick publication. Trace has no feedback into evolution.
module m08_application_resident_scheduler #(
    parameter integer HIDDEN=32, OUTPUTS=10, LANES=8, TRACE=1,
    parameter integer GROUPS=(HIDDEN+OUTPUTS+LANES-1)/LANES
)(
    input wire clk, resetn,
    input wire cmd_valid,
    input wire [1:0] cmd_op, // 1 BEGIN, 2 CONFIG, 3 CURRENT
    input wire [31:0] cmd_frame,
    input wire [4:0] cmd_tick,
    input wire [15:0] cmd_group, cmd_lanes,
    input wire [256*LANES-1:0] cmd_records,
    input wire [64*LANES-1:0] cmd_currents,
    output wire ready,
    output reg fault, frame_admitted, tick_done, frame_done,
    output reg snapshot_valid,
    output reg [31:0] snapshot_frame,
    output reg [4:0] snapshot_tick, // number of completed ticks; 0 = fresh frame
    input wire rd_req,
    input wire [15:0] rd_group,
    output reg rd_valid,
    output reg [31:0] rd_frame,
    output reg [4:0] rd_tick,
    output reg [15:0] rd_lanes,
    output reg [6*LANES-1:0] rd_live, // per lane {spike,count[4:0]}
    output reg [24*LANES-1:0] rd_trace
);
    localparam integer N=HIDDEN+OUTPUTS;
    localparam IDLE=2'd0, ADMIT=2'd1, RUN=2'd2, FAILED=2'd3;
    reg [1:0] phase;
    reg bank, pending;
    reg [31:0] epoch;
    reg [4:0] expected_tick;
    reg [15:0] expected_group;
    reg [6*LANES-1:0] live0[0:GROUPS-1], live1[0:GROUPS-1];
    reg [24*LANES-1:0] trace0[0:GROUPS-1], trace1[0:GROUPS-1];
    reg [6*LANES-1:0] old_live;
    reg [64*LANES-1:0] sums;
    reg [15:0] work_group;
    wire [6*LANES-1:0] next_live;
    wire [24*LANES-1:0] next_trace;
    wire [LANES-1:0] record_ok, ingress_ok;
    function [15:0] lane_count;
        input [15:0] group;
        integer remaining;
        begin
            remaining=N-group*LANES;
            lane_count=(remaining<=0)?0:((remaining<LANES)?remaining:LANES);
        end
    endfunction
    // Geometry is elaboration-time only; never reinterpret a live memory bank.
    localparam GEOMETRY_OK=(HIDDEN>0 && OUTPUTS==10 && LANES>0 && LANES<=64 &&
                            N<=65535 && GROUPS==(N+LANES-1)/LANES && (TRACE==0 || TRACE==1));
    assign ready=!fault && !pending;
    genvar i;
    generate for(i=0;i<LANES;i=i+1)begin: lane
        wire [31:0] ingress_neuron=cmd_group*LANES+i;
        wire [31:0] work_neuron=work_group*LANES+i;
        wire [31:0] th=(ingress_neuron<HIDDEN)?32'd32:32'd8;
        wire [255:0] record=cmd_records[i*256+:256];
        wire signed [63:0] current=$signed(cmd_currents[i*64+:64]);
        assign record_ok[i]=(ingress_neuron<N)?
            (record=={32'h10001000,32'd0,32'd0,th,128'd0}):(record==0);
        // Zero padding, no hidden-to-readout at tick 0, no external input at drain.
        assign ingress_ok[i]=(ingress_neuron>=N ||
            (cmd_tick==0 && ingress_neuron>=HIDDEN) ||
            (cmd_tick==25 && ingress_neuron<HIDDEN))?(current==0):1'b1;
        wire signed [63:0] sum=$signed(sums[i*64+:64]);
        wire signed [63:0] threshold=(work_neuron<HIDDEN)?64'sd32:64'sd8;
        wire fired=(sum>threshold);
        wire signed [23:0] clipped=(sum>64'sd8388607)?24'sh7fffff:
                                    (sum< -64'sd8388608)?24'sh800000:sum[23:0];
        wire [4:0] count=old_live[i*6+:5]+{4'd0,fired};
        assign next_live[i*6+:6]=(work_neuron<N)?{fired,count}:6'd0;
        assign next_trace[i*24+:24]=(TRACE && work_neuron<N && !fired)?clipped:24'd0;
    end endgenerate

    // Synchronous diagnostic/host read of the pre-edge committed snapshot.
    // A read coincident with a commit returns the OLD frame/tick tag and bank.
    // On fault the last committed snapshot remains readable for diagnosis only.
    always @(posedge clk)begin
        if(!resetn)begin
            rd_valid<=0;rd_frame<=0;rd_tick<=0;rd_lanes<=0;rd_live<=0;rd_trace<=0;
        end else begin
            rd_valid<=0;
            if(rd_req)begin
                rd_frame<=0;rd_tick<=0;rd_lanes<=0;rd_live<=0;rd_trace<=0;
                if(snapshot_valid && rd_group<GROUPS)begin
                    rd_valid<=1;rd_frame<=snapshot_frame;rd_tick<=snapshot_tick;
                    rd_lanes<=lane_count(rd_group);
                    rd_live<=bank?live1[rd_group]:live0[rd_group];
                    if(TRACE)rd_trace<=bank?trace1[rd_group]:trace0[rd_group];
                end
            end
        end
    end
    always @(posedge clk)begin
        if(!resetn)begin
            phase<=IDLE;bank<=0;pending<=0;epoch<=0;expected_tick<=0;expected_group<=0;
            old_live<=0;sums<=0;work_group<=0;
            fault<=0;frame_admitted<=0;tick_done<=0;frame_done<=0;
            snapshot_valid<=0;snapshot_frame<=0;snapshot_tick<=0;
            // No bulk RAM reset: admission overwrites EVERY word of the scratch bank
            // before exposing it. No uninitialized bank can be read as valid.
        end else begin
            frame_admitted<=0;tick_done<=0;frame_done<=0;
            if(!fault)begin
                if(pending)begin
                    if(cmd_valid)begin // overlap: discard pending work, no bank swap
                        fault<=1;phase<=FAILED;pending<=0;
                    end else begin
                        if(bank)begin
                            live0[work_group]<=next_live;
                            if(TRACE)trace0[work_group]<=next_trace;
                        end else begin
                            live1[work_group]<=next_live;
                            if(TRACE)trace1[work_group]<=next_trace;
                        end
                        pending<=0;
                        if(work_group==GROUPS-1)begin
                            bank<=!bank;snapshot_tick<=expected_tick+5'd1;
                            expected_tick<=expected_tick+5'd1;expected_group<=0;tick_done<=1;
                            if(expected_tick==25)begin phase<=IDLE;frame_done<=1;end
                        end else expected_group<=expected_group+16'd1;
                    end
                end else if(cmd_valid)begin
                    case(cmd_op)
                        2'd1:begin
                            if(!GEOMETRY_OK || phase!=IDLE || cmd_frame==0 || cmd_frame<=epoch ||
                               cmd_tick!=0 || cmd_group!=0 || cmd_lanes!=0 ||
                               cmd_records!=0 || cmd_currents!=0)begin fault<=1;phase<=FAILED;end
                            else begin
                                epoch<=cmd_frame;expected_tick<=0;expected_group<=0;phase<=ADMIT;
                            end
                        end
                        2'd2:begin
                            if(phase!=ADMIT || cmd_frame!=epoch || cmd_tick!=0 ||
                               cmd_group>=GROUPS || cmd_group!=expected_group ||
                               cmd_lanes!=lane_count(cmd_group) || record_ok!={LANES{1'b1}} ||
                               cmd_currents!=0)begin fault<=1;phase<=FAILED;end
                            else begin
                                if(bank)begin
                                    live0[cmd_group]<=0;if(TRACE)trace0[cmd_group]<=0;
                                end else begin
                                    live1[cmd_group]<=0;if(TRACE)trace1[cmd_group]<=0;
                                end
                                if(cmd_group==GROUPS-1)begin
                                    bank<=!bank;snapshot_frame<=epoch;snapshot_tick<=0;
                                    snapshot_valid<=1;frame_admitted<=1;expected_group<=0;phase<=RUN;
                                end else expected_group<=expected_group+16'd1;
                            end
                        end
                        2'd3:begin
                            if(phase!=RUN || cmd_frame!=epoch || cmd_tick!=expected_tick ||
                               cmd_tick>=26 || cmd_group>=GROUPS || cmd_group!=expected_group ||
                               cmd_lanes!=lane_count(cmd_group) || cmd_records!=0 ||
                               ingress_ok!={LANES{1'b1}})begin fault<=1;phase<=FAILED;end
                            else begin
                                // One registered read from committed bank per group.
                                old_live<=bank?live1[cmd_group]:live0[cmd_group];
                                sums<=cmd_currents;work_group<=cmd_group;pending<=1;
                            end
                        end
                        default:begin fault<=1;phase<=FAILED;end
                    endcase
                end
            end
        end
    end
endmodule
