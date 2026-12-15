// Offline frame submission: one header then 25 sequential padded bitmap rows.
// No host tick command, no supplied hidden spikes; drain generated locally.
// Rows are captured before launching any weight reads. No authentication,
// physical DMA, AXI or CDC. Trace/result remain provisional until integrated
// lifetime authority. On fault, invalidate frame and retain reader debt.
module m08_option_b_frame_engine #(
    parameter integer HIDDEN=32
)(
    input wire clk,cold_resetn,fault_in,
    input wire frame_valid,
    input wire [31:0] frame_id,
    input wire frame_trace,
    output wire frame_ready,
    input wire load_valid,
    input wire [31:0] load_frame,
    input wire [4:0] load_index,
    input wire [895:0] load_data,
    output wire load_ready,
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
    localparam [2:0] IDLE=0,LOAD=1,START=2,RUN=3,FAILED=4;
    reg [2:0] state;
    reg [31:0] epoch;
    reg [4:0] loaded;
    reg [5:0] issued;
    reg trace_enabled,failed;
    reg [783:0] bitmaps[0:24];
    reg [783:0] bitmap_q;
    reg bitmap_pending;
    wire core_frame_ready,core_tick_ready,core_trace_valid,core_result_valid;
    wire core_fault,core_busy;
    wire [31:0] core_result_frame;
    wire [49:0] core_counts;
    wire [3:0] core_prediction;
    wire [HIDDEN-1:0] core_dropped;
    wire [2047:0] core_trace_data;
    wire bad_header=state==IDLE && frame_valid && (frame_id==0 || frame_id<=epoch);
    wire bad_load=state==LOAD && load_valid &&
        (load_frame!=epoch || load_index!=loaded || load_index>=25 || load_data[895:784]!=0);
    wire bad_result=core_result_valid && (state!=RUN || issued!=26 || core_result_frame!=epoch);
    // Child result validation must not feed back into the child's offers.
    // Its result-valid depends on child input validation. Keep publication
    // and sequential fault latching strict, but break that combinational loop.
    wire issue_bad=fault_in || bad_header || bad_load ||
                   !(HIDDEN==32 || HIDDEN==1000);
    wire issue_unsafe=failed || issue_bad || core_fault;
    wire unsafe_now=issue_unsafe || bad_result;
    assign frame_ready=cold_resetn && state==IDLE && !unsafe_now;
    assign load_ready=cold_resetn && state==LOAD && !unsafe_now;
    assign trace_valid=state==RUN && trace_enabled && core_trace_valid && !unsafe_now;
    assign trace_data=trace_valid ? core_trace_data : 2048'd0;
    assign frame_result_valid=cold_resetn && state==RUN && core_result_valid && !unsafe_now;
    assign result_frame=core_result_frame;
    assign result_counts=frame_result_valid ? core_counts : 50'd0;
    assign prediction=frame_result_valid ? core_prediction : 4'd0;
    assign dropped_hidden=frame_result_valid ? core_dropped : {HIDDEN{1'b0}};
    assign fault=failed || core_fault;
    assign busy=(state!=IDLE && state!=FAILED) || core_busy;
    wire tick_offer=state==RUN && bitmap_pending && issued<26 && !issue_unsafe;

    m08_option_b_tick_engine #(.HIDDEN(HIDDEN)) core(
        .clk(clk),.cold_resetn(cold_resetn),.fault_in(failed || fault_in || bad_header || bad_load),
        .frame_valid(state==START && !issue_unsafe),.frame_id(epoch),.frame_ready(core_frame_ready),
        .tick_valid(tick_offer),.tick_frame(epoch),.tick_id(issued[4:0]),
        .external_bitmap(bitmap_q),.tick_ready(core_tick_ready),
        .req_valid(req_valid),.req_ready(req_ready),.req_offset(req_offset),
        .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_data(rsp_data),.rsp_error(rsp_error),
        .trace_valid(core_trace_valid),.trace_ready(state==RUN && !unsafe_now && (!trace_enabled || trace_ready)),
        .trace_tick(trace_tick),.trace_layer(trace_layer),.trace_dest(trace_dest),.trace_mask(trace_mask),
        .trace_data(core_trace_data),.trace_last(trace_last),
        .frame_result_valid(core_result_valid),.frame_result_ready(frame_result_valid && frame_result_ready),
        .result_frame(core_result_frame),.result_counts(core_counts),.prediction(core_prediction),
        .dropped_hidden(core_dropped),.fault(core_fault),.busy(core_busy),.debt(debt));

    always @(posedge clk)begin
        if(!cold_resetn)begin
            state<=IDLE;epoch<=0;loaded<=0;issued<=0;trace_enabled<=0;failed<=0;
            bitmap_pending<=0;bitmap_q<=0;
        end else if(unsafe_now)begin
            state<=FAILED;failed<=1;
        end else case(state)
            IDLE:if(frame_valid && frame_ready)begin
                epoch<=frame_id;loaded<=0;issued<=0;trace_enabled<=frame_trace;state<=LOAD;
                bitmap_pending<=0;
            end
            LOAD:if(load_valid && load_ready)begin
                bitmaps[loaded]<=load_data[783:0];
                if(loaded==24)state<=START;
                else loaded<=loaded+1'b1;
            end
            START:if(core_frame_ready)state<=RUN;
            RUN:begin
                // Register the next bitmap before offering it. No more than
                // one pending tick; stable through child backpressure.
                if(!bitmap_pending && issued<26)begin
                    bitmap_q<=issued<25 ? bitmaps[issued] : 784'd0;
                    bitmap_pending<=1;
                end
                if(tick_offer && core_tick_ready)begin
                    issued<=issued+1'b1;bitmap_pending<=0;
                end
                if(frame_result_valid && frame_result_ready)state<=IDLE;
            end
            default:begin state<=FAILED;failed<=1;end
        endcase
    end
endmodule
