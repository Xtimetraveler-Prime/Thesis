// Source-only AXI4 read channel. No write channels or physical authority.
// Fixed candidate base, same-clock, one outstanding burst, ID zero.
// ENABLE defaults to deny. permit is an EXTERNAL proof obligation, not
// an implementation of owner/EL3/PMU lifetime validation.
// Retain ARVALID and accepted debt after operational failure; cold reset only.
module m08_option_b_axi_read #(
    parameter integer HIDDEN=32,
    parameter integer ENABLE=0,
    parameter [48:0] BASE=49'h7fe00000
)(
    input wire clk,cold_resetn,permit,fault_in,
    input wire req_valid,
    output wire req_ready,
    input wire [19:0] req_offset,
    input wire [4:0] req_beats,
    output wire rsp_valid,
    input wire rsp_ready,
    output reg [127:0] rsp_data,
    output reg rsp_error,rsp_last,
    output wire [5:0] m_axi_arid,
    output reg [48:0] m_axi_araddr,
    output reg [7:0] m_axi_arlen,
    output wire [2:0] m_axi_arsize,
    output wire [1:0] m_axi_arburst,
    output wire m_axi_arlock,
    output wire [3:0] m_axi_arcache,
    output wire [2:0] m_axi_arprot,
    output wire [3:0] m_axi_arqos,
    output wire m_axi_aruser,
    output wire m_axi_arvalid,
    input wire m_axi_arready,
    input wire [5:0] m_axi_rid,
    input wire [127:0] m_axi_rdata,
    input wire [1:0] m_axi_rresp,
    input wire m_axi_rlast,m_axi_rvalid,
    output wire m_axi_rready,
    output wire fault,busy,debt
);
    localparam integer STRIDE=((HIDDEN+15)/16)*16;
    localparam integer IN_END=64+784*STRIDE;
    localparam integer OUT_BASE=((IN_END+255)/256)*256+64;
    localparam integer OUT_END=OUT_BASE+16*HIDDEN;
    localparam [2:0] IDLE=0,AR=1,DATA=2,HOLD=3,REJECT=4,FAILED=5;
    reg [2:0] state;
    reg failed,poison,held;
    reg [4:0] remaining;
    wire in_range=req_offset>=64 && req_offset<IN_END;
    wire out_range=req_offset>=OUT_BASE && req_offset<OUT_END;
    wire [20:0] extent={1'b0,req_offset}+{12'd0,req_beats,4'd0};
    wire legal=ENABLE==1 && (HIDDEN==32||HIDDEN==1000) &&
       BASE[11:0]==0 && BASE<=49'h1fffffff00000 &&
       req_offset[3:0]==0 && req_beats>=1 && req_beats<=16 &&
       {1'b0,req_offset[11:0]}+{4'd0,req_beats,4'd0}<=4096 &&
       ((in_range && extent<=IN_END &&
          ((req_offset-64)%STRIDE)+16*req_beats<=STRIDE) ||
        (out_range && extent<=OUT_END && req_beats==1));
    // RVALID while DATA is legal even while the skid register is full.
    wire unsolicited=m_axi_rvalid && state!=DATA;
    wire stop=fault_in || !permit || failed || unsolicited;
    assign fault=failed||unsolicited;
    assign req_ready=cold_resetn&&(state==IDLE||state==FAILED);
    assign rsp_valid=cold_resetn&&held;
    assign m_axi_arid=6'd0;
    assign m_axi_arsize=3'd4;
    assign m_axi_arburst=2'b01;
    assign m_axi_arlock=1'b0;
    assign m_axi_arcache=4'b0011;
    assign m_axi_arprot=3'b000;
    assign m_axi_arqos=4'd0;
    assign m_axi_aruser=1'b0;
    assign m_axi_arvalid=cold_resetn&&state==AR;
    assign m_axi_rready=cold_resetn&&state==DATA&&!held;
    assign debt=poison||state==AR||state==DATA;
    assign busy=debt||held||state==REJECT||state==HOLD;
    always @(posedge clk)begin
        if(!cold_resetn)begin
            state<=IDLE;failed<=0;poison<=0;held<=0;remaining<=0;
            rsp_data<=0;rsp_error<=0;rsp_last<=0;m_axi_araddr<=0;m_axi_arlen<=0;
        end else begin
            if(fault_in||unsolicited||(!permit&&state!=IDLE&&state!=FAILED))failed<=1;
            if(held&&rsp_ready)held<=0;
            case(state)
                IDLE,FAILED:if(req_valid&&req_ready)begin
                    if(stop||!legal||state==FAILED)begin
                        // Local refusal: no AR was offered. Error beats retire
                        // only the abstract request, never external AXI debt.
                        failed<=1;remaining<=req_beats>=1&&req_beats<=16?req_beats:5'd1;
                        state<=REJECT;
                    end else begin
                        m_axi_araddr<=BASE+req_offset;m_axi_arlen<=req_beats-1;
                        remaining<=req_beats;state<=AR;
                    end
                end else if(failed||fault_in||unsolicited)state<=FAILED;
                AR:if(m_axi_arready)state<=DATA;
                DATA:if(m_axi_rvalid&&m_axi_rready)begin
                    held<=1;rsp_data<=m_axi_rdata;rsp_last<=m_axi_rlast;
                    rsp_error<=stop||m_axi_rresp!=0||m_axi_rid!=0||
                               m_axi_rlast!=(remaining==1);
                    if(stop||m_axi_rresp!=0)failed<=1;
                    if(m_axi_rid!=0||m_axi_rlast!=(remaining==1))begin
                        failed<=1;poison<=1;state<=HOLD;
                    end else begin
                        remaining<=remaining-1'b1;
                        if(remaining==1)state<=HOLD;
                    end
                end
                HOLD:if(held&&rsp_ready)state<=stop?FAILED:IDLE;
                REJECT:if(!held)begin
                    held<=1;rsp_data<=0;rsp_error<=1;rsp_last<=remaining==1;
                    remaining<=remaining-1'b1;
                    if(remaining==1)state<=HOLD;
                end
                default:begin failed<=1;state<=FAILED;end
            endcase
        end
    end
endmodule
