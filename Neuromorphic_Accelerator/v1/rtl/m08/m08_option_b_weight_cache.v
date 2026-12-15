// Offline immutable-weight cache, one upstream and one downstream beat.
// No AXI, CDC or physical admission. Cache identity must remain bound to
// the same immutable NWB1 images for the entire genuine cold-reset epoch.
// Readout partition is collision-free; input partition direct mapped.
// On fault, reject new downstream reads and retain offered/accepted debt.
// A locally cancelled upstream read receives an error, not a fake success.
// A downstream response is legal only after request handshake.
module m08_option_b_weight_cache #(
    parameter integer HIDDEN=32,
    parameter integer INPUT_LINES=(HIDDEN==32?2048:4096)
)(
    input wire clk,cold_resetn,fault_in,
    input wire u_req_valid,
    output wire u_req_ready,
    input wire [19:0] u_req_offset,
    output wire u_rsp_valid,
    input wire u_rsp_ready,
    output reg [127:0] u_rsp_data,
    output reg u_rsp_error,
    output wire d_req_valid,
    input wire d_req_ready,
    output reg [19:0] d_req_offset,
    input wire d_rsp_valid,
    output wire d_rsp_ready,
    input wire [127:0] d_rsp_data,
    input wire d_rsp_error,
    output reg fault,
    output wire busy,debt
);
    localparam integer STRIDE=((HIDDEN+15)/16)*16;
    localparam integer IN_END=64+784*STRIDE;
    localparam integer OUT_BASE=((IN_END+255)/256)*256+64;
    localparam integer OUT_END=OUT_BASE+16*HIDDEN;
    localparam integer LINES=INPUT_LINES+HIDDEN;
    localparam integer IW=$clog2(LINES);
    localparam [2:0] IDLE=0,LOOKUP=1,SEND=2,WAIT_RSP=3,RESP=4,FAILED=5;
    reg [2:0] state;
    reg [LINES-1:0] valid;
    reg [19:0] tags[0:LINES-1];
    reg [127:0] data[0:LINES-1];
    reg [IW-1:0] slot;
    wire in_range=u_req_offset>=64 && u_req_offset<IN_END;
    wire out_range=u_req_offset>=OUT_BASE && u_req_offset<OUT_END;
    wire legal=(HIDDEN==32||HIDDEN==1000) && INPUT_LINES>0 &&
               ((INPUT_LINES&(INPUT_LINES-1))==0) &&
               u_req_offset[3:0]==0 && (in_range||out_range);
    wire [19:0] in_beat=(u_req_offset-20'd64)>>4;
    wire [19:0] out_beat=(u_req_offset-OUT_BASE)>>4;
    wire [IW-1:0] target=out_range ? INPUT_LINES+out_beat : in_beat&(INPUT_LINES-1);
    wire unsafe_now=fault || fault_in || (d_rsp_valid && state!=WAIT_RSP);
    assign u_req_ready=cold_resetn && (state==IDLE || state==FAILED);
    assign u_rsp_valid=cold_resetn && state==RESP;
    assign d_req_valid=cold_resetn && state==SEND;
    assign d_rsp_ready=cold_resetn && state==WAIT_RSP;
    assign busy=state==LOOKUP||state==SEND||state==WAIT_RSP||state==RESP;
    assign debt=state==SEND||state==WAIT_RSP;
    always @(posedge clk)begin
        if(!cold_resetn)begin
            state<=IDLE;valid<=0;slot<=0;fault<=0;d_req_offset<=0;
            u_rsp_data<=0;u_rsp_error<=0;
        end else begin
            if(unsafe_now)fault<=1;
            case(state)
                IDLE,FAILED:begin
                    if(u_req_valid && u_req_ready)begin
                        if(unsafe_now||!legal||state==FAILED)begin
                            fault<=1;u_rsp_error<=1;u_rsp_data<=0;state<=RESP;
                        end else begin
                            slot<=target;d_req_offset<=u_req_offset;state<=LOOKUP;
                        end
                    end else if(unsafe_now)state<=FAILED;
                end
                LOOKUP:begin
                    if(unsafe_now)begin u_rsp_error<=1;u_rsp_data<=0;state<=RESP;end
                    else if(valid[slot] && tags[slot]==d_req_offset)begin
                        u_rsp_data<=data[slot];u_rsp_error<=0;state<=RESP;
                    end else state<=SEND;
                end
                SEND:if(d_req_ready)state<=WAIT_RSP;
                WAIT_RSP:if(d_rsp_valid)begin
                    if(unsafe_now||d_rsp_error)begin
                        fault<=1;u_rsp_data<=0;u_rsp_error<=1;
                    end else begin
                        valid[slot]<=1;tags[slot]<=d_req_offset;data[slot]<=d_rsp_data;
                        u_rsp_data<=d_rsp_data;u_rsp_error<=0;
                    end
                    state<=RESP;
                end
                RESP:if(u_rsp_ready)state<=unsafe_now?FAILED:IDLE;
                default:begin fault<=1;state<=FAILED;end
            endcase
        end
    end
endmodule
