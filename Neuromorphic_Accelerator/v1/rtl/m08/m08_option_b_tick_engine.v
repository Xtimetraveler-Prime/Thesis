// Offline fixed-profile causal engine. Fresh state and constant full-decay
// parameters by construction, no arbitrary initial records. One frame at a
// time; host supplies only external bitmap per tick, never hidden events.
// Exactly specialized full-decay arithmetic; general LIF remains the reference.
// Trace groups and final result are provisional local data, not authenticated
// publication. Any fault invalidates entire frame; no warm fault recovery.
module m08_option_b_tick_engine #(
    parameter integer HIDDEN=32
)(
    input wire clk,cold_resetn,fault_in,
    input wire frame_valid,
    input wire [31:0] frame_id,
    output wire frame_ready,
    input wire tick_valid,
    input wire [31:0] tick_frame,
    input wire [4:0] tick_id,
    input wire [783:0] external_bitmap,
    output wire tick_ready,
    output wire req_valid,
    input wire req_ready,
    output wire [19:0] req_offset,
    input wire rsp_valid,
    output wire rsp_ready,
    input wire [127:0] rsp_data,
    input wire rsp_error,
    output wire trace_valid,
    input wire trace_ready,
    output wire [4:0] trace_tick,
    output wire trace_layer,
    output wire [9:0] trace_dest,
    output wire [15:0] trace_mask,
    output wire [2047:0] trace_data,
    output wire trace_last,
    output wire frame_result_valid,
    input wire frame_result_ready,
    output wire [31:0] result_frame,
    output wire [49:0] result_counts,
    output wire [3:0] prediction,
    output wire [HIDDEN-1:0] dropped_hidden,
    output wire fault,busy,debt
);
    localparam integer HG=(HIDDEN+15)/16;
    localparam [3:0] IDLE=0,CLEAR=1,WAIT_TICK=2,ACC_START=3,
        EXTERNAL=4,PREVIOUS=5,CLOSE=6,UPDATE=7,FINAL=8,FAILED=9,
        CAPTURE=10,CALCULATE=11;
    reg [3:0] state;
    reg [31:0] epoch;
    reg [4:0] next_tick;
    reg [6:0] clear_group;
    reg [9:0] scan;
    reg [783:0] external_saved;
    reg [HIDDEN-1:0] previous_hidden,next_hidden;
    reg [79:0] counts[0:HG];
    reg failed;
    wire acc_start_ready,acc_event_ready,acc_finish_ready,acc_valid,acc_fault,acc_busy;
    wire [511:0] acc_currents;
    wire acc_layer,acc_last;
    wire [9:0] acc_dest;
    wire [15:0] acc_mask;
    reg [511:0] currents;
    reg layer_q,last_q;
    reg [9:0] dest_q;
    reg [15:0] mask_q,fired_q;
    reg [79:0] counts_q;
    reg [2047:0] trace_q;
    wire [2047:0] trace_calc;
    wire bad_frame=state==IDLE && frame_valid && (frame_id==0 || frame_id<=epoch);
    wire bad_tick=state==WAIT_TICK && tick_valid &&
        (tick_frame!=epoch || tick_id!=next_tick || tick_id>=26 ||
         (tick_id==25 && external_bitmap!=0));
    wire unsolicited=rsp_valid && !rsp_ready;
    wire local_bad=fault_in || bad_frame || bad_tick || unsolicited ||
                   !(HIDDEN==32 || HIDDEN==1000);
    wire unsafe_now=failed || acc_fault || local_bad;
    wire scanning=state==EXTERNAL || state==PREVIOUS;
    wire selected=state==EXTERNAL ? external_saved[scan] : previous_hidden[scan];
    wire event_valid=scanning && selected && !unsafe_now;
    wire [6:0] update_group=trace_layer ? HG : trace_dest>>4;
    wire [79:0] updated_counts;
    wire [15:0] fired;
    assign frame_ready=cold_resetn && state==IDLE && !unsafe_now;
    assign tick_ready=cold_resetn && state==WAIT_TICK && !unsafe_now;
    assign trace_valid=cold_resetn && state==UPDATE && !unsafe_now;
    assign trace_layer=layer_q;
    assign trace_dest=dest_q;
    assign trace_mask=mask_q;
    assign trace_last=last_q;
    assign trace_data=trace_valid ? trace_q : 2048'd0;
    assign trace_tick=next_tick;
    assign frame_result_valid=cold_resetn && state==FINAL && !unsafe_now;
    assign result_frame=epoch;
    assign result_counts=frame_result_valid ? counts[HG][49:0] : 50'd0;
    assign dropped_hidden=frame_result_valid ? previous_hidden : {HIDDEN{1'b0}};
    assign fault=failed || acc_fault;
    assign busy=(state!=IDLE && state!=FAILED) || acc_busy;

    m08_option_b_accumulator #(.HIDDEN(HIDDEN)) accumulator(
        .clk(clk),.cold_resetn(cold_resetn),.fault_in(failed || local_bad),
        .start_valid(state==ACC_START && !unsafe_now),.start_ready(acc_start_ready),
        .event_valid(event_valid),.event_layer(state==PREVIOUS),.event_axon(scan),
        .event_ready(acc_event_ready),.finish_valid(state==CLOSE && !unsafe_now),
        .finish_ready(acc_finish_ready),
        .req_valid(req_valid),.req_ready(req_ready),.req_offset(req_offset),
        .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_data(rsp_data),.rsp_error(rsp_error),
        .result_valid(acc_valid),.result_ready(state==CAPTURE && !unsafe_now),
        .result_layer(acc_layer),.result_dest(acc_dest),.result_mask(acc_mask),
        .result_data(acc_currents),.result_last(acc_last),.fault(acc_fault),.busy(acc_busy),.debt(debt));

    genvar lane;
    generate for(lane=0;lane<16;lane=lane+1)begin: arithmetic
        wire signed [31:0] received=currents[32*lane+:32];
        wire signed [23:0] v;
        wire spike;
        m08_option_b_full_decay_lif lif(.received(received),.readout(layer_q),
            .voltage(v),.spike(spike));
        assign fired[lane]=trace_mask[lane] && spike;
        wire [4:0] count=counts[update_group][5*lane+:5]+{4'd0,fired[lane]};
        assign updated_counts[5*lane+:5]=trace_mask[lane] ? count : 5'd0;
        // LE 16-byte observation: received i32, current i32, voltage i32,
        // refractory u16, cumulative count u8, spike u8. Not physical ABI.
        assign trace_calc[128*lane+:128]=trace_mask[lane] ?
            {7'd0,spike,3'd0,count,16'd0,{{8{v[23]}},v},32'd0,received} : 128'd0;
    end endgenerate
    // Compute from the already registered, unmasked final group counts.
    // Capture on the same accepted final readout update as counts[HG].
    // Fault only gates publication/commit, not the comparator tree inputs.
    reg [3:0] prediction_q;
    wire [3:0] prediction_calc;
    m08_option_b_first_argmax argmax(.counts(counts_q[49:0]),.prediction(prediction_calc));
    assign prediction=frame_result_valid ? prediction_q : 4'd0;
    integer j;
    always @(posedge clk)begin
        if(!cold_resetn)begin
            state<=IDLE;epoch<=0;next_tick<=0;clear_group<=0;scan<=0;
            external_saved<=0;previous_hidden<=0;next_hidden<=0;failed<=0;
            currents<=0;layer_q<=0;last_q<=0;dest_q<=0;mask_q<=0;
            trace_q<=0;counts_q<=0;fired_q<=0;prediction_q<=0;
        end else if(unsafe_now)begin
            failed<=1;state<=FAILED;
        end else case(state)
            IDLE:if(frame_valid && frame_ready)begin
                epoch<=frame_id;next_tick<=0;clear_group<=0;
                previous_hidden<=0;next_hidden<=0;state<=CLEAR;
            end
            CLEAR:begin
                counts[clear_group]<=0;
                if(clear_group==HG)state<=WAIT_TICK;
                else clear_group<=clear_group+1'b1;
            end
            WAIT_TICK:if(tick_valid && tick_ready)begin
                external_saved<=external_bitmap;next_hidden<=0;scan<=0;state<=ACC_START;
            end
            ACC_START:if(acc_start_ready)state<=EXTERNAL;
            EXTERNAL:if(!selected || acc_event_ready)begin
                if(scan==783)begin scan<=0;state<=PREVIOUS;end
                else scan<=scan+1'b1;
            end
            PREVIOUS:if(!selected || acc_event_ready)begin
                if(scan==HIDDEN-1)state<=CLOSE;
                else scan<=scan+1'b1;
            end
            CLOSE:if(acc_finish_ready)state<=CAPTURE;
            // Capture one accumulator group and its identity atomically.
            CAPTURE:if(acc_valid)begin
                currents<=acc_currents;layer_q<=acc_layer;dest_q<=acc_dest;
                mask_q<=acc_mask;last_q<=acc_last;state<=CALCULATE;
            end
            // Isolate neural/count logic from the CSR trace mux.
            CALCULATE:begin
                trace_q<=trace_calc;counts_q<=updated_counts;fired_q<=fired;
                state<=UPDATE;
            end
            UPDATE:if(trace_valid && trace_ready)begin
                counts[update_group]<=counts_q;
                if(!trace_layer)
                    for(j=0;j<16;j=j+1)
                        if(trace_mask[j])next_hidden[trace_dest+j]<=fired_q[j];
                if(trace_last)begin
                    previous_hidden<=next_hidden;
                    next_tick<=next_tick+1'b1;
                    if(next_tick==25)begin prediction_q<=prediction_calc;state<=FINAL;end
                    else state<=WAIT_TICK;
                end else state<=CAPTURE;
            end
            FINAL:if(frame_result_valid && frame_result_ready)state<=IDLE;
            default:begin failed<=1;state<=FAILED;end
        endcase
    end
endmodule

// Exact reduction of general signed24 LIF at fresh current=0, refractory=0,
// both decays=4096, bias/reset=0, threshold=32 or 8. Prior voltage is
// completely removed. Q12 round-away removes precisely the entire work.
// Keep saturation even though admitted distinct signed8 axons bound sums
// to [-128000,127000]. General implementation remains unmodified.
module m08_option_b_full_decay_lif(
    input wire signed [31:0] received,
    input wire readout,
    output wire signed [23:0] voltage,
    output wire spike
);
    wire signed [23:0] work=received>32'sd8388607 ? 24'sh7fffff :
                            received< -32'sd8388608 ? 24'sh800000 : received[23:0];
    assign spike=$signed(work)>(readout ? 24'sd8 : 24'sd32);
    assign voltage=spike ? 24'sd0 : work;
endmodule

// Balanced first-argmax of ten unsigned five-bit counts. Left subtree
// always contains lower class indices; ties deliberately choose the left.
module m08_option_b_first_argmax(input wire [49:0] counts,output wire [3:0] prediction);
    function [8:0] pick;
        input [8:0] a,b;
        begin pick=a[8:4]>=b[8:4]?a:b;end
    endfunction
    wire [8:0] p01=pick({counts[4:0],4'd0},{counts[9:5],4'd1});
    wire [8:0] p23=pick({counts[14:10],4'd2},{counts[19:15],4'd3});
    wire [8:0] p45=pick({counts[24:20],4'd4},{counts[29:25],4'd5});
    wire [8:0] p67=pick({counts[34:30],4'd6},{counts[39:35],4'd7});
    wire [8:0] p89=pick({counts[44:40],4'd8},{counts[49:45],4'd9});
    wire [8:0] p03=pick(p01,p23);
    wire [8:0] p47=pick(p45,p67);
    wire [8:0] p07=pick(p03,p47);
    wire [8:0] p09=pick(p07,p89);
    assign prediction=p09[3:0];
endmodule
