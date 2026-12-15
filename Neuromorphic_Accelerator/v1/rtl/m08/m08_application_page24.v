// M08.5.2 NPA1 256B page computation candidate, independent of DMA.
// Seven 32B records; little-endian word order matches PC model.
// One shared arithmetic unit; scratch updates private until whole page valid.
// A fault is sticky until reset; no published partial page, no retry on fault.
// Inputs sampled once on start; start while busy faults. No AXI or authority.
module m08_application_page24(
    input wire clk,resetn,start,
    input wire [2:0] expected_page,
    input wire [4:0] expected_tick,
    input wire [2047:0] page_in,
    input wire [447:0] currents_in,
    output wire busy,
    output reg done,fault,
    output reg [2047:0] page_out,
    output reg [6:0] spikes_out
);
    localparam IDLE=2'd0,ROWS=2'd1,COMMIT=2'd2,FAILED=2'd3;
    reg [1:0] phase;
    reg [2:0] row;
    reg [4:0] tick;
    reg [2047:0] scratch;
    reg [447:0] currents;
    reg [6:0] scratch_spikes;
    assign busy=phase==ROWS || phase==COMMIT;
    wire [255:0] record=scratch[256+row*256+:256];
    wire [31:0] cur=record[31:0],vol=record[63:32],rf=record[95:64],
        count=record[127:96],th=record[159:128],bias=record[191:160],
        rst=record[223:192],dec=record[255:224];
    function valid24;
        input [31:0] x;
        begin valid24=x[31:24]=={8{x[23]}};end
    endfunction
    wire header_ok=expected_page<6 && expected_tick<26 &&
        page_in[31:0]==32'h3141504e && page_in[63:32]==1 &&
        page_in[95:64]=={29'd0,expected_page} &&
        page_in[127:96]=={27'd0,expected_tick} &&
        page_in[159:128]==7 && page_in[255:160]==0;
    wire record_ok=valid24(cur) && valid24(vol) && valid24(th) &&
        valid24(bias) && valid24(rst) && $signed(th)>$signed(rst) &&
        dec[15:0]<=4096 && dec[31:16]<=4096 && count<={27'd0,tick};
    wire signed [23:0] nc,nv;
    wire [15:0] nr;
    wire fired;
    m08_application_lif24 lif(
        .current(cur[23:0]),.voltage(vol[23:0]),.threshold(th[23:0]),
        .bias(bias[23:0]),.reset_voltage(rst[23:0]),
        .current_decay(dec[15:0]),.voltage_decay(dec[31:16]),
        .refractory(rf[15:0]),.refractory_ticks(rf[31:16]),
        .received(currents[row*64+:64]),.next_current(nc),.next_voltage(nv),
        .next_refractory(nr),.spike(fired));
    always @(posedge clk) begin
        if(!resetn)begin
            phase<=IDLE;row<=0;tick<=0;scratch<=0;currents<=0;
            scratch_spikes<=0;page_out<=0;spikes_out<=0;done<=0;fault<=0;
        end else begin
            done<=0;
            if(start && busy)begin phase<=FAILED;fault<=1;end
            else case(phase)
                IDLE:if(start)begin
                    if(!header_ok)begin phase<=FAILED;fault<=1;end
                    else begin
                        scratch<=page_in;currents<=currents_in;tick<=expected_tick;
                        scratch_spikes<=0;row<=0;phase<=ROWS;
                    end
                end
                ROWS:begin
                    if(!record_ok)begin phase<=FAILED;fault<=1;end
                    else begin
                        scratch[256+row*256+:128]<=
                            {count+{31'd0,fired},rf[31:16],nr,
                             {8{nv[23]}},nv,{8{nc[23]}},nc};
                        scratch_spikes[row]<=fired;
                        if(row==6)begin
                            scratch[127:96]<={27'd0,tick}+32'd1;
                            phase<=COMMIT;
                        end else row<=row+3'd1;
                    end
                end
                COMMIT:begin
                    page_out<=scratch;spikes_out<=scratch_spikes;
                    done<=1;phase<=IDLE;
                end
                FAILED:phase<=FAILED;
                default:begin phase<=FAILED;fault<=1;end
            endcase
        end
    end
endmodule
