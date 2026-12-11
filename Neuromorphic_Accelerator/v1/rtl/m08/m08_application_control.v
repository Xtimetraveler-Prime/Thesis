// NAP1 processor CSR endpoint, downstream of the reviewed normal AXI bridge.
// Retains split AW/W and responses across operational reset. Cold reset only.
// No normal register can set lease/base/generation, ARM or clear a fault.
module m08_application_control #(
    parameter integer HIDDEN=32, LANES=8, TRACE=1
)(
    input wire clk, retention_resetn, authority_live,
    input wire engine_ready, engine_fault, engine_result_valid,
    input wire [31:0] result_frame, result_generation,
    input wire [4:0] result_tick,
    input wire [31:0] completed_read_bursts, completed_write_bursts, completed_axi_bytes,
    output reg cmd_valid, cmd_run_tick, stop, fault,
    output reg [31:0] cmd_frame,
    output reg [4:0] cmd_tick,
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
    localparam integer G=(HIDDEN+10+LANES-1)/LANES,F=(LANES+6)/7;
    localparam [31:0] WINDOW_BYTES=256*G*(F+1);
    localparam [31:0] GEOMETRY=(HIDDEN<<16)|(LANES<<8)|TRACE;
    reg aw_pending,w_pending;
    reg [11:0] awaddr;
    reg [2:0] awprot;
    reg [31:0] wdata,frame_stage;
    reg [3:0] wstrb;
    reg frame_staged;
    wire live=authority_live && !fault && !stop && !engine_fault;
    wire ready=live && engine_ready && !cmd_valid;
    wire result_live=live && engine_result_valid && !cmd_valid;
    assign s_axi_awready=retention_resetn && !aw_pending && !s_axi_bvalid;
    assign s_axi_wready=retention_resetn && !w_pending && !s_axi_bvalid;
    assign s_axi_arready=retention_resetn && !s_axi_rvalid;
    always @(posedge clk)begin
        if(!retention_resetn)begin
            aw_pending<=0;w_pending<=0;awaddr<=0;awprot<=0;wdata<=0;wstrb<=0;
            s_axi_bvalid<=0;s_axi_bresp<=0;s_axi_rvalid<=0;s_axi_rresp<=0;s_axi_rdata<=0;
            frame_stage<=0;frame_staged<=0;cmd_valid<=0;cmd_frame<=0;cmd_tick<=0;
            cmd_run_tick<=0;stop<=0;fault<=0;
        end else begin
            cmd_valid<=0;
            if(s_axi_awvalid && s_axi_awready)begin
                aw_pending<=1;awaddr<=s_axi_awaddr;awprot<=s_axi_awprot;
            end
            if(s_axi_wvalid && s_axi_wready)begin
                w_pending<=1;wdata<=s_axi_wdata;wstrb<=s_axi_wstrb;
            end
            if(s_axi_bvalid && s_axi_bready)s_axi_bvalid<=0;
            if(aw_pending && w_pending && !s_axi_bvalid)begin
                aw_pending<=0;w_pending<=0;s_axi_bvalid<=1;s_axi_bresp<=2'b11;
                if(live && awprot==3'b011 && wstrb==4'hf)begin
                    case(awaddr)
                        12'h020:if(ready && !frame_staged && wdata!=0)begin
                            frame_stage<=wdata;frame_staged<=1;s_axi_bresp<=0;
                        end else begin fault<=1;stop<=1;end
                        // Exact command word: bit8 RUN, bits4:0 tick. No extra bits.
                        12'h024:if(ready && frame_staged &&
                            (wdata & 32'hfffffee0)==0 &&
                            (wdata[8]?(wdata[4:0]<26):(wdata==0)))begin
                            cmd_frame<=frame_stage;cmd_tick<=wdata[4:0];
                            cmd_run_tick<=wdata[8];cmd_valid<=1;frame_staged<=0;
                            s_axi_bresp<=0;
                        end else begin fault<=1;stop<=1;end
                        12'h028:if(wdata==32'h53544f50)begin
                            stop<=1;frame_staged<=0;s_axi_bresp<=0;
                        end else begin fault<=1;stop<=1;end
                        default:begin fault<=1;stop<=1;end
                    endcase
                end
                // A late forwarded write after authority loss cannot dispatch.
                else if(authority_live && !fault && !stop && !engine_fault)begin
                    fault<=1;stop<=1;
                end
            end
            if(s_axi_rvalid && s_axi_rready)s_axi_rvalid<=0;
            if(s_axi_arvalid && s_axi_arready)begin
                s_axi_rvalid<=1;s_axi_rresp<=0;s_axi_rdata<=0;
                if(!authority_live || s_axi_arprot!=3'b011)s_axi_rresp<=2'b11;
                else case(s_axi_araddr)
                    12'h000:s_axi_rdata<=32'h3143504e; // NPC1
                    12'h004:s_axi_rdata<=32'h00010000;
                    12'h008:s_axi_rdata<=GEOMETRY;
                    12'h00c:s_axi_rdata<=WINDOW_BYTES;
                    12'h010:s_axi_rdata<={27'd0,frame_staged,stop,(fault||engine_fault),result_live,ready};
                    12'h014:s_axi_rdata<=result_live?result_generation:0;
                    12'h018:s_axi_rdata<=result_live?result_frame:0;
                    12'h01c:s_axi_rdata<=result_live?{27'd0,result_tick}:0;
                    12'h030:s_axi_rdata<=completed_read_bursts;
                    12'h034:s_axi_rdata<=completed_write_bursts;
                    12'h038:s_axi_rdata<=completed_axi_bytes;
                    default:s_axi_rresp<=2'b11;
                endcase
            end
        end
    end
endmodule
