// Source-only connection of actual read-channel signals to autonomous frame.
module m08_option_b_axi_frame #(
    parameter integer HIDDEN=32,
    parameter integer ENABLE=0,
    parameter [48:0] BASE=49'h7fe00000
)(
    input wire clk,cold_resetn,fault_in,permit,
    input wire frame_valid,
    input wire [31:0] frame_id,
    input wire frame_trace,
    output wire frame_ready,
    input wire load_valid,
    input wire [31:0] load_frame,
    input wire [4:0] load_index,
    input wire [895:0] load_data,
    output wire load_ready,
    output wire [5:0] m_axi_arid,
    output wire [48:0] m_axi_araddr,
    output wire [7:0] m_axi_arlen,
    output wire [2:0] m_axi_arsize,
    output wire [1:0] m_axi_arburst,
    output wire m_axi_arlock,
    output wire [3:0] m_axi_arcache,
    output wire [2:0] m_axi_arprot,
    output wire [3:0] m_axi_arqos,
    output wire m_axi_aruser,m_axi_arvalid,
    input wire m_axi_arready,
    input wire [5:0] m_axi_rid,
    input wire [127:0] m_axi_rdata,
    input wire [1:0] m_axi_rresp,
    input wire m_axi_rlast,m_axi_rvalid,
    output wire m_axi_rready,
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
    wire req_valid,req_ready,rsp_valid,rsp_ready,rsp_error,rsp_last;
    wire [19:0] req_offset;
    wire [4:0] req_beats;
    wire [127:0] rsp_data;
    wire core_fault,core_busy,core_debt,axi_fault,axi_busy,axi_debt,core_frame_ready;
    wire enabled=ENABLE==1 && permit;
    assign frame_ready=enabled && core_frame_ready;
    assign fault=core_fault||axi_fault;
    assign busy=core_busy||axi_busy;
    assign debt=core_debt||axi_debt;
    m08_option_b_burst_frame #(.HIDDEN(HIDDEN)) core(
        .clk(clk),.cold_resetn(cold_resetn),
        .fault_in(fault_in||axi_fault||(!enabled&&(core_busy||frame_valid))),
        .frame_valid(frame_valid&&enabled),.frame_id(frame_id),.frame_trace(frame_trace),.frame_ready(core_frame_ready),
        .load_valid(load_valid),.load_frame(load_frame),.load_index(load_index),.load_data(load_data),.load_ready(load_ready),
        .req_valid(req_valid),.req_ready(req_ready),.req_offset(req_offset),.req_beats(req_beats),
        .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),
        .trace_valid(trace_valid),.trace_ready(trace_ready),.trace_tick(trace_tick),.trace_layer(trace_layer),
        .trace_dest(trace_dest),.trace_mask(trace_mask),.trace_data(trace_data),.trace_last(trace_last),
        .frame_result_valid(frame_result_valid),.frame_result_ready(frame_result_ready),.result_frame(result_frame),
        .result_counts(result_counts),.prediction(prediction),.dropped_hidden(dropped_hidden),
        .fault(core_fault),.busy(core_busy),.debt(core_debt),.logical_accept(logical_accept));
    m08_option_b_axi_read #(.HIDDEN(HIDDEN),.ENABLE(ENABLE),.BASE(BASE)) reader(
        .clk(clk),.cold_resetn(cold_resetn),.permit(enabled),.fault_in(fault_in||core_fault),
        .req_valid(req_valid),.req_ready(req_ready),.req_offset(req_offset),.req_beats(req_beats),
        .rsp_valid(rsp_valid),.rsp_ready(rsp_ready),.rsp_data(rsp_data),.rsp_error(rsp_error),.rsp_last(rsp_last),
        .m_axi_arid(m_axi_arid),.m_axi_araddr(m_axi_araddr),.m_axi_arlen(m_axi_arlen),
        .m_axi_arsize(m_axi_arsize),.m_axi_arburst(m_axi_arburst),.m_axi_arlock(m_axi_arlock),
        .m_axi_arcache(m_axi_arcache),.m_axi_arprot(m_axi_arprot),.m_axi_arqos(m_axi_arqos),
        .m_axi_aruser(m_axi_aruser),.m_axi_arvalid(m_axi_arvalid),.m_axi_arready(m_axi_arready),
        .m_axi_rid(m_axi_rid),.m_axi_rdata(m_axi_rdata),.m_axi_rresp(m_axi_rresp),
        .m_axi_rlast(m_axi_rlast),.m_axi_rvalid(m_axi_rvalid),.m_axi_rready(m_axi_rready),
        .fault(axi_fault),.busy(axi_busy),.debt(axi_debt));
endmodule
