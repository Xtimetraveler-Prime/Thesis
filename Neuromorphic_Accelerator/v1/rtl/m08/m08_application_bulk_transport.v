// M08.5.3 source-only application bulk adapter. No PS route, secure ARM
// authentication or physical allocation authority. Default disabled.
// Retention reset is cold ONLY, never an operational recovery mechanism.
module m08_application_bulk_transport #(
    parameter integer HIDDEN=32, LANES=8, TRACE=1,
    parameter integer ENABLE=0, MAX_WAIT_CYCLES=128
)(
    input wire clk, retention_resetn, operational_resetn, stop,
    input wire arm, owner_live,
    input wire [63:0] lease_base, lease_bytes,
    input wire [31:0] lease_generation,
    input wire cmd_valid, cmd_run_tick, // 0: admit frame, 1: run entire tick
    input wire [31:0] cmd_frame,
    input wire [4:0] cmd_tick,
    output wire ready, result_valid, source_observed_quiet,
    output reg fault, done,
    output reg [31:0] result_frame, result_generation,
    output reg [4:0] result_tick, // completed tick count (0 on admission)
    output wire [31:0] completed_read_bursts, completed_write_bursts, completed_axi_bytes,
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
    output wire m_axi_rready
);
    localparam integer N=HIDDEN+10,G=(N+LANES-1)/LANES,F=(LANES+6)/7;
    localparam integer IN_SLOTS=G*F, SLOTS=IN_SLOTS+G;
    localparam [63:0] WINDOW_BYTES=64'd256*SLOTS;
    localparam integer GEOMETRY_OK=HIDDEN>=1 && HIDDEN<=1000 && LANES>=1 &&
                       LANES<=16 && (TRACE==0 || TRACE==1);
    localparam [31:0] MAGIC=32'h3150414e, CONFIG=32'h00010101,
                      CURRENT=32'h00010102, RESULT=TRACE?32'h00010104:32'h00010103;
    localparam IDLE=4'd0, BEGIN_FRAME=4'd1, READ_REQ=4'd2, READ_WAIT=4'd3,
               SEND_GROUP=4'd4, GROUP_WAIT=4'd5, SNAP_REQ=4'd6, SNAP_WAIT=4'd7,
               WRITE_REQ=4'd8, WRITE_WAIT=4'd9, VERIFY_REQ=4'd10, VERIFY_WAIT=4'd11,
               FAILED=4'd12;
    reg [3:0] state;
    reg armed,published,configuring,frame_open;
    reg [63:0] base;
    reg [31:0] generation,frame;
    reg [4:0] tick,expected_tick;
    reg [15:0] group;
    reg [1:0] fragment;
    reg [256*LANES-1:0] records;
    reg [64*LANES-1:0] currents;
    reg [2047:0] output_page;
    wire [64:0] lease_end={1'b0,lease_base}+{1'b0,lease_bytes};
    wire arm_ok=ENABLE==1 && GEOMETRY_OK && owner_live && lease_generation!=0 &&
                lease_bytes==WINDOW_BYTES && lease_base[7:0]==0 &&
                lease_base[63:49]==0 && lease_end<=65'h2000000000000;
    wire lease_ok=armed && owner_live && lease_base==base &&
                   lease_bytes==WINDOW_BYTES && lease_generation==generation;
    wire transport_done,transport_read,transport_fault,transport_busy;
    wire [2047:0] read_page;
    wire sch_ready,sch_fault,sch_admitted,sch_tick_done,sch_frame_done,sch_snapshot_valid;
    wire [31:0] sch_frame,rd_frame;
    wire [4:0] sch_tick,rd_tick;
    wire rd_valid;
    wire [15:0] rd_lanes;
    wire [6*LANES-1:0] rd_live;
    wire [24*LANES-1:0] rd_trace;
    wire command_ok=cmd_frame!=0 && (cmd_run_tick?
        (frame_open && cmd_frame==frame && cmd_tick==expected_tick && cmd_tick<26):
        (!frame_open && cmd_frame>frame && cmd_tick==0));
    assign ready=lease_ok && !fault && !transport_fault && !sch_fault &&
                 !stop && operational_resetn && state==IDLE && !arm;
    wire fatal_now=stop || !operational_resetn || transport_fault || sch_fault ||
                   (armed && !lease_ok) || (arm && (armed || !arm_ok || cmd_valid)) ||
                   (cmd_valid && (!ready || !command_ok));
    assign result_valid=published && lease_ok && !fault && !fatal_now && !cmd_valid;
    function [15:0] lane_count(input [15:0] g);
        integer remaining;
        begin remaining=N-g*LANES;
            lane_count=remaining<=0?0:remaining<LANES?remaining:LANES;
        end
    endfunction
    wire [15:0] rows=lane_count(group);
    wire [15:0] fragment_remaining=rows-fragment*7;
    wire [15:0] fragment_rows=fragment_remaining<7?fragment_remaining:7;
    wire [31:0] payload_bytes=configuring?32*fragment_rows:8*rows;
    wire [31:0] input_kind=configuring?CONFIG:CURRENT;
    wire [255:0] want_header={payload_bytes,{30'd0,fragment},{16'd0,group},
                             {27'd0,tick},frame,generation,input_kind,MAGIC};
    reg padding_ok;
    integer b;
    always @* begin
        padding_ok=1;
        for(b=0;b<224;b=b+1)
            if(b>=payload_bytes && read_page[256+b*8+:8]!=0)padding_ok=0;
    end
    wire [63:0] input_slot=configuring?group*F+fragment:group;
    wire [63:0] output_slot=IN_SLOTS+group;
    wire outgoing=state==WRITE_REQ || state==VERIFY_REQ;
    wire bus_req=(state==READ_REQ || outgoing) && !fault && !fatal_now;
    wire [63:0] bus_addr=base+64'd256*(outgoing?output_slot:input_slot);
    m08_m085_axi128_retained_page_engine #(
        .ENABLE_SOURCE_TRANSPORT(ENABLE),.MAX_WAIT_CYCLES(MAX_WAIT_CYCLES)
    ) mover(
        .clk(clk),.retention_resetn(retention_resetn),.local_reset(!operational_resetn),
        .stop(stop || fault || fatal_now),.admission_closed(),
        .source_observed_quiet(source_observed_quiet),
        .req(bus_req),.req_write(state==WRITE_REQ),.req_addr(bus_addr),
        .req_write_page(output_page),.owner_lease_active(lease_ok),
        // Dedicated transport/compute buffers; no shared signed16 page-bank owner.
        .compute_idle(1'b1),.page_bank_idle(1'b1),
        .done(transport_done),.read_complete(transport_read),.error(),
        .busy(transport_busy),.poisoned(transport_fault),.read_page(read_page),
        .completed_read_bursts(completed_read_bursts),.completed_write_bursts(completed_write_bursts),
        .completed_axi_bytes(completed_axi_bytes),
        .m_axi_awid(m_axi_awid),
        .m_axi_awaddr(m_axi_awaddr),
        .m_axi_awlen(m_axi_awlen),
        .m_axi_awsize(m_axi_awsize),
        .m_axi_awburst(m_axi_awburst),
        .m_axi_awlock(m_axi_awlock),
        .m_axi_awcache(m_axi_awcache),
        .m_axi_awprot(m_axi_awprot),
        .m_axi_awqos(m_axi_awqos),
        .m_axi_awvalid(m_axi_awvalid),
        .m_axi_awready(m_axi_awready),
        .m_axi_wdata(m_axi_wdata),
        .m_axi_wstrb(m_axi_wstrb),
        .m_axi_wlast(m_axi_wlast),
        .m_axi_wvalid(m_axi_wvalid),
        .m_axi_wready(m_axi_wready),
        .m_axi_bid(m_axi_bid),
        .m_axi_bresp(m_axi_bresp),
        .m_axi_bvalid(m_axi_bvalid),
        .m_axi_bready(m_axi_bready),
        .m_axi_arid(m_axi_arid),
        .m_axi_araddr(m_axi_araddr),
        .m_axi_arlen(m_axi_arlen),
        .m_axi_arsize(m_axi_arsize),
        .m_axi_arburst(m_axi_arburst),
        .m_axi_arlock(m_axi_arlock),
        .m_axi_arcache(m_axi_arcache),
        .m_axi_arprot(m_axi_arprot),
        .m_axi_arqos(m_axi_arqos),
        .m_axi_arvalid(m_axi_arvalid),
        .m_axi_arready(m_axi_arready),
        .m_axi_rid(m_axi_rid),
        .m_axi_rdata(m_axi_rdata),
        .m_axi_rresp(m_axi_rresp),
        .m_axi_rlast(m_axi_rlast),
        .m_axi_rvalid(m_axi_rvalid),
        .m_axi_rready(m_axi_rready)
    );
    wire sch_command=(state==BEGIN_FRAME || state==SEND_GROUP) && !fault && !fatal_now;
    m08_application_resident_scheduler #(.HIDDEN(HIDDEN),.LANES(LANES),.TRACE(TRACE)) scheduler(
        .clk(clk),.resetn(retention_resetn && operational_resetn),
        .cmd_valid(sch_command),.cmd_op(state==BEGIN_FRAME?2'd1:configuring?2'd2:2'd3),
        .cmd_frame(frame),.cmd_tick(tick),.cmd_group(state==BEGIN_FRAME?16'd0:group),
        .cmd_lanes(state==BEGIN_FRAME?16'd0:rows),.cmd_records(records),.cmd_currents(currents),
        .ready(sch_ready),.fault(sch_fault),.frame_admitted(sch_admitted),
        .tick_done(sch_tick_done),.frame_done(sch_frame_done),
        .snapshot_valid(sch_snapshot_valid),.snapshot_frame(sch_frame),.snapshot_tick(sch_tick),
        .rd_req(state==SNAP_REQ && !fault && !fatal_now),.rd_group(group),
        .rd_valid(rd_valid),.rd_frame(rd_frame),.rd_tick(rd_tick),.rd_lanes(rd_lanes),
        .rd_live(rd_live),.rd_trace(rd_trace)
    );
    wire [4:0] completed_tick=configuring?5'd0:tick+5'd1;
    wire [31:0] result_bytes=rows*(TRACE?4:1);
    reg [2047:0] formatted;
    integer i;
    always @* begin
        formatted=0;
        formatted[255:0]={result_bytes,32'd0,{16'd0,group},{27'd0,completed_tick},
                          frame,generation,RESULT,MAGIC};
        for(i=0;i<LANES;i=i+1)begin
            if(i<rows)begin
                if(TRACE)formatted[256+i*32+:32]={rd_trace[i*24+:24],2'b0,rd_live[i*6+:6]};
                else formatted[256+i*8+:8]={2'b0,rd_live[i*6+:6]};
            end
        end
    end
    integer j;
    always @(posedge clk)begin
        if(!retention_resetn)begin
            state<=IDLE;armed<=0;published<=0;fault<=0;done<=0;configuring<=0;
            frame_open<=0;base<=0;generation<=0;frame<=0;tick<=0;expected_tick<=0;
            group<=0;fragment<=0;records<=0;currents<=0;output_page<=0;
            result_frame<=0;result_generation<=0;result_tick<=0;
        end else begin
            done<=0;
            if(fatal_now)begin fault<=1;state<=FAILED;published<=0;end
            else if(!fault)begin
                if(arm)begin armed<=1;base<=lease_base;generation<=lease_generation;end
                case(state)
                    IDLE:if(cmd_valid)begin
                        published<=0;frame<=cmd_frame;tick<=cmd_tick;group<=0;fragment<=0;
                        configuring<=!cmd_run_tick;records<=0;currents<=0;
                        state<=cmd_run_tick?READ_REQ:BEGIN_FRAME;
                    end
                    BEGIN_FRAME:if(sch_ready)state<=READ_REQ;
                    else begin fault<=1;state<=FAILED;end
                    READ_REQ:state<=READ_WAIT;
                    READ_WAIT:if(transport_done)begin
                        if(!transport_read || read_page[255:0]!=want_header || !padding_ok)
                            begin fault<=1;state<=FAILED;end
                        else if(configuring)begin
                            for(j=0;j<7;j=j+1)
                                if(j<fragment_rows)
                                    records[(fragment*7+j)*256+:256]<=read_page[256+j*256+:256];
                            if((fragment+1)*7>=rows)state<=SEND_GROUP;
                            else begin fragment<=fragment+1'b1;state<=READ_REQ;end
                        end else begin
                            currents<=read_page[256+:64*LANES];state<=SEND_GROUP;
                        end
                    end
                    SEND_GROUP:if(sch_ready)state<=GROUP_WAIT;
                    else begin fault<=1;state<=FAILED;end
                    GROUP_WAIT:if(sch_ready)begin
                        if(group==G-1)begin
                            if(!sch_snapshot_valid || sch_frame!=frame || sch_tick!=completed_tick ||
                               (configuring?(!sch_admitted || sch_tick_done || sch_frame_done):
                                 (!sch_tick_done || sch_admitted || sch_frame_done!=(tick==25))))
                                begin fault<=1;state<=FAILED;end
                            else begin group<=0;state<=SNAP_REQ;end
                        end else if(sch_admitted || sch_tick_done || sch_frame_done)
                            begin fault<=1;state<=FAILED;end
                        else begin group<=group+1'b1;fragment<=0;records<=0;currents<=0;state<=READ_REQ;end
                    end
                    SNAP_REQ:state<=SNAP_WAIT;
                    SNAP_WAIT:begin
                        if(!rd_valid || rd_frame!=frame || rd_tick!=completed_tick || rd_lanes!=rows)
                            begin fault<=1;state<=FAILED;end
                        else begin output_page<=formatted;state<=WRITE_REQ;end
                    end
                    WRITE_REQ:state<=WRITE_WAIT;
                    WRITE_WAIT:if(transport_done)begin
                        if(transport_read)begin fault<=1;state<=FAILED;end
                        else state<=VERIFY_REQ;
                    end
                    VERIFY_REQ:state<=VERIFY_WAIT;
                    VERIFY_WAIT:if(transport_done)begin
                        if(!transport_read || read_page!=output_page)begin fault<=1;state<=FAILED;end
                        else if(group==G-1)begin
                            result_frame<=frame;result_generation<=generation;result_tick<=completed_tick;
                            published<=1;done<=1;state<=IDLE;
                            frame_open<=configuring || tick!=25;expected_tick<=completed_tick;
                        end else begin group<=group+1'b1;state<=SNAP_REQ;end
                    end
                    default:begin fault<=1;state<=FAILED;published<=0;end
                endcase
            end
        end
    end
endmodule
