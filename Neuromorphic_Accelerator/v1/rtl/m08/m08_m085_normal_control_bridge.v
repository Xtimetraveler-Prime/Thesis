`timescale 1ns/1ps
// Source-only 128-bit full AXI to 32-bit AXI-Lite normal CSR bridge.
// Default deny. Only one transaction in flight, one aligned 32-bit
// transfer, exact lane strobes, full physical address and master/PROT.
// No partial or rejected request is forwarded. Once launched, retain
// downstream VALID/response obligations despite authority loss.
// resetn must be the common COLD interface reset, not operational reset.
module m08_m085_normal_control_bridge #(
    parameter integer ENABLE_REVIEWED_MASTER=0,
    parameter integer USER_WIDTH=16, ID_WIDTH=16,
    parameter [USER_WIDTH-1:0] MASTER_MASK=0, MASTER_VALUE=0
)(
    input wire clk, retention_resetn, authority_live,
    // Irrevocable BEFORE any downstream write VALID; conservative for
    // every normal CSR write, not only the first descriptor.
    output reg publication_seen,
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
    output reg [ID_WIDTH-1:0] s_axi_bid,
    output reg [1:0] s_axi_bresp,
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
    output reg [ID_WIDTH-1:0] s_axi_rid,
    output reg [127:0] s_axi_rdata,
    output reg [1:0] s_axi_rresp,
    output wire s_axi_rlast,s_axi_rvalid,
    input wire s_axi_rready,
    output reg [11:0] m_axi_awaddr,m_axi_araddr,
    output wire [2:0] m_axi_awprot,m_axi_arprot,
    output reg m_axi_awvalid,m_axi_wvalid,m_axi_arvalid,
    input wire m_axi_awready,m_axi_wready,m_axi_arready,
    output reg [31:0] m_axi_wdata,
    output wire [3:0] m_axi_wstrb,
    input wire [1:0] m_axi_bresp,m_axi_rresp,
    input wire m_axi_bvalid,m_axi_rvalid,
    output wire m_axi_bready,m_axi_rready,
    input wire [31:0] m_axi_rdata
);
    localparam IDLE=0,W_RECV=1,W_SEND=2,W_RESP=3,B_OUT=4,
               R_SEND=5,R_RESP=6,R_OUT=7;
    reg [2:0] state;
    reg [8:0] left;
    reg [1:0] lane;
    reg permitted;
    wire configured=ENABLE_REVIEWED_MASTER==1 && MASTER_MASK!=0 &&
                    (MASTER_VALUE & ~MASTER_MASK)==0;
    function allowed;
        input [39:0] addr;
        input [USER_WIDTH-1:0] user_bits;
        input [2:0] prot;
        input [7:0] len;
        input [2:0] size;
        input [1:0] burst;
        input lock;
        begin
            allowed=configured && (user_bits & MASTER_MASK)==MASTER_VALUE &&
                prot==3'b011 && addr[39:12]==28'h00a4000 && addr[1:0]==0 &&
                len==0 && size==2 && (burst==0 || burst==1) && !lock;
        end
    endfunction
    assign s_axi_awready=retention_resetn && state==IDLE;
    assign s_axi_arready=retention_resetn && state==IDLE && !s_axi_awvalid;
    assign s_axi_wready=retention_resetn && state==W_RECV;
    assign s_axi_bvalid=retention_resetn && state==B_OUT;
    assign s_axi_rvalid=retention_resetn && state==R_OUT;
    assign s_axi_rlast=s_axi_rvalid && left==1;
    assign m_axi_bready=retention_resetn && state==W_RESP;
    assign m_axi_rready=retention_resetn && state==R_RESP;
    // Attributes reconstructed only for previously accepted exact-shape
    // accesses. They are not the source of authority.
    assign m_axi_awprot=3'b011;
    assign m_axi_arprot=3'b011;
    assign m_axi_wstrb=4'hf;
    always @(posedge clk) begin
        if(!retention_resetn)begin
            state<=IDLE;left<=0;lane<=0;permitted<=0;publication_seen<=0;
            s_axi_bid<=0;s_axi_bresp<=0;s_axi_rid<=0;s_axi_rresp<=0;s_axi_rdata<=0;
            m_axi_awaddr<=0;m_axi_araddr<=0;m_axi_wdata<=0;
            m_axi_awvalid<=0;m_axi_wvalid<=0;m_axi_arvalid<=0;
        end else begin
            if(!authority_live)permitted<=0;
            case(state)
                IDLE:begin
                    if(s_axi_awvalid && s_axi_awready)begin
                        s_axi_bid<=s_axi_awid;
                        m_axi_awaddr<=s_axi_awaddr[11:0];
                        lane<=s_axi_awaddr[3:2];
                        left<={1'b0,s_axi_awlen}+9'd1;
                        permitted<=authority_live && allowed(s_axi_awaddr,s_axi_awuser,
                            s_axi_awprot,s_axi_awlen,s_axi_awsize,s_axi_awburst,s_axi_awlock);
                        state<=W_RECV;
                    end else if(s_axi_arvalid && s_axi_arready)begin
                        s_axi_rid<=s_axi_arid;
                        lane<=s_axi_araddr[3:2];
                        left<={1'b0,s_axi_arlen}+9'd1;
                        if(authority_live && allowed(s_axi_araddr,s_axi_aruser,
                            s_axi_arprot,s_axi_arlen,s_axi_arsize,s_axi_arburst,s_axi_arlock))begin
                            permitted<=1;m_axi_araddr<=s_axi_araddr[11:0];
                            m_axi_arvalid<=1;state<=R_SEND;
                        end else begin
                            s_axi_rresp<=2'b11;s_axi_rdata<=0;state<=R_OUT;
                        end
                    end
                end
                W_RECV:if(s_axi_wvalid && s_axi_wready)begin
                    left<=left-1'b1;
                    if(left==1)begin
                        if(permitted && authority_live && s_axi_wlast &&
                           s_axi_wstrb==(16'h000f << (4*lane)))begin
                            publication_seen<=1;
                            m_axi_wdata<=s_axi_wdata[32*lane +:32];
                            m_axi_awvalid<=1;m_axi_wvalid<=1;state<=W_SEND;
                        end else begin s_axi_bresp<=2'b11;state<=B_OUT;end
                    end
                end
                W_SEND:begin
                    if(m_axi_awvalid && m_axi_awready)m_axi_awvalid<=0;
                    if(m_axi_wvalid && m_axi_wready)m_axi_wvalid<=0;
                    if((!m_axi_awvalid || m_axi_awready) &&
                       (!m_axi_wvalid || m_axi_wready))state<=W_RESP;
                end
                W_RESP:if(m_axi_bvalid && m_axi_bready)begin
                    // No claim of cancellation: a pre-revoke write may
                    // already have committed. Report loss conservatively.
                    s_axi_bresp<=permitted && authority_live ? m_axi_bresp:2'b11;
                    state<=B_OUT;
                end
                B_OUT:if(s_axi_bready)state<=IDLE;
                R_SEND:if(m_axi_arvalid && m_axi_arready)begin
                    m_axi_arvalid<=0;state<=R_RESP;
                end
                R_RESP:if(m_axi_rvalid && m_axi_rready)begin
                    s_axi_rresp<=permitted && authority_live ? m_axi_rresp:2'b11;
                    s_axi_rdata<=permitted && authority_live && m_axi_rresp==0 ?
                        ({96'd0,m_axi_rdata} << (32*lane)):128'd0;
                    state<=R_OUT;
                end
                R_OUT:if(s_axi_rready)begin
                    left<=left-1'b1;
                    if(left==1)state<=IDLE;
                end
                default:state<=IDLE;
            endcase
        end
    end
endmodule
