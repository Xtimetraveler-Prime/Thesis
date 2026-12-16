// Offline Option B: 16 signed destination banks, one reader, one tick.
// Caller supplies DISTINCT external / prior-hidden events; causality, frame
// tokens and authority are integration obligations, not proved by this unit.
// All int8 weights, at most 1000 distinct sources per layer: sum magnitude
// <=128000, fits signed18. Public results remain signed32; no saturation
// until the neural update. Track A retains its original signed32 storage.
// Results are provisional, not an authenticated publication. Fault cancels
// results; the reader retains any presented or accepted memory obligation.
// No AXI/CDC, no warm reset or release. One clock, genuine cold reset only.
module m08_option_b_accumulator #(
    parameter integer HIDDEN=32
)(
    input wire clk,cold_resetn,fault_in,
    input wire start_valid,
    output wire start_ready,
    input wire event_valid,event_layer,
    input wire [9:0] event_axon,
    output wire event_ready,
    input wire finish_valid,
    output wire finish_ready,
    output wire req_valid,
    input wire req_ready,
    output wire [19:0] req_offset,
    input wire rsp_valid,
    output wire rsp_ready,
    input wire [127:0] rsp_data,
    input wire rsp_error,
    output wire result_valid,
    input wire result_ready,
    output wire result_layer,
    output wire [9:0] result_dest,
    output wire [15:0] result_mask,
    output reg [511:0] result_data,
    output wire result_last,
    output wire fault,busy,debt
);
    localparam integer HG=(HIDDEN+15)/16;
    localparam integer GROUPS=HG+1;
    localparam [2:0] IDLE=0,CLEAR=1,ACCEPT=2,ROW=3,RESULT=4,FAILED=5,
                     RMW=6,RESULT_READ=7;
    reg [2:0] state;
    reg [6:0] group_index;
    reg [783:0] seen_input;
    reg [HIDDEN-1:0] seen_hidden;
    reg active_layer,failed;
    // Every accepted source is distinct per layer, and a row is retired
    // before accepting the next. Any partial sum of signed8 contributions
    // is in [-128000,127000], inside signed18 [-131072,131071].
    // Narrow only the scaled bank; keep the compact arithmetic width.
    localparam integer SUM_BITS=(HIDDEN==1000)?18:32;
    reg signed [SUM_BITS-1:0] sums [0:15][0:GROUPS-1];
    // Compact profile retains its accepted validity-qualified implementation.
    // Scaled storage instead uses an explicit single-port read/commit sequence
    // with one real clear per group. No asynchronous RAM feedback or validity
    // mux is used for scaled arithmetic.
    reg [GROUPS-1:0] group_valid;
    wire reader_ready,reader_valid,reader_last,reader_fault,reader_busy;
    wire [127:0] reader_data;
    wire [15:0] reader_mask;
    wire [9:0] reader_dest;
    wire event_bad=event_layer ?
        (event_axon>=HIDDEN || seen_hidden[event_axon]) :
        (event_axon>=784 || seen_input[event_axon]);
    wire bad_event=state==ACCEPT && event_valid &&
                  (event_bad || finish_valid);
    wire unsafe_now=failed || reader_fault || fault_in ||
                    !(HIDDEN==32 || HIDDEN==1000) || bad_event ||
                    (HIDDEN==1000 && rsp_valid && !rsp_ready);
    wire reader_launch=state==ACCEPT && event_valid && !finish_valid && !unsafe_now;
    wire consume=state==ROW && !unsafe_now;
    wire [6:0] write_group=active_layer ? HG : (reader_dest>>4);
    reg [5:0] rmw_group;
    reg [15:0] rmw_mask;
    reg [127:0] rmw_weights;
    reg rmw_last;
    // All scaled reads and writes share ONE address. Read and write are
    // mutually exclusive; read_q holds through a write and a stalled result.
    // The reader may begin its next request while the previous beat commits;
    // it cannot hand off another beat until we return to ROW.
    wire bank_read=HIDDEN==1000 && cold_resetn && !unsafe_now &&
                   ((state==ROW && reader_valid) || state==RESULT_READ);
    wire bank_write=HIDDEN==1000 && cold_resetn && !unsafe_now &&
                    (state==CLEAR || state==RMW);
    wire [5:0] bank_addr=state==RMW ? rmw_group :
                         state==ROW ? write_group[5:0] : group_index[5:0];
    wire [511:0] scaled_values;
    assign fault=failed || reader_fault;
    assign busy=(state!=IDLE && state!=FAILED) || reader_busy;
    assign start_ready=cold_resetn && state==IDLE && !unsafe_now;
    assign event_ready=cold_resetn && state==ACCEPT && reader_ready &&
                       !finish_valid && !unsafe_now;
    assign finish_ready=cold_resetn && state==ACCEPT && reader_ready &&
                        !event_valid && !unsafe_now;
    assign result_valid=cold_resetn && state==RESULT && !unsafe_now;
    assign result_layer=group_index==HG;
    assign result_dest=result_layer ? 10'd0 : (group_index*16);
    assign result_mask=result_layer ? 16'h03ff :
        ((group_index==HG-1 && HIDDEN%16!=0) ? (16'hffff>>(16-HIDDEN%16)) : 16'hffff);
    assign result_last=result_layer;
    integer i,j;
    always @* begin
        result_data=0;
        if(state==RESULT && !unsafe_now)
            for(j=0;j<16;j=j+1)
                if(result_mask[j])begin
                    if(HIDDEN==1000)result_data[32*j+:32]=scaled_values[32*j+:32];
                    else if(group_valid[group_index])result_data[32*j+:32]=
                        {{(32-SUM_BITS){sums[j][group_index][SUM_BITS-1]}},sums[j][group_index]};
                end
    end

    m08_option_b_weight_reader #(.HIDDEN(HIDDEN)) reader(
        .clk(clk),.cold_resetn(cold_resetn),.fault_in(failed || fault_in || bad_event),
        .row_valid(reader_launch),.row_ready(reader_ready),
        .row_layer(event_layer),.row_axon(event_axon),
        .req_valid(req_valid),.req_ready(req_ready),.req_offset(req_offset),
        .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_data(rsp_data),.rsp_error(rsp_error),
        .out_valid(reader_valid),.out_ready(consume),.out_data(reader_data),
        .out_mask(reader_mask),.out_dest(reader_dest),.out_last(reader_last),
        .fault(reader_fault),.busy(reader_busy),.debt(debt));

    genvar lane;
    generate if(HIDDEN==1000)begin: scaled_storage
        for(lane=0;lane<16;lane=lane+1)begin: bank
            // Each lane is a 64-word signed18 single-port synchronous RAM.
            // Clear at tick start using the same write port; no RAM reset.
            // Prefer BRAM over the former inferred asynchronous LUTRAM RMW.
            (* ram_style = "block" *) reg signed [SUM_BITS-1:0] mem [0:GROUPS-1];
            reg signed [SUM_BITS-1:0] read_q;
            wire signed [SUM_BITS-1:0] delta=
                $signed({{(SUM_BITS-8){rmw_weights[8*lane+7]}},rmw_weights[8*lane+:8]});
            wire signed [SUM_BITS-1:0] write_value=state==CLEAR ?
                {SUM_BITS{1'b0}} : read_q+delta;
            always @(posedge clk)begin
                if(bank_write && (state==CLEAR || rmw_mask[lane]))
                    mem[bank_addr]<=write_value;
                else if(bank_read)
                    read_q<=mem[bank_addr];
            end
            assign scaled_values[32*lane+:32]=
                {{(32-SUM_BITS){read_q[SUM_BITS-1]}},read_q};
        end
    end else begin: compact_storage
        assign scaled_values=0;
        // The accepted compact feedback path remains unchanged.
        always @(posedge clk) begin
            if(cold_resetn && reader_valid && consume)
                for(i=0;i<16;i=i+1)
                    if(reader_mask[i])
                        sums[i][write_group]<=
                            (group_valid[write_group] ? sums[i][write_group] : {SUM_BITS{1'b0}})+
                            $signed({{(SUM_BITS-8){reader_data[8*i+7]}},reader_data[8*i+:8]});
        end
    end endgenerate

    always @(posedge clk) begin
        if(!cold_resetn)begin
            state<=IDLE;failed<=0;group_index<=0;seen_input<=0;seen_hidden<=0;active_layer<=0;
            group_valid<=0; // Raw storage intentionally not reset.
            rmw_group<=0;rmw_mask<=0;rmw_weights<=0;rmw_last<=0;
        end else if(unsafe_now)begin
            failed<=1;state<=FAILED;
        end else case(state)
            IDLE:if(start_valid && start_ready)begin
                seen_input<=0;seen_hidden<=0;group_index<=0;group_valid<=0;state<=CLEAR;
            end
            CLEAR:begin
                if(group_index==GROUPS-1)begin group_index<=0;state<=ACCEPT;end
                else group_index<=group_index+1'b1;
            end
            ACCEPT:begin
                if(event_valid && event_ready)begin
                    if(event_layer)seen_hidden[event_axon]<=1;
                    else seen_input[event_axon]<=1;
                    active_layer<=event_layer;state<=ROW;
                end else if(finish_valid && finish_ready)begin
                    group_index<=0;state<=HIDDEN==1000 ? RESULT_READ : RESULT;
                end
            end
            ROW:if(reader_valid && consume)begin
                if(HIDDEN==1000)begin
                    // Read the prior sum on this edge and latch the exact
                    // beat identity. Commit on a later, separately gated edge.
                    rmw_group<=write_group[5:0];rmw_mask<=reader_mask;
                    rmw_weights<=reader_data;rmw_last<=reader_last;state<=RMW;
                end else begin
                    group_valid[write_group]<=1'b1;
                    if(reader_last)state<=ACCEPT;
                end
            end
            RMW:begin
                // !unsafe_now is required for both the physical write and
                // retirement. No stale or fault-cancelled result can escape.
                if(rmw_last)state<=ACCEPT;
                else state<=ROW;
            end
            RESULT_READ:state<=RESULT;
            RESULT:if(result_valid && result_ready)begin
                if(result_last)state<=IDLE;
                else begin
                    group_index<=group_index+1'b1;
                    if(HIDDEN==1000)state<=RESULT_READ;
                end
            end
            default:begin failed<=1;state<=FAILED;end
        endcase
    end
endmodule
