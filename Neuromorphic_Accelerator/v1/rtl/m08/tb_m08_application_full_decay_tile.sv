// Six parallel seven-lane tiles; compare every lane to independent oracle
// vectors AND a real general arithmetic lane. Readout is derived from actual
// prior RTL spikes, never from expected masks. No board/AXI.
module tb_m08_application_full_decay_tile;
    localparam N=42, ROWS=7;
    reg clk=0;always #5 clk=~clk;
    reg resetn=0,frame_start=0,tick_start=0;
    reg [31:0] frame_id=0;
    reg [4:0] tick=0;
    reg [256*N-1:0] initial_records=0;
    reg [64*N-1:0] received=0;
    wire [5:0] active,done,fault;
    wire [N-1:0] spikes;
    wire [5*N-1:0] counts;
    wire [24*N-1:0] voltages;
    wire [29:0] next_ticks;
    genvar g;
    generate for(g=0;g<6;g=g+1)begin: tile
        m08_application_full_decay_tile #(.LANES(7),.HIDDEN_LANES(g<4?7:g==4?4:0)) dut(
            .clk(clk),.resetn(resetn),.frame_start(frame_start),.tick_start(tick_start),
            .frame_id(frame_id),.tick(tick),.initial_records(initial_records[g*1792+:1792]),
            .received(received[g*448+:448]),.active(active[g]),.done(done[g]),.fault(fault[g]),
            .spikes(spikes[g*7+:7]),.counts(counts[g*35+:35]),
            .voltages(voltages[g*168+:168]),.next_tick(next_ticks[g*5+:5]));
    end endgenerate
    // Separate real general RTL state; no specialized output fed to its state.
    reg [24*N-1:0] general_v=0,general_c=0;
    reg [16*N-1:0] general_r=0;
    reg [5*N-1:0] general_counts=0;
    wire [24*N-1:0] general_nv,general_nc;
    wire [16*N-1:0] general_nr;
    wire [N-1:0] general_spikes;
    generate for(g=0;g<N;g=g+1)begin: general_lane
        localparam [23:0] TH=g<32?24'd32:24'd8;
        m08_application_lif24 oracle(
            .current(general_c[g*24+:24]),.voltage(general_v[g*24+:24]),.threshold(TH),
            .bias(24'd0),.reset_voltage(24'd0),.current_decay(16'd4096),
            .voltage_decay(16'd4096),.refractory(general_r[g*16+:16]),.refractory_ticks(16'd0),
            .received(received[g*64+:64]),.next_current(general_nc[g*24+:24]),
            .next_voltage(general_nv[g*24+:24]),.next_refractory(general_nr[g*16+:16]),
            .spike(general_spikes[g]));
    end endgenerate
    // Four frames x 26 ticks: hidden currents, expected state/counts/spikes.
    reg [3307:0] vectors[0:103];
    reg [2047:0] hidden_currents;
    reg [1007:0] want_v,old_v;
    reg [209:0] want_counts,old_counts;
    reg [41:0] want_spikes,old_spikes;
    reg [4095:0] filename;
    reg signed [63:0] total;
    integer i,j,k,f,t,n,negatives;
    task cycle;begin @(posedge clk);#1;@(negedge clk);end endtask
    task config_records;
        begin
            for(j=0;j<N;j=j+1)
                initial_records[j*256+:256]={32'h10001000,32'd0,32'd0,
                                              (j<32?32'd32:32'd8),128'd0};
        end
    endtask
    task reset;
        begin
            frame_start=0;tick_start=0;resetn=0;cycle;resetn=1;cycle;
            frame_id=1;tick=0;received=0;config_records;
        end
    endtask
    task begin_frame;
        begin frame_start=1;cycle;frame_start=0;
            if(active!==6'h3f || fault || done || counts || voltages || spikes || next_ticks)
                $fatal(1,"frame admission/reset");
        end
    endtask
    task reject_first_tile;
        begin
            if(!fault[0] || active[0] || done[0] ||
               counts[34:0]!==old_counts[34:0] || voltages[167:0]!==old_v[167:0] ||
               spikes[6:0]!==old_spikes[6:0])$fatal(1,"fault or partial publication");
            frame_start=0;tick_start=1;cycle;tick_start=0;
            if(!fault[0] || done[0] || active[0])$fatal(1,"fault allowed retry");
            negatives=negatives+1;
        end
    endtask
    task snapshot;begin old_counts=counts;old_v=voltages;old_spikes=spikes;end endtask
    initial begin
        if(!$value$plusargs("vectors=%s",filename))$fatal(1,"missing vectors");
        $readmemh(filename,vectors);@(negedge clk);reset;negatives=0;
        for(f=0;f<4;f=f+1)begin
            frame_id=f+1;tick=0;config_records;begin_frame;
            general_v=0;general_c=0;general_r=0;general_counts=0;
            // Admission data must not be required during evolution.
            initial_records=0;
            for(t=0;t<26;t=t+1)begin
                tick=t;
                {hidden_currents,want_v,want_counts,want_spikes}=vectors[f*26+t];
                received[2047:0]=hidden_currents;
                for(i=0;i<10;i=i+1)begin
                    total=0;
                    for(k=0;k<32;k=k+1)
                        if(spikes[k])total=total+((i+2*k)%11)-5;
                    received[(32+i)*64+:64]=total;
                end
                #1;
                for(n=0;n<N;n=n+1)
                    general_counts[n*5+:5]=general_counts[n*5+:5]+general_spikes[n];
                if(general_spikes!==want_spikes || general_nv!==want_v ||
                    general_nc!==0 || general_nr!==0 || general_counts!==want_counts)
                    $fatal(1,"general/scalar mismatch frame=%0d tick=%0d",f,t);
                tick_start=1;cycle;tick_start=0;
                if(done!==6'h3f || fault || spikes!==want_spikes || counts!==want_counts ||
                    voltages!==want_v || active!==(t==25?6'd0:6'h3f))
                    $fatal(1,"specialized mismatch frame=%0d tick=%0d",f,t);
                for(n=0;n<6;n=n+1)
                    if(next_ticks[n*5+:5]!==t+1)$fatal(1,"tick identity");
                general_v=general_nv;general_c=general_nc;general_r=general_nr;
                cycle;if(done)$fatal(1,"done not pulse");
            end
        end
        // Each 32-bit record word independently corrupted, including a late lane.
        for(i=0;i<8;i=i+1)begin
            reset;snapshot;initial_records[6*256+i*32]=~initial_records[6*256+i*32];
            frame_start=1;cycle;reject_first_tile;
        end
        reset;snapshot;tick_start=1;cycle;reject_first_tile;
        reset;begin_frame;snapshot;tick=1;tick_start=1;cycle;reject_first_tile;
        reset;begin_frame;snapshot;frame_id=2;tick_start=1;cycle;reject_first_tile;
        reset;begin_frame;snapshot;frame_start=1;cycle;reject_first_tile;
        reset;snapshot;frame_start=1;tick_start=1;cycle;reject_first_tile;
        reset;snapshot;frame_id=0;frame_start=1;cycle;reject_first_tile;
        reset;begin_frame;received[63:0]=64'd33;tick_start=1;cycle;tick_start=0;
        snapshot;tick_start=1;cycle;reject_first_tile; // duplicate tick after nonzero commit
        reset;begin_frame;
        for(t=0;t<26;t=t+1)begin tick=t;tick_start=1;cycle;tick_start=0;cycle;end
        snapshot;tick=0;frame_start=1;cycle;reject_first_tile; // stale epoch
        reset;begin_frame;
        for(t=0;t<26;t=t+1)begin tick=t;tick_start=1;cycle;tick_start=0;cycle;end
        snapshot;tick=26;tick_start=1;cycle;reject_first_tile;
        $display("M08_APPLICATION_FULL_DECAY_TILE_PASS frames=4 ticks=104 lane_updates=4368 negatives=%0d",negatives);
        $finish;
    end
    initial begin #1000000;$fatal(1,"timeout");end
endmodule
