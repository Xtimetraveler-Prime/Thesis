// Separate variable-length read-only retained observation. Counts/quiet
// are necessary local evidence, not a global drain or allocation release.
module m08_option_b_read_observer #(
    parameter integer HIDDEN=32,
    parameter [63:0] BASE=64'h7fe00000
)(
    input wire clk,retention_resetn,local_reset,
    input wire awvalid,awready,wvalid,wready,bvalid,bready,
    input wire arvalid,arready,rvalid,rready,
    input wire [74:0] aw_payload,ar_payload,
    input wire [144:0] w_payload,
    input wire [2:0] b_payload,
    input wire [131:0] r_payload,
    output wire aw_open,
    output wire [4:0] w_beats,
    output reg [4:0] r_remaining,
    output reg fault,
    output wire quiet,
    output wire [159:0] counts
);
    localparam integer STRIDE=((HIDDEN+15)/16)*16;
    localparam integer IN_END=64+784*STRIDE;
    localparam integer OUT_BASE=((IN_END+255)/256)*256+64;
    localparam integer OUT_END=OUT_BASE+16*HIDDEN;
    reg [31:0] ar_count,r_count;
    reg ar_stall,r_stall,poison;
    reg [74:0] ar_q;
    reg [131:0] r_q;
    wire [48:0] address=ar_payload[73:25];
    wire [63:0] offset={15'd0,address}-BASE;
    wire [8:0] beats={1'b0,ar_payload[24:17]}+9'd1;
    wire [63:0] extent=offset+16*beats;
    wire legal=(HIDDEN==32||HIDDEN==1000)&&BASE[11:0]==0&&
        ar_payload[74]==0&&ar_payload[16:14]==4&&ar_payload[13:12]==1&&
        !ar_payload[11]&&address[3:0]==0&&beats<=16&&
        {1'b0,address[11:0]}+16*beats<=4096&&address>=BASE&&
        ((offset>=64&&extent<=IN_END&&((offset-64)%STRIDE)+16*beats<=STRIDE)||
         (offset>=OUT_BASE&&extent<=OUT_END&&beats==1));
    assign aw_open=0;assign w_beats=0;
    assign counts={96'd0,ar_count,r_count};
    assign quiet=!fault&&!poison&&r_remaining==0&&!ar_stall&&!r_stall&&
                 !(awvalid||wvalid||bvalid||arvalid||rvalid);
    always @(posedge clk)begin
        if(!retention_resetn)begin
            fault<=0;poison<=0;ar_count<=0;r_count<=0;r_remaining<=0;
            ar_stall<=0;r_stall<=0;ar_q<=0;r_q<=0;
        end else begin
            if(local_reset||awvalid||wvalid||bvalid||
               (ar_stall&&(!arvalid||ar_payload!=ar_q))||
               (r_stall&&(!rvalid||r_payload!=r_q)))fault<=1;
            ar_stall<=arvalid&&!arready;r_stall<=rvalid&&!rready;
            ar_q<=ar_payload;r_q<=r_payload;
            if(arvalid&&(!legal||r_remaining!=0))fault<=1;
            if(arvalid&&arready)begin
                if(ar_count==32'hffffffff)fault<=1;else ar_count<=ar_count+1'b1;
                if(!legal||r_remaining!=0)begin fault<=1;poison<=1;end
                else r_remaining<=beats[4:0];
            end
            if(rvalid&&(r_remaining==0||r_payload[131]||
                 r_payload[0]!=(r_remaining==1)||r_payload[2:1]!=0))fault<=1;
            if(rvalid&&rready)begin
                if(r_count==32'hffffffff)fault<=1;else r_count<=r_count+1'b1;
                if(r_remaining==0||r_payload[131]||r_payload[0]!=(r_remaining==1)||
                    (arvalid&&arready))begin fault<=1;poison<=1;end
                else if(!poison)r_remaining<=r_remaining-1'b1;
            end
        end
    end
endmodule
