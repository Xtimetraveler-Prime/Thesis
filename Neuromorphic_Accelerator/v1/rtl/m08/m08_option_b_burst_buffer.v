// Offline abstract INCR burst, <=16 beats, one NWB1 row and 4KiB page.
// Physical base must be page aligned. One 256-byte buffer, sequential reader.
// Offered requests and accepted response obligations survive terminal faults.
// Malformed LAST retains poisoned debt until genuine cold reset.
// Not a full AXI master, no ID/translation/CDC/authority.
module m08_option_b_burst_buffer #(parameter integer HIDDEN=32)(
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
    output reg [4:0] d_req_beats,
    input wire d_rsp_valid,
    output wire d_rsp_ready,
    input wire [127:0] d_rsp_data,
    input wire d_rsp_error,d_rsp_last,
    output reg fault,
    output wire busy,debt
);
    localparam integer STRIDE=((HIDDEN+15)/16)*16;
    localparam integer IN_END=64+784*STRIDE;
    localparam integer OUT_BASE=((IN_END+255)/256)*256+64;
    localparam integer OUT_END=OUT_BASE+16*HIDDEN;
    localparam [2:0] IDLE=0,SEND=1,WAIT_RSP=2,RESP=3,FAILED=4;
    reg [2:0] state;
    reg [127:0] buffer[0:15];
    reg valid,poison;
    reg [4:0] received,buf_len;
    reg [19:0] buf_base;
    wire in_range=u_req_offset>=64 && u_req_offset<IN_END;
    wire out_range=u_req_offset>=OUT_BASE && u_req_offset<OUT_END;
    wire legal=(HIDDEN==32||HIDDEN==1000)&&u_req_offset[3:0]==0&&(in_range||out_range);
    wire [19:0] distance=u_req_offset-buf_base;
    wire hit=valid && u_req_offset>=buf_base && distance<16*buf_len;
    integer row_left,page_left,length;
    always @* begin
        row_left=in_range ? (STRIDE-((u_req_offset-64)%STRIDE))/16 : 1;
        page_left=(4096-{20'd0,u_req_offset[11:0]})/16;
        length=row_left<page_left?row_left:page_left;
        if(length>16)length=16;
    end
    wire unsafe_now=fault||fault_in||(d_rsp_valid&&state!=WAIT_RSP);
    assign u_req_ready=cold_resetn&&(state==IDLE||state==FAILED);
    assign u_rsp_valid=cold_resetn&&state==RESP;
    assign d_req_valid=cold_resetn&&state==SEND;
    assign d_rsp_ready=cold_resetn&&state==WAIT_RSP;
    assign debt=poison||state==SEND||state==WAIT_RSP;
    assign busy=state==SEND||state==WAIT_RSP||state==RESP||poison;
    always @(posedge clk)begin
        if(!cold_resetn)begin
            state<=IDLE;fault<=0;poison<=0;valid<=0;received<=0;
            buf_base<=0;buf_len<=0;d_req_offset<=0;d_req_beats<=0;
            u_rsp_data<=0;u_rsp_error<=0;
        end else begin
            if(unsafe_now)begin fault<=1;valid<=0;end
            case(state)
                IDLE,FAILED:begin
                    if(u_req_valid&&u_req_ready)begin
                        if(unsafe_now||!legal||state==FAILED)begin
                            fault<=1;valid<=0;u_rsp_data<=0;u_rsp_error<=1;state<=RESP;
                        end else if(hit)begin
                            u_rsp_data<=buffer[distance>>4];u_rsp_error<=0;state<=RESP;
                            if(distance==16*(buf_len-1))valid<=0;
                        end else begin
                            valid<=0;d_req_offset<=u_req_offset;d_req_beats<=length;
                            received<=0;state<=SEND;
                        end
                    end else if(unsafe_now)state<=FAILED;
                end
                SEND:if(d_req_ready)state<=WAIT_RSP;
                WAIT_RSP:if(d_rsp_valid)begin
                    if(d_rsp_last!=(received+1==d_req_beats))begin
                        poison<=1;fault<=1;valid<=0;u_rsp_data<=0;u_rsp_error<=1;state<=RESP;
                    end else begin
                        if(unsafe_now||d_rsp_error)begin fault<=1;valid<=0;end
                        else buffer[received]<=d_rsp_data;
                        received<=received+1'b1;
                        if(d_rsp_last)begin
                            if(unsafe_now||d_rsp_error)begin
                                valid<=0;u_rsp_data<=0;u_rsp_error<=1;
                            end else begin
                                valid<=d_req_beats>1;buf_base<=d_req_offset;buf_len<=d_req_beats;
                                u_rsp_data<=received==0?d_rsp_data:buffer[0];u_rsp_error<=0;
                            end
                            state<=RESP;
                        end
                    end
                end
                RESP:if(u_rsp_ready)state<=unsafe_now?FAILED:IDLE;
                default:begin state<=FAILED;fault<=1;valid<=0;end
            endcase
        end
    end
endmodule
