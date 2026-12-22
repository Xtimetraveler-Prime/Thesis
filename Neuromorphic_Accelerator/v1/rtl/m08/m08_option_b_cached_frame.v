// Same accepted frame/compute engine, with a bounded immutable read cache.
module m08_option_b_cached_frame #(
    parameter integer HIDDEN=32,
    parameter integer INPUT_LINES=(HIDDEN==32?2048:4096)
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
    output wire fault,busy,debt,
    output wire logical_accept
);
    wire u_req_valid,u_req_ready,u_rsp_valid,u_rsp_ready,u_rsp_error;
    wire [19:0] u_req_offset;
    wire [127:0] u_rsp_data;
    wire core_fault,core_busy,core_debt,cache_fault,cache_busy,cache_debt;
    // Unsolicited external response blocks publication at the same edge.
    wire external_bad=rsp_valid&&!rsp_ready;
    assign fault=core_fault||cache_fault;
    assign busy=core_busy||cache_busy;
    assign debt=core_debt||cache_debt;
    assign logical_accept=u_req_valid&&u_req_ready;
    m08_option_b_frame_engine #(.HIDDEN(HIDDEN)) core(
        .clk(clk),.cold_resetn(cold_resetn),.fault_in(fault_in||cache_fault||external_bad),
        .frame_valid(frame_valid),.frame_id(frame_id),.frame_trace(frame_trace),.frame_ready(frame_ready),
        .load_valid(load_valid),.load_frame(load_frame),.load_index(load_index),.load_data(load_data),.load_ready(load_ready),
        .req_valid(u_req_valid),.req_ready(u_req_ready),.req_offset(u_req_offset),
        .rsp_valid(u_rsp_valid),.rsp_ready(u_rsp_ready),.rsp_data(u_rsp_data),.rsp_error(u_rsp_error),
        .trace_valid(trace_valid),.trace_ready(trace_ready),.trace_tick(trace_tick),.trace_layer(trace_layer),
        .trace_dest(trace_dest),.trace_mask(trace_mask),.trace_data(trace_data),.trace_last(trace_last),
        .frame_result_valid(frame_result_valid),.frame_result_ready(frame_result_ready),
        .result_frame(result_frame),.result_counts(result_counts),.prediction(prediction),.dropped_hidden(dropped_hidden),
        .fault(core_fault),.busy(core_busy),.debt(core_debt));
    m08_option_b_weight_cache #(.HIDDEN(HIDDEN),.INPUT_LINES(INPUT_LINES)) cache(
        .clk(clk),.cold_resetn(cold_resetn),.fault_in(fault_in||core_fault),
        .u_req_valid(u_req_valid),.u_req_ready(u_req_ready),.u_req_offset(u_req_offset),
        .u_rsp_valid(u_rsp_valid),.u_rsp_ready(u_rsp_ready),.u_rsp_data(u_rsp_data),.u_rsp_error(u_rsp_error),
        .d_req_valid(req_valid),.d_req_ready(req_ready),.d_req_offset(req_offset),
        .d_rsp_valid(rsp_valid),.d_rsp_ready(rsp_ready),.d_rsp_data(rsp_data),.d_rsp_error(rsp_error),
        .fault(cache_fault),.busy(cache_busy),.debt(cache_debt));
endmodule
