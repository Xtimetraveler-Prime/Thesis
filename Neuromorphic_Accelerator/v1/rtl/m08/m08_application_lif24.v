// M08.5.2 source candidate: one signed24 neuron, signed64 received current.
// Match v3 P06 integer semantics, including saturation before decay,
// round away from zero, pre-decay current for voltage, strict threshold.
// No connection to accepted Test4 bitstream or authority.
module m08_application_lif24(
    input wire signed [23:0] current,voltage,threshold,bias,reset_voltage,
    input wire [15:0] current_decay,voltage_decay,refractory,refractory_ticks,
    input wire signed [63:0] received,
    output reg signed [23:0] next_current,next_voltage,
    output reg [15:0] next_refractory,
    output reg spike
);
    function signed [23:0] sat24;
        input signed [64:0] x;
        begin
            if(x>65'sd8388607)sat24=24'sh7fffff;
            else if(x< -65'sd8388608)sat24=24'sh800000;
            else sat24=x[23:0];
        end
    endfunction
    function signed [64:0] sx24;
        input signed [23:0] x;
        begin sx24={{41{x[23]}},x};end
    endfunction
    function signed [64:0] removed;
        input signed [23:0] x;
        input [15:0] decay;
        reg [23:0] mag;
        reg [39:0] product;
        reg [40:0] rounded;
        begin
            mag=x[23] ? (~x+24'd1) : x;
            product=mag*decay;
            rounded=({1'b0,product}+41'd4095)>>12;
            removed=x[23] ? -$signed({24'd0,rounded}) : $signed({24'd0,rounded});
        end
    endfunction
    reg signed [23:0] work,decayed,candidate;
    always @* begin
        work=sat24(sx24(current)+$signed({received[63],received}));
        next_current=sat24(sx24(work)-removed(work,current_decay));
        decayed=sat24(sx24(voltage)-removed(voltage,voltage_decay));
        candidate=sat24(sx24(decayed)+sx24(work)+sx24(bias));
        spike=0;next_voltage=candidate;next_refractory=0;
        if(refractory!=0)begin
            next_voltage=reset_voltage;
            next_refractory=refractory-16'd1;
        end else if($signed(candidate)>$signed(threshold))begin
            spike=1;next_voltage=reset_voltage;
            next_refractory=refractory_ticks==0 ? 16'd0 : refractory_ticks-16'd1;
        end
    end
endmodule
