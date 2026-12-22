// NBC1 normal CSR endpoint behind the unchanged reviewed-master bridge.
// All writes are full words. No normal ARM, allocation, reset or release.
// One header, then 700 sequential padded bitmap words (25*28).
// Trace reads are provisional; owner must discard entire frame on fault.
module m08_option_b_frame_control #(
    parameter integer HIDDEN=32, TRACE=1
)(
    input wire clk,retention_resetn,authority_live,engine_fault,
    input wire engine_ready,engine_result,
    input wire [31:0] result_frame,
    input wire [49:0] result_counts,
    input wire [3:0] prediction,
    input wire [HIDDEN-1:0] dropped_hidden,
    input wire [31:0] completed_read_bursts,completed_axi_bytes,
    output reg frame_valid,
    output reg [31:0] frame_id,
    output reg frame_trace,
    output reg load_valid,
    output reg [4:0] load_index,
    output reg [895:0] load_data,
    input wire load_ready,
    input wire trace_valid,
    input wire [4:0] trace_tick,
    input wire trace_layer,
    input wire [9:0] trace_dest,
    input wire [15:0] trace_mask,
    input wire [2047:0] trace_data,
    output wire trace_ready,
    output reg result_ready,
    output reg stop,fault,
    input wire [11:0] s_axi_awaddr,s_axi_araddr,
    input wire [2:0] s_axi_awprot,s_axi_arprot,
    input wire s_axi_awvalid,s_axi_wvalid,s_axi_arvalid,
    output wire s_axi_awready,s_axi_wready,s_axi_arready,
    input wire [31:0] s_axi_wdata,
    input wire [3:0] s_axi_wstrb,
    output reg [1:0] s_axi_bresp,s_axi_rresp,
    output reg s_axi_bvalid,s_axi_rvalid,
    input wire s_axi_bready,s_axi_rready,
    output reg [31:0] s_axi_rdata
);
    localparam [31:0] GEOMETRY=(HIDDEN<<16)|(16<<8)|TRACE;
    reg aw_pending,w_pending,staged,loading;
    reg [11:0] awaddr;
    reg [2:0] awprot;
    reg [31:0] wdata;
    reg [3:0] wstrb;
    reg [4:0] row_word;
    reg [5:0] trace_word;
    reg trace_response;
    // Only the polling status read gets a capture stage. Snapshot the
    // old AR-edge status, then recheck live before offering a response.
    // Neither this register nor its validity drives work admission.
    reg status_pending,status_allowed;
    reg [5:0] status_snapshot;
    wire live=authority_live&&!fault&&!stop&&!engine_fault;
    wire header_ready=live&&engine_ready&&!staged&&!frame_valid&&!loading&&!result_ready;
    wire row_ready=live&&loading&&load_ready&&!load_valid;
    wire result_live=live&&engine_result&&!result_ready;
    wire trace_live=live&&trace_valid;
    wire [1023:0] dropped_pad={{(1024-HIDDEN){1'b0}},dropped_hidden};
    assign s_axi_awready=retention_resetn&&!aw_pending&&!s_axi_bvalid;
    assign s_axi_wready=retention_resetn&&!w_pending&&!s_axi_bvalid;
    assign s_axi_arready=retention_resetn&&!s_axi_rvalid&&!status_pending;
    assign trace_ready=trace_live&&s_axi_rvalid&&s_axi_rready&&trace_response&&trace_word==63;
    always @(posedge clk)begin
        if(!retention_resetn)begin
            aw_pending<=0;w_pending<=0;awaddr<=0;awprot<=0;wdata<=0;wstrb<=0;
            s_axi_bvalid<=0;s_axi_bresp<=0;s_axi_rvalid<=0;s_axi_rresp<=0;s_axi_rdata<=0;
            staged<=0;loading<=0;frame_valid<=0;frame_id<=0;frame_trace<=0;
            load_valid<=0;load_index<=0;load_data<=0;row_word<=0;
            trace_word<=0;trace_response<=0;result_ready<=0;stop<=0;fault<=0;
            status_pending<=0;status_allowed<=0;status_snapshot<=0;
        end else begin
            result_ready<=0;
            if(frame_valid&&engine_ready)frame_valid<=0;
            if(load_valid&&load_ready)begin
                load_valid<=0;row_word<=0;load_data<=0;
                if(load_index==24)loading<=0;
                else load_index<=load_index+1'b1;
            end
            if(!live)begin staged<=0;loading<=0;frame_valid<=0;load_valid<=0;end
            if(s_axi_awvalid&&s_axi_awready)begin aw_pending<=1;awaddr<=s_axi_awaddr;awprot<=s_axi_awprot;end
            if(s_axi_wvalid&&s_axi_wready)begin w_pending<=1;wdata<=s_axi_wdata;wstrb<=s_axi_wstrb;end
            if(s_axi_bvalid&&s_axi_bready)s_axi_bvalid<=0;
            if(aw_pending&&w_pending&&!s_axi_bvalid)begin
                aw_pending<=0;w_pending<=0;s_axi_bvalid<=1;s_axi_bresp<=3;
                if(live&&awprot==3'b011&&wstrb==4'hf)begin
                    case(awaddr)
                        12'h020:if(header_ready&&wdata!=0&&wdata>frame_id)begin
                            frame_id<=wdata;staged<=1;s_axi_bresp<=0;
                        end else begin fault<=1;stop<=1;end
                        12'h024:if(staged&&engine_ready&&(wdata==0||(TRACE==1&&wdata==1)))begin
                            frame_trace<=wdata[0];frame_valid<=1;staged<=0;loading<=1;
                            load_index<=0;row_word<=0;load_data<=0;trace_word<=0;s_axi_bresp<=0;
                        end else begin fault<=1;stop<=1;end
                        12'h028:if(wdata==32'h53544f50)begin stop<=1;s_axi_bresp<=0;end
                            else begin fault<=1;stop<=1;end
                        12'h030:if(row_ready&&row_word<28&&
                           (row_word<24||(row_word==24&&wdata[31:16]==0)||(row_word>24&&wdata==0)))begin
                            load_data[32*row_word+:32]<=wdata;s_axi_bresp<=0;
                            if(row_word==27)load_valid<=1;else row_word<=row_word+1'b1;
                        end else begin fault<=1;stop<=1;end
                        12'h07c:if(result_live&&wdata==result_frame)begin result_ready<=1;s_axi_bresp<=0;end
                            else begin fault<=1;stop<=1;end
                        default:begin fault<=1;stop<=1;end
                    endcase
                end else if(live)begin fault<=1;stop<=1;end
            end
            if(s_axi_rvalid&&s_axi_rready)begin
                s_axi_rvalid<=0;
                if(trace_response&&trace_live)trace_word<=trace_word+1'b1;
                trace_response<=0;
            end
            if(status_pending)begin
                // A denied snapshot cannot become authorized later. A
                // newly detected fault/STOP/loss must suppress the response
                // before RVALID. Once offered, AXI stability is unchanged.
                status_pending<=0;status_allowed<=0;
                s_axi_rvalid<=1;trace_response<=0;
                s_axi_rresp<=status_allowed&&live ? 2'b00 : 2'b11;
                s_axi_rdata<=status_allowed&&live ? {26'd0,status_snapshot} : 32'd0;
            end else if(s_axi_arvalid&&s_axi_arready&&s_axi_araddr==12'h010)begin
                status_pending<=1;status_allowed<=live&&s_axi_arprot==3'b011;
                status_snapshot<={row_ready,trace_live,stop,(fault||engine_fault),result_live,header_ready};
            end else if(s_axi_arvalid&&s_axi_arready)begin
                s_axi_rvalid<=1;s_axi_rresp<=0;s_axi_rdata<=0;trace_response<=0;
                if(!live||s_axi_arprot!=3'b011)s_axi_rresp<=3;
                else case(s_axi_araddr)
                    12'h000:s_axi_rdata<=32'h3143424e; // NBC1
                    12'h004:s_axi_rdata<=32'h00010000;
                    12'h008:s_axi_rdata<=GEOMETRY;
                    12'h00c:s_axi_rdata<=32'h00100000;
                    12'h014:s_axi_rdata<=1;
                    12'h018:s_axi_rdata<=result_live?result_frame:0;
                    12'h01c:s_axi_rdata<=result_live?32'd25:0;
                    12'h034:if(trace_live)s_axi_rdata<={trace_mask,trace_dest,trace_layer,trace_tick};else s_axi_rresp<=3;
                    12'h040:s_axi_rdata<=completed_read_bursts;
                    12'h044:s_axi_rdata<=0;
                    12'h048:s_axi_rdata<=completed_axi_bytes;
                    12'h078:if(result_live)s_axi_rdata<={28'd0,prediction};else s_axi_rresp<=3;
                    12'h080:if(trace_live)begin
                        s_axi_rdata<=trace_data[32*trace_word+:32];trace_response<=1;
                    end else s_axi_rresp<=3;
                    default:begin
                        if(result_live&&s_axi_araddr>=12'h050&&s_axi_araddr<=12'h074&&s_axi_araddr[1:0]==0)
                            s_axi_rdata<={27'd0,result_counts[5*((s_axi_araddr-12'h050)>>2)+:5]};
                        else if(result_live&&s_axi_araddr>=12'h100&&s_axi_araddr<12'h180&&s_axi_araddr[1:0]==0)
                            s_axi_rdata<=dropped_pad[8*(s_axi_araddr-12'h100)+:32];
                        else s_axi_rresp<=3;
                    end
                endcase
            end
        end
    end
endmodule
