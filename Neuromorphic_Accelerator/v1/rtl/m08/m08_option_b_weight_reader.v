// Standalone NWB1 signed8 reader for two frozen geometries.
// Relative 16-byte beat requests to an ABSTRACT one-response memory port,
// not AXI. No header/digest verifier; trusted offline admission is required.
// req_valid held until req_ready, even if fault arrives after presentation.
// A response is allowed only after a request handshake (not same edge).
// One outstanding beat. Fault is terminal; drain that beat if it arrives,
// no retry, no new requests, no assertion of global drain or safe release.
// out_valid is provisional local data, explicitly cancelled by a fault.
// Only genuine cold reset may clear state; external deadline/fault source
// must remain available. No clock-domain crossing.
module m08_option_b_weight_reader #(
    parameter integer HIDDEN=32
)(
    input wire clk,cold_resetn,fault_in,
    input wire row_valid,
    output wire row_ready,
    input wire row_layer,
    input wire [9:0] row_axon,
    output wire req_valid,
    input wire req_ready,
    output reg [19:0] req_offset,
    input wire rsp_valid,
    output wire rsp_ready,
    input wire [127:0] rsp_data,
    input wire rsp_error,
    output wire out_valid,
    input wire out_ready,
    output reg [127:0] out_data,
    output wire [15:0] out_mask,
    output reg [9:0] out_dest,
    output wire out_last,
    output reg fault,
    output wire busy,
    output wire debt
);
    localparam integer IN_STRIDE=((HIDDEN+15)/16)*16;
    localparam integer OUT_IMAGE=((64+784*IN_STRIDE+255)/256)*256;
    localparam [2:0] IDLE=0,REQ=1,WAIT_RSP=2,OUT=3,FAILED=4;
    reg [2:0] state;
    reg [10:0] remaining;
    integer i;
    reg bad_pad;
    wire safe_geometry=HIDDEN==32 || HIDDEN==1000;
    wire unsafe_now=fault || fault_in || !safe_geometry ||
                    (rsp_valid && state!=WAIT_RSP);
    assign row_ready=cold_resetn && state==IDLE && !unsafe_now;
    assign req_valid=cold_resetn && state==REQ;
    assign rsp_ready=cold_resetn && state==WAIT_RSP;
    assign out_valid=cold_resetn && state==OUT && !unsafe_now;
    assign out_mask=remaining>=16 ? 16'hffff : (16'hffff>>(16-remaining));
    assign out_last=remaining<=16;
    assign busy=state==REQ || state==WAIT_RSP || state==OUT;
    assign debt=state==REQ || state==WAIT_RSP;
    always @* begin
        bad_pad=0;
        for(i=0;i<16;i=i+1)
            if(!out_mask[i] && rsp_data[8*i+:8]!=0) bad_pad=1;
    end
    always @(posedge clk) begin
        if(!cold_resetn) begin
            state<=IDLE;fault<=0;req_offset<=0;out_dest<=0;remaining<=0;out_data<=0;
        end else begin
            if(unsafe_now)fault<=1;
            case(state)
                IDLE:begin
                    if(unsafe_now)state<=FAILED;
                    else if(row_valid)begin
                        if((!row_layer && row_axon>=784) ||
                           (row_layer && row_axon>=HIDDEN))begin
                            fault<=1;state<=FAILED;
                        end else begin
                            // All arithmetic bounded by fixed geometry before launch.
                            req_offset<=row_layer ? OUT_IMAGE+64+16*row_axon :
                                                    64+IN_STRIDE*row_axon;
                            remaining<=row_layer ? 11'd10 : HIDDEN;
                            out_dest<=0;state<=REQ;
                        end
                    end
                end
                REQ:begin
                    // Never withdraw a previously offered request.
                    if(req_ready)state<=WAIT_RSP;
                end
                WAIT_RSP:begin
                    if(rsp_valid)begin
                        if(unsafe_now || rsp_error || bad_pad)begin
                            fault<=1;state<=FAILED;
                        end else begin
                            out_data<=rsp_data;state<=OUT;
                        end
                    end
                end
                OUT:begin
                    if(unsafe_now)state<=FAILED;
                    else if(out_ready)begin
                        if(out_last)state<=IDLE;
                        else begin
                            req_offset<=req_offset+20'd16;
                            remaining<=remaining-11'd16;
                            out_dest<=out_dest+10'd16;
                            state<=REQ;
                        end
                    end
                end
                default:begin fault<=1;state<=FAILED;end
            endcase
        end
    end
endmodule
