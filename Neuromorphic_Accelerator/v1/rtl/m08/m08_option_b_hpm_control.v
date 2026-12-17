`timescale 1ns/1ps
// NBC1 Option B HPM source composition. Preserves secure/normal demux,
// master filters, retained responses and downstream observation from Test4.
// No native route, provider, allocation or physical authority.
module m08_option_b_hpm_control #(
    parameter integer HIDDEN=32, LANES=16, TRACE=1,
    parameter integer ENABLE_APPLICATION=0,
    parameter [63:0] POOL_BASE=0,
    parameter integer ENABLE_REVIEWED_MASTER=0,
    parameter integer EXPLICIT_STARTUP_QUALIFY=0,
    parameter integer USER_WIDTH=16,
    parameter integer ID_WIDTH=16,
    parameter [USER_WIDTH-1:0] MASTER_MASK=0,
    parameter [USER_WIDTH-1:0] MASTER_VALUE=0,
    parameter integer ENABLE_NORMAL_MASTER=0,
    parameter [USER_WIDTH-1:0] NORMAL_MASK=0, NORMAL_VALUE=0
)(
    input wire clk,
    input wire resetn,
    input wire startup_ready,
    output wire startup_qualify,
    input wire retention_resetn,
    output wire source_observer_quiet, source_observer_fault,
    output wire [159:0] source_observer_counts,
    output wire ready, result_valid, fault, done,
    output wire [31:0] result_frame,result_generation,
    output wire [4:0] result_tick,
    output wire [31:0] completed_read_bursts,completed_write_bursts,completed_axi_bytes,
    output wire [0:0] m_axi_awid,
    output wire [48:0] m_axi_awaddr,
    output wire [7:0] m_axi_awlen,
    output wire [2:0] m_axi_awsize,
    output wire [1:0] m_axi_awburst,
    output wire m_axi_awlock,
    output wire [3:0] m_axi_awcache,
    output wire [2:0] m_axi_awprot,
    output wire [3:0] m_axi_awqos,
    output wire m_axi_awvalid,
    input wire m_axi_awready,
    output wire [127:0] m_axi_wdata,
    output wire [15:0] m_axi_wstrb,
    output wire m_axi_wlast,
    output wire m_axi_wvalid,
    input wire m_axi_wready,
    input wire [0:0] m_axi_bid,
    input wire [1:0] m_axi_bresp,
    input wire m_axi_bvalid,
    output wire m_axi_bready,
    output wire [0:0] m_axi_arid,
    output wire [48:0] m_axi_araddr,
    output wire [7:0] m_axi_arlen,
    output wire [2:0] m_axi_arsize,
    output wire [1:0] m_axi_arburst,
    output wire m_axi_arlock,
    output wire [3:0] m_axi_arcache,
    output wire [2:0] m_axi_arprot,
    output wire [3:0] m_axi_arqos,
    output wire m_axi_arvalid,
    input wire m_axi_arready,
    input wire [0:0] m_axi_rid,
    input wire [127:0] m_axi_rdata,
    input wire [1:0] m_axi_rresp,
    input wire m_axi_rlast,
    input wire m_axi_rvalid,
    output wire m_axi_rready,
    output reg [31:0] active_generation,
    output wire authority_live, initial_ack, authority_consumed, authority_fault, generation_seen,
    output wire publication_seen,
    // Second cut must be at actual HP0 ingress, with identical proven
    // burst/ID shape. No caller-provided quiet or release ACK.
    input wire hp_awvalid,hp_awready,hp_wvalid,hp_wready,hp_bvalid,hp_bready,
    input wire hp_arvalid,hp_arready,hp_rvalid,hp_rready,
    input wire [74:0] hp_aw_payload,hp_ar_payload,
    input wire [144:0] hp_w_payload,
    input wire [2:0] hp_b_payload,
    input wire [131:0] hp_r_payload,
    output wire hp_quiet,hp_fault,
    output wire [159:0] hp_counts,
    input wire [ID_WIDTH-1:0] s_axi_awid,
    input wire [39:0] s_axi_awaddr,
    input wire [USER_WIDTH-1:0] s_axi_awuser,
    input wire [2:0] s_axi_awprot,
    input wire [7:0] s_axi_awlen,
    input wire [2:0] s_axi_awsize,
    input wire [1:0] s_axi_awburst,
    input wire s_axi_awlock,s_axi_awvalid,
    output wire s_axi_awready,
    input wire [127:0] s_axi_wdata,
    input wire [15:0] s_axi_wstrb,
    input wire s_axi_wlast,s_axi_wvalid,
    output wire s_axi_wready,
    output wire [ID_WIDTH-1:0] s_axi_bid,
    output wire [1:0] s_axi_bresp,
    output wire s_axi_bvalid,
    input wire s_axi_bready,
    input wire [ID_WIDTH-1:0] s_axi_arid,
    input wire [39:0] s_axi_araddr,
    input wire [USER_WIDTH-1:0] s_axi_aruser,
    input wire [2:0] s_axi_arprot,
    input wire [7:0] s_axi_arlen,
    input wire [2:0] s_axi_arsize,
    input wire [1:0] s_axi_arburst,
    input wire s_axi_arlock,s_axi_arvalid,
    output wire s_axi_arready,
    output wire [ID_WIDTH-1:0] s_axi_rid,
    output wire [127:0] s_axi_rdata,
    output wire [1:0] s_axi_rresp,
    output wire s_axi_rlast,s_axi_rvalid,
    input wire s_axi_rready
);
    wire [11:0] lite_awaddr;
    wire [2:0] lite_awprot;
    wire lite_awvalid;
    wire lite_awready;
    wire [31:0] lite_wdata;
    wire [3:0] lite_wstrb;
    wire lite_wvalid;
    wire lite_wready;
    wire [1:0] lite_bresp;
    wire lite_bvalid;
    wire lite_bready;
    wire [11:0] lite_araddr;
    wire [2:0] lite_arprot;
    wire lite_arvalid;
    wire lite_arready;
    wire [31:0] lite_rdata;
    wire [1:0] lite_rresp;
    wire lite_rvalid;
    wire lite_rready;
    wire [ID_WIDTH-1:0] normal_awid,secure_axi_awid;
    wire [39:0] normal_awaddr,secure_axi_awaddr;
    wire [USER_WIDTH-1:0] normal_awuser,secure_axi_awuser;
    wire [2:0] normal_awprot,secure_axi_awprot;
    wire [7:0] normal_awlen,secure_axi_awlen;
    wire [2:0] normal_awsize,secure_axi_awsize;
    wire [1:0] normal_awburst,secure_axi_awburst;
    wire  normal_awlock,secure_axi_awlock;
    wire  normal_awvalid,secure_axi_awvalid;
    wire  normal_awready,secure_axi_awready;
    wire [127:0] normal_wdata,secure_axi_wdata;
    wire [15:0] normal_wstrb,secure_axi_wstrb;
    wire  normal_wlast,secure_axi_wlast;
    wire  normal_wvalid,secure_axi_wvalid;
    wire  normal_wready,secure_axi_wready;
    wire [ID_WIDTH-1:0] normal_bid,secure_axi_bid;
    wire [1:0] normal_bresp,secure_axi_bresp;
    wire  normal_bvalid,secure_axi_bvalid;
    wire  normal_bready,secure_axi_bready;
    wire [ID_WIDTH-1:0] normal_arid,secure_axi_arid;
    wire [39:0] normal_araddr,secure_axi_araddr;
    wire [USER_WIDTH-1:0] normal_aruser,secure_axi_aruser;
    wire [2:0] normal_arprot,secure_axi_arprot;
    wire [7:0] normal_arlen,secure_axi_arlen;
    wire [2:0] normal_arsize,secure_axi_arsize;
    wire [1:0] normal_arburst,secure_axi_arburst;
    wire  normal_arlock,secure_axi_arlock;
    wire  normal_arvalid,secure_axi_arvalid;
    wire  normal_arready,secure_axi_arready;
    wire [ID_WIDTH-1:0] normal_rid,secure_axi_rid;
    wire [127:0] normal_rdata,secure_axi_rdata;
    wire [1:0] normal_rresp,secure_axi_rresp;
    wire  normal_rlast,secure_axi_rlast;
    wire  normal_rvalid,secure_axi_rvalid;
    wire  normal_rready,secure_axi_rready;
    reg write_active,read_active,write_secure,read_secure;
    // Route selection captured with AW/AR; W has no address. No new
    // transaction in that direction before final response handshake.
    always @(posedge clk)begin
        if(!retention_resetn)begin
            write_active<=0;read_active<=0;write_secure<=0;read_secure<=0;
        end else begin
            if(s_axi_awvalid && s_axi_awready)begin
                write_active<=1;write_secure<=(s_axi_awaddr[39:12]==28'h00a4001);
            end
            if(s_axi_bvalid && s_axi_bready)write_active<=0;
            if(s_axi_arvalid && s_axi_arready)begin
                read_active<=1;read_secure<=(s_axi_araddr[39:12]==28'h00a4001);
            end
            if(s_axi_rvalid && s_axi_rready && s_axi_rlast)read_active<=0;
        end
    end
    assign normal_awid=s_axi_awid;
    assign secure_axi_awid=s_axi_awid;
    assign normal_awaddr=s_axi_awaddr;
    assign secure_axi_awaddr=s_axi_awaddr;
    assign normal_awuser=s_axi_awuser;
    assign secure_axi_awuser=s_axi_awuser;
    assign normal_awprot=s_axi_awprot;
    assign secure_axi_awprot=s_axi_awprot;
    assign normal_awlen=s_axi_awlen;
    assign secure_axi_awlen=s_axi_awlen;
    assign normal_awsize=s_axi_awsize;
    assign secure_axi_awsize=s_axi_awsize;
    assign normal_awburst=s_axi_awburst;
    assign secure_axi_awburst=s_axi_awburst;
    assign normal_awlock=s_axi_awlock;
    assign secure_axi_awlock=s_axi_awlock;
    assign normal_awvalid=!write_active && !(s_axi_awaddr[39:12]==28'h00a4001) && s_axi_awvalid;
    assign secure_axi_awvalid=!write_active && (s_axi_awaddr[39:12]==28'h00a4001) && s_axi_awvalid;
    assign s_axi_awready=!write_active && ((s_axi_awaddr[39:12]==28'h00a4001) ? secure_axi_awready:normal_awready);
    assign normal_wdata=s_axi_wdata;
    assign secure_axi_wdata=s_axi_wdata;
    assign normal_wstrb=s_axi_wstrb;
    assign secure_axi_wstrb=s_axi_wstrb;
    assign normal_wlast=s_axi_wlast;
    assign secure_axi_wlast=s_axi_wlast;
    assign normal_wvalid=write_active && !write_secure && s_axi_wvalid;
    assign secure_axi_wvalid=write_active && write_secure && s_axi_wvalid;
    assign s_axi_wready=write_active && (write_secure ? secure_axi_wready:normal_wready);
    assign s_axi_bid=(write_secure ? secure_axi_bid:normal_bid);
    assign s_axi_bresp=(write_secure ? secure_axi_bresp:normal_bresp);
    assign s_axi_bvalid=write_active && (write_secure ? secure_axi_bvalid:normal_bvalid);
    assign normal_bready=write_active && !write_secure && s_axi_bready;
    assign secure_axi_bready=write_active && write_secure && s_axi_bready;
    assign normal_arid=s_axi_arid;
    assign secure_axi_arid=s_axi_arid;
    assign normal_araddr=s_axi_araddr;
    assign secure_axi_araddr=s_axi_araddr;
    assign normal_aruser=s_axi_aruser;
    assign secure_axi_aruser=s_axi_aruser;
    assign normal_arprot=s_axi_arprot;
    assign secure_axi_arprot=s_axi_arprot;
    assign normal_arlen=s_axi_arlen;
    assign secure_axi_arlen=s_axi_arlen;
    assign normal_arsize=s_axi_arsize;
    assign secure_axi_arsize=s_axi_arsize;
    assign normal_arburst=s_axi_arburst;
    assign secure_axi_arburst=s_axi_arburst;
    assign normal_arlock=s_axi_arlock;
    assign secure_axi_arlock=s_axi_arlock;
    assign normal_arvalid=!read_active && !(s_axi_araddr[39:12]==28'h00a4001) && s_axi_arvalid;
    assign secure_axi_arvalid=!read_active && (s_axi_araddr[39:12]==28'h00a4001) && s_axi_arvalid;
    assign s_axi_arready=!read_active && ((s_axi_araddr[39:12]==28'h00a4001) ? secure_axi_arready:normal_arready);
    assign s_axi_rid=(read_secure ? secure_axi_rid:normal_rid);
    assign s_axi_rdata=(read_secure ? secure_axi_rdata:normal_rdata);
    assign s_axi_rresp=(read_secure ? secure_axi_rresp:normal_rresp);
    assign s_axi_rlast=(read_secure ? secure_axi_rlast:normal_rlast);
    assign s_axi_rvalid=read_active && (read_secure ? secure_axi_rvalid:normal_rvalid);
    assign normal_rready=read_active && !read_secure && s_axi_rready;
    assign secure_axi_rready=read_active && read_secure && s_axi_rready;
    m08_m085_normal_control_bridge #(
        .ENABLE_REVIEWED_MASTER(ENABLE_NORMAL_MASTER),.USER_WIDTH(USER_WIDTH),
        .ID_WIDTH(ID_WIDTH),.MASTER_MASK(NORMAL_MASK),.MASTER_VALUE(NORMAL_VALUE)
    ) normal_control(
        .clk(clk),.retention_resetn(retention_resetn),.authority_live(authority_live),
        .publication_seen(publication_seen),
        .s_axi_awid(normal_awid),
        .s_axi_awaddr(normal_awaddr),
        .s_axi_awuser(normal_awuser),
        .s_axi_awprot(normal_awprot),
        .s_axi_awlen(normal_awlen),
        .s_axi_awsize(normal_awsize),
        .s_axi_awburst(normal_awburst),
        .s_axi_awlock(normal_awlock),
        .s_axi_awvalid(normal_awvalid),
        .s_axi_awready(normal_awready),
        .s_axi_wdata(normal_wdata),
        .s_axi_wstrb(normal_wstrb),
        .s_axi_wlast(normal_wlast),
        .s_axi_wvalid(normal_wvalid),
        .s_axi_wready(normal_wready),
        .s_axi_bid(normal_bid),
        .s_axi_bresp(normal_bresp),
        .s_axi_bvalid(normal_bvalid),
        .s_axi_bready(normal_bready),
        .s_axi_arid(normal_arid),
        .s_axi_araddr(normal_araddr),
        .s_axi_aruser(normal_aruser),
        .s_axi_arprot(normal_arprot),
        .s_axi_arlen(normal_arlen),
        .s_axi_arsize(normal_arsize),
        .s_axi_arburst(normal_arburst),
        .s_axi_arlock(normal_arlock),
        .s_axi_arvalid(normal_arvalid),
        .s_axi_arready(normal_arready),
        .s_axi_rid(normal_rid),
        .s_axi_rdata(normal_rdata),
        .s_axi_rresp(normal_rresp),
        .s_axi_rlast(normal_rlast),
        .s_axi_rvalid(normal_rvalid),
        .s_axi_rready(normal_rready),
        .m_axi_awaddr(lite_awaddr),
        .m_axi_awprot(lite_awprot),
        .m_axi_awvalid(lite_awvalid),
        .m_axi_awready(lite_awready),
        .m_axi_wdata(lite_wdata),
        .m_axi_wstrb(lite_wstrb),
        .m_axi_wvalid(lite_wvalid),
        .m_axi_wready(lite_wready),
        .m_axi_bresp(lite_bresp),
        .m_axi_bvalid(lite_bvalid),
        .m_axi_bready(lite_bready),
        .m_axi_araddr(lite_araddr),
        .m_axi_arprot(lite_arprot),
        .m_axi_arvalid(lite_arvalid),
        .m_axi_arready(lite_arready),
        .m_axi_rdata(lite_rdata),
        .m_axi_rresp(lite_rresp),
        .m_axi_rvalid(lite_rvalid),
        .m_axi_rready(lite_rready)
    );
    m08_option_b_read_observer #(.HIDDEN(HIDDEN),.BASE(POOL_BASE)) hp_observer(
        .clk(clk),.retention_resetn(retention_resetn),
        .local_reset(authority_consumed && !resetn),
        .awvalid(hp_awvalid),.awready(hp_awready),.wvalid(hp_wvalid),.wready(hp_wready),
        .bvalid(hp_bvalid),.bready(hp_bready),.arvalid(hp_arvalid),.arready(hp_arready),
        .rvalid(hp_rvalid),.rready(hp_rready),
        .aw_payload(hp_aw_payload),.ar_payload(hp_ar_payload),.w_payload(hp_w_payload),
        .b_payload(hp_b_payload),.r_payload(hp_r_payload),
        .aw_open(),.w_beats(),.r_remaining(),.fault(hp_fault),.quiet(hp_quiet),.counts(hp_counts)
    );
    wire runtime_live;
    m08_option_b_secure_authority #(
        .HIDDEN(HIDDEN),.LANES(LANES),.TRACE(TRACE),.POOL_BASE(POOL_BASE),.WINDOW_BYTES(WINDOW_BYTES),
        .ENABLE_REVIEWED_MASTER(ENABLE_REVIEWED_MASTER && ENABLE_APPLICATION && ENABLE_NORMAL_MASTER && CONFIG_OK),.USER_WIDTH(USER_WIDTH),
        .ID_WIDTH(ID_WIDTH),.MASTER_MASK(MASTER_MASK),.MASTER_VALUE(MASTER_VALUE),
        .EXPOSURE_STATUS(1),.EXPLICIT_STARTUP_QUALIFY(EXPLICIT_STARTUP_QUALIFY)
    ) authority(
        .clk(clk),.retention_resetn(retention_resetn),.operational_resetn(resetn),.publication_seen(publication_seen),
        .startup_ready(startup_ready),.startup_qualify(startup_qualify),
        .source_quiet(source_observer_quiet),.source_fault(fault),
        .source_counts(source_observer_counts),.downstream_quiet(hp_quiet),
        .downstream_fault(hp_fault),.downstream_counts(hp_counts),
        .active_generation(active_generation),.authority_live(authority_live),.runtime_live(runtime_live),
        .initial_ack(initial_ack),.consumed(authority_consumed),.fault(authority_fault),
        .generation_seen(generation_seen),
        .s_axi_awid(secure_axi_awid),
        .s_axi_awaddr(secure_axi_awaddr),
        .s_axi_awuser(secure_axi_awuser),
        .s_axi_awprot(secure_axi_awprot),
        .s_axi_awlen(secure_axi_awlen),
        .s_axi_awsize(secure_axi_awsize),
        .s_axi_awburst(secure_axi_awburst),
        .s_axi_awlock(secure_axi_awlock),
        .s_axi_awvalid(secure_axi_awvalid),
        .s_axi_awready(secure_axi_awready),
        .s_axi_wdata(secure_axi_wdata),
        .s_axi_wstrb(secure_axi_wstrb),
        .s_axi_wlast(secure_axi_wlast),
        .s_axi_wvalid(secure_axi_wvalid),
        .s_axi_wready(secure_axi_wready),
        .s_axi_bid(secure_axi_bid),
        .s_axi_bresp(secure_axi_bresp),
        .s_axi_bvalid(secure_axi_bvalid),
        .s_axi_bready(secure_axi_bready),
        .s_axi_arid(secure_axi_arid),
        .s_axi_araddr(secure_axi_araddr),
        .s_axi_aruser(secure_axi_aruser),
        .s_axi_arprot(secure_axi_arprot),
        .s_axi_arlen(secure_axi_arlen),
        .s_axi_arsize(secure_axi_arsize),
        .s_axi_arburst(secure_axi_arburst),
        .s_axi_arlock(secure_axi_arlock),
        .s_axi_arvalid(secure_axi_arvalid),
        .s_axi_arready(secure_axi_arready),
        .s_axi_rid(secure_axi_rid),
        .s_axi_rdata(secure_axi_rdata),
        .s_axi_rresp(secure_axi_rresp),
        .s_axi_rlast(secure_axi_rlast),
        .s_axi_rvalid(secure_axi_rvalid),
        .s_axi_rready(secure_axi_rready)
    );
    localparam [63:0] WINDOW_BYTES=64'h100000;
    localparam CONFIG_OK=(HIDDEN==32||HIDDEN==1000)&&LANES==16&&
        (TRACE==0||TRACE==1)&&POOL_BASE==64'h7fe00000&&
        NORMAL_MASK!=0&&(NORMAL_VALUE&~NORMAL_MASK)==0;
    wire arm_application=initial_ack&&active_generation==0&&CONFIG_OK&&ENABLE_APPLICATION;
    always @(posedge clk)begin
        if(!retention_resetn)active_generation<=0;
        else if(arm_application)active_generation<=1;
    end
    wire control_stop,control_fault,engine_ready,engine_fault,engine_result,engine_busy,engine_debt;
    wire frame_valid,frame_trace,load_valid,load_ready,trace_valid,trace_ready,result_ready;
    wire [31:0] frame_id,core_result_frame;
    wire [4:0] load_index,trace_tick;
    wire [895:0] load_data;
    wire trace_layer,trace_last;
    wire [9:0] trace_dest;
    wire [15:0] trace_mask;
    wire [2047:0] trace_data;
    wire [49:0] result_counts;
    wire [3:0] prediction;
    wire [HIDDEN-1:0] dropped_hidden;
    wire [5:0] arid;
    // Runtime admission uses the exact generation-qualified authority predicate.
    // Cold qualification, secure status and normal bridge still use raw authority_live.
    wire permit=runtime_live&&CONFIG_OK&&ENABLE_APPLICATION;
    assign fault=control_fault||engine_fault||source_observer_fault||hp_fault||authority_fault;
    assign ready=permit&&engine_ready&&!control_stop&&!fault;
    assign result_valid=permit&&engine_result&&!control_stop&&!fault;
    assign result_frame=result_valid?core_result_frame:0;
    assign result_generation=result_valid?active_generation:0;
    assign result_tick=result_valid?5'd25:0;
    assign done=result_valid;
    assign completed_read_bursts=source_observer_counts[63:32];
    assign completed_write_bursts=0;
    assign completed_axi_bytes=source_observer_counts[31:0]*16;
    assign m_axi_awid=0;assign m_axi_awaddr=0;assign m_axi_awlen=0;
    assign m_axi_awsize=4;assign m_axi_awburst=1;assign m_axi_awlock=0;
    assign m_axi_awcache=3;assign m_axi_awprot=0;assign m_axi_awqos=0;
    assign m_axi_awvalid=0;assign m_axi_wdata=0;assign m_axi_wstrb=0;
    assign m_axi_wlast=0;assign m_axi_wvalid=0;assign m_axi_bready=0;
    assign m_axi_arid=|arid;
    m08_option_b_frame_control #(.HIDDEN(HIDDEN),.TRACE(TRACE)) control(
        .clk(clk),.retention_resetn(retention_resetn),.authority_live(permit),
        .engine_ready(engine_ready),.engine_fault(fault),.engine_result(engine_result),
        .result_frame(core_result_frame),.result_counts(result_counts),.prediction(prediction),.dropped_hidden(dropped_hidden),
        .completed_read_bursts(completed_read_bursts),.completed_axi_bytes(completed_axi_bytes),
        .frame_valid(frame_valid),.frame_id(frame_id),.frame_trace(frame_trace),
        .load_valid(load_valid),.load_index(load_index),.load_data(load_data),.load_ready(load_ready),
        .trace_valid(trace_valid),.trace_tick(trace_tick),.trace_layer(trace_layer),.trace_dest(trace_dest),
        .trace_mask(trace_mask),.trace_data(trace_data),.trace_ready(trace_ready),.result_ready(result_ready),
        .stop(control_stop),.fault(control_fault),
        .s_axi_awaddr(lite_awaddr),.s_axi_awprot(lite_awprot),.s_axi_awvalid(lite_awvalid),.s_axi_awready(lite_awready),
        .s_axi_wdata(lite_wdata),.s_axi_wstrb(lite_wstrb),.s_axi_wvalid(lite_wvalid),.s_axi_wready(lite_wready),
        .s_axi_bresp(lite_bresp),.s_axi_bvalid(lite_bvalid),.s_axi_bready(lite_bready),
        .s_axi_araddr(lite_araddr),.s_axi_arprot(lite_arprot),.s_axi_arvalid(lite_arvalid),.s_axi_arready(lite_arready),
        .s_axi_rdata(lite_rdata),.s_axi_rresp(lite_rresp),.s_axi_rvalid(lite_rvalid),.s_axi_rready(lite_rready));
    m08_option_b_axi_frame #(.HIDDEN(HIDDEN),.ENABLE(ENABLE_APPLICATION),.BASE(POOL_BASE[48:0])) engine(
        .clk(clk),.cold_resetn(retention_resetn),.permit(permit),
        .fault_in(control_stop||control_fault||(active_generation!=0&&(!permit||!resetn||source_observer_fault||hp_fault))),
        .frame_valid(frame_valid),.frame_id(frame_id),.frame_trace(frame_trace),.frame_ready(engine_ready),
        .load_valid(load_valid),.load_frame(frame_id),.load_index(load_index),.load_data(load_data),.load_ready(load_ready),
        .m_axi_arid(arid),.m_axi_araddr(m_axi_araddr),.m_axi_arlen(m_axi_arlen),
        .m_axi_arsize(m_axi_arsize),.m_axi_arburst(m_axi_arburst),.m_axi_arlock(m_axi_arlock),
        .m_axi_arcache(m_axi_arcache),.m_axi_arprot(m_axi_arprot),.m_axi_arqos(m_axi_arqos),.m_axi_aruser(),
        .m_axi_arvalid(m_axi_arvalid),.m_axi_arready(m_axi_arready),
        .m_axi_rid({5'd0,m_axi_rid}),.m_axi_rdata(m_axi_rdata),.m_axi_rresp(m_axi_rresp),
        .m_axi_rlast(m_axi_rlast),.m_axi_rvalid(m_axi_rvalid),.m_axi_rready(m_axi_rready),
        .trace_valid(trace_valid),.trace_ready(trace_ready),.trace_tick(trace_tick),
        .trace_layer(trace_layer),.trace_dest(trace_dest),.trace_mask(trace_mask),.trace_data(trace_data),.trace_last(trace_last),
        .frame_result_valid(engine_result),.frame_result_ready(result_ready),.result_frame(core_result_frame),
        .result_counts(result_counts),.prediction(prediction),.dropped_hidden(dropped_hidden),
        .fault(engine_fault),.busy(engine_busy),.debt(engine_debt),.logical_accept());
    m08_option_b_read_observer #(.HIDDEN(HIDDEN),.BASE(POOL_BASE)) source_observer(
        .clk(clk),.retention_resetn(retention_resetn),.local_reset(authority_consumed&&!resetn),
        .awvalid(m_axi_awvalid),.awready(m_axi_awready),.wvalid(m_axi_wvalid),.wready(m_axi_wready),
        .bvalid(m_axi_bvalid),.bready(m_axi_bready),.arvalid(m_axi_arvalid),.arready(m_axi_arready),
        .rvalid(m_axi_rvalid),.rready(m_axi_rready),
        .aw_payload({m_axi_awid,m_axi_awaddr,m_axi_awlen,m_axi_awsize,m_axi_awburst,m_axi_awlock,m_axi_awcache,m_axi_awprot,m_axi_awqos}),
        .ar_payload({m_axi_arid,m_axi_araddr,m_axi_arlen,m_axi_arsize,m_axi_arburst,m_axi_arlock,m_axi_arcache,m_axi_arprot,m_axi_arqos}),
        .w_payload({m_axi_wdata,m_axi_wstrb,m_axi_wlast}),.b_payload({m_axi_bid,m_axi_bresp}),
        .r_payload({m_axi_rid,m_axi_rdata,m_axi_rresp,m_axi_rlast}),
        .aw_open(),.w_beats(),.r_remaining(),.fault(source_observer_fault),.quiet(source_observer_quiet),.counts(source_observer_counts));
endmodule
