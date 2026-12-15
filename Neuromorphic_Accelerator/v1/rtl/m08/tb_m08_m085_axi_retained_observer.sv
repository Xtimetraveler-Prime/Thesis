`timescale 1ns/1ps
module tb_m08_m085_axi_retained_observer;
    reg clk=0;
    always #5 clk=~clk;
    reg retention_resetn=0,local_reset=0,admission_closed=0;
    // Two separate observations, driven by a fixed-shape synthetic link.
    reg [4:0] v=0,ready=0,dv=0,dr=0;
    reg [74:0] aw_payload=0,ar_payload=0;
    reg [144:0] w_payload=0;
    reg [2:0] b_payload=0;
    reg [131:0] r_payload=0;
    wire aw_open,daw_open,fault,dfault,quiet,dquiet,observed_quiet;
    wire [4:0] w_beats,r_remaining,dw,rr;
    wire [159:0] counts,dcounts;
    m08_m085_axi_retained_observer source(
        .clk(clk),.retention_resetn(retention_resetn),.local_reset(local_reset),
        .awvalid(v[0]),.awready(ready[0]),.wvalid(v[1]),.wready(ready[1]),
        .bvalid(v[2]),.bready(ready[2]),.arvalid(v[3]),.arready(ready[3]),
        .rvalid(v[4]),.rready(ready[4]),
        .aw_payload(aw_payload),.ar_payload(ar_payload),.w_payload(w_payload),
        .b_payload(b_payload),.r_payload(r_payload),
        .aw_open(aw_open),.w_beats(w_beats),.r_remaining(r_remaining),
        .fault(fault),.quiet(quiet),.counts(counts)
    );
    m08_m085_axi_retained_observer downstream(
        .clk(clk),.retention_resetn(retention_resetn),.local_reset(local_reset),
        .awvalid(dv[0]),.awready(dr[0]),.wvalid(dv[1]),.wready(dr[1]),
        .bvalid(dv[2]),.bready(dr[2]),.arvalid(dv[3]),.arready(dr[3]),
        .rvalid(dv[4]),.rready(dr[4]),
        .aw_payload(aw_payload),.ar_payload(ar_payload),.w_payload(w_payload),
        .b_payload(b_payload),.r_payload(r_payload),
        .aw_open(daw_open),.w_beats(dw),.r_remaining(rr),
        .fault(dfault),.quiet(dquiet),.counts(dcounts)
    );
    m08_m085_axi_two_cut_observation compare_cuts(
        .admission_closed(admission_closed),.source_quiet(quiet),
        .downstream_quiet(dquiet),.source_fault(fault),.downstream_fault(dfault),
        .source_counts(counts),.downstream_counts(dcounts),
        .observed_quiet(observed_quiet)
    );
    integer which,i;
    task tick; begin @(posedge clk); #1; end endtask
    task check;
        input condition;
        input [8*100-1:0] msg;
        begin if(condition!==1'b1) $fatal(1,"case %0d: %0s",which,msg); end
    endtask
    task xfer;
        input [4:0] sv,dsv;
        begin v=sv;ready=sv;dv=dsv;dr=dsv;tick;v=0;dv=0;#1;end
    endtask
    initial begin
        if (!$value$plusargs("CASE=%d",which)) which=0;
        aw_payload={1'b0,49'h1000,8'd15,3'd4,2'b01,1'b0,4'b0011,3'b0,4'b0};
        ar_payload=aw_payload;
        tick; retention_resetn=1;tick;
        case(which)
            0:begin // W-before-AW, delayed downstream forwarding and stalled B
                for(i=0;i<16;i=i+1) begin
                    w_payload={128'hfeed,16'hffff,(i==15)};
                    xfer(2,2);
                end
                check(!quiet && !dquiet && !aw_open && w_beats==16,"W-only debt");
                xfer(1,0); admission_closed=1;
                xfer(0,1);
                xfer(0,4);
                v=4; ready=0; tick; tick;
                check(!observed_quiet && aw_open && dquiet,"B backpressured at source");
                ready=4;tick;v=0;#1;
                check(observed_quiet && !fault && !dfault &&
                      counts=={32'd1,32'd16,32'd1,32'd0,32'd0},"matched observed completion");
            end
            1:begin // both empty does not imply matched cut counts
                xfer(8,0);
                for(i=0;i<16;i=i+1) begin
                    r_payload={1'b0,128'hbeef,2'b0,(i==15)};
                    xfer(16,0);
                end
                admission_closed=1; #1;
                check(quiet && dquiet && !fault && !dfault &&
                      counts!=dcounts && !observed_quiet,"unmatched counts deny observation");
            end
            2:begin // reset cannot erase W-before-AW
                w_payload={128'hfeed,16'hffff,1'b0};xfer(2,2);
                local_reset=1;tick;local_reset=0;admission_closed=1;#1;
                check(w_beats==1 && dw==1 && fault && dfault &&
                      !observed_quiet,"retained W debt after operational reset");
            end
            3,4:begin // stalled response withdrawal or mutation
                xfer(8,8);
                r_payload={1'b0,128'hbeef,2'b0,1'b0};
                v=16; ready=0; tick;
                if(which==3) v=0;
                else r_payload={1'b0,128'hdead,2'b0,1'b0};
                tick;
                check(fault && r_remaining==16 && !observed_quiet,
                      "stalled R cannot disappear/change");
            end
            5:begin // same-cycle AW and W, B must wait for final W
                w_payload={128'hfeed,16'hffff,1'b0};xfer(3,3);
                check(aw_open && w_beats==1 && !fault,"simultaneous AW/W");
                xfer(4,4);
                check(fault && dfault && aw_open && w_beats==1,
                      "early B cannot discharge write");
            end
            6:begin // delayed downstream read, no quiet until last source beat
                xfer(8,0); admission_closed=1; xfer(0,8);
                for(i=0;i<16;i=i+1) begin
                    r_payload={1'b0,128'hbeef,2'b0,(i==15)};
                    xfer(0,16);
                    if(i==15) check(dquiet && !quiet && !observed_quiet,"late source R debt");
                    xfer(16,0);
                end
                check(observed_quiet && !fault && !dfault,"matched read observations");
                r_payload={1'b0,128'hbeef,2'b0,1'b1};
                xfer(0,16);
                check(dfault && !observed_quiet,"orphan downstream late R invalidates observation");
            end
            7:begin // invalid burst geometry
                aw_payload[24:17]=8'd7; xfer(1,1);
                check(fault && dfault && aw_open && !observed_quiet,"invalid shape quarantined");
            end
            default:$fatal(1,"unknown case");
        endcase
        $display("M085_RETAINED_OBSERVER_RTL_PASS case=%0d",which);
        $finish;
    end
    initial begin #100000;$fatal(1,"watchdog");end
endmodule
