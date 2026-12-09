// Host-current Option A source simulation. Readout currents are formed ONLY
// from committed RTL readback, not reference masks or future hidden spikes.
module tb_m08_application_resident_scheduler #(
    parameter integer HIDDEN=32, LANES=8, TRACE=1, FRAMES=4
);
    localparam N=HIDDEN+10,G=(N+LANES-1)/LANES,W=HIDDEN*64+N*30;
    reg clk=0;always #5 clk=~clk;
    reg resetn=0,cmd_valid=0,rd_req=0;
    reg [1:0] cmd_op=0;
    reg [31:0] cmd_frame=0;
    reg [4:0] cmd_tick=0;
    reg [15:0] cmd_group=0,cmd_lanes=0,rd_group=0;
    reg [256*LANES-1:0] cmd_records=0;
    reg [64*LANES-1:0] cmd_currents=0;
    wire ready,fault,frame_admitted,tick_done,frame_done,snapshot_valid,rd_valid;
    wire [31:0] snapshot_frame,rd_frame;
    wire [4:0] snapshot_tick,rd_tick;
    wire [15:0] rd_lanes;
    wire [6*LANES-1:0] rd_live;
    wire [24*LANES-1:0] rd_trace;
    m08_application_resident_scheduler #(.HIDDEN(HIDDEN),.LANES(LANES),.TRACE(TRACE)) dut(.*);
    reg [W-1:0] vectors[0:FRAMES*26-1];
    reg [64*HIDDEN-1:0] hidden;
    reg [N-1:0] want_spikes,previous,observed_spikes;
    reg [5*N-1:0] want_counts,observed_counts;
    reg [24*N-1:0] want_v,observed_v;
    reg [6*LANES-1:0] old_first;
    reg [24*LANES-1:0] old_trace;
    reg [4095:0] filename;
    reg signed [63:0] total;
    integer f,t,g,i,j,n,k,negatives,groups_done;
    function integer rows(input integer group);
        rows=(N-group*LANES<LANES)?N-group*LANES:LANES;
    endfunction
    task cycle;begin @(posedge clk);#1;@(negedge clk);end endtask
    task clear_cmd;
        begin cmd_valid=0;cmd_op=0;cmd_tick=0;cmd_group=0;cmd_lanes=0;
            cmd_records=0;cmd_currents=0;end
    endtask
    task reset;
        begin clear_cmd;rd_req=0;resetn=0;cycle;resetn=1;cycle;cmd_frame=1;
            if(snapshot_valid || fault || !ready)$fatal(1,"reset");
        end
    endtask
    task pulse;
        begin if(!ready)$fatal(1,"command not ready");
            cmd_valid=1;cycle;cmd_valid=0;end
    endtask
    task begin_cmd(input integer frame);
        begin clear_cmd;cmd_frame=frame;cmd_op=1;end
    endtask
    task config_cmd(input integer group);
        integer l,idx;
        begin clear_cmd;cmd_op=2;cmd_group=group;cmd_lanes=rows(group);
            for(l=0;l<rows(group);l=l+1)begin
                idx=group*LANES+l;
                cmd_records[l*256+:256]={32'h10001000,32'd0,32'd0,
                                          (idx<HIDDEN?32'd32:32'd8),128'd0};
            end
        end
    endtask
    task current_cmd(input integer tick,input integer group);
        begin clear_cmd;cmd_op=3;cmd_tick=tick;cmd_group=group;cmd_lanes=rows(group);end
    endtask
    task read_group(input integer group,input integer frame,input integer tick);
        begin rd_group=group;rd_req=1;cycle;rd_req=0;
            if(!rd_valid || rd_frame!==frame || rd_tick!==tick || rd_lanes!==rows(group))
                $fatal(1,"snapshot read identity group=%0d frame=%0d tick=%0d",group,frame,tick);
        end
    endtask
    task admit(input integer frame);
        integer q;
        begin begin_cmd(frame);pulse;
            if(fault || frame_admitted)$fatal(1,"begin");
            for(q=0;q<G;q=q+1)begin
                config_cmd(q);pulse;
                if(fault || frame_admitted!==(q==G-1))$fatal(1,"config group %0d",q);
            end
            if(!snapshot_valid || snapshot_frame!==frame || snapshot_tick!=0)
                $fatal(1,"admission publication");
            // Fresh frame: all rows actually readable as zero, even after prior use.
            for(q=0;q<G;q=q+1)begin
                read_group(q,frame,0);
                if(rd_live!==0 || rd_trace!==0)$fatal(1,"stale frame state");
            end
        end
    endtask
    task read_all(input integer frame,input integer tick);
        integer q,l,idx;
        begin observed_spikes=0;observed_counts=0;observed_v=0;
            for(q=0;q<G;q=q+1)begin
                read_group(q,frame,tick);
                for(l=0;l<LANES;l=l+1)begin
                    idx=q*LANES+l;
                    if(idx<N)begin
                        observed_spikes[idx]=rd_live[l*6+5];
                        observed_counts[idx*5+:5]=rd_live[l*6+:5];
                        observed_v[idx*24+:24]=rd_trace[l*24+:24];
                    end else if(rd_live[l*6+:6]!==0 || rd_trace[l*24+:24]!==0)
                        $fatal(1,"padding leak");
                end
            end
        end
    endtask
    task reject;
        begin
            if(!fault || ready || tick_done || frame_done || frame_admitted)
                $fatal(1,"not quarantined");
            clear_cmd;cmd_op=1;cmd_frame=99;cmd_valid=1;cycle;cmd_valid=0;
            if(!fault || ready || tick_done || frame_admitted)$fatal(1,"retry accepted");
            negatives=negatives+1;
        end
    endtask
    initial begin
        if(!$value$plusargs("vectors=%s",filename))$fatal(1,"vectors");
        $readmemh(filename,vectors);@(negedge clk);reset;negatives=0;groups_done=0;
        // No snapshot before admission, or for invalid group.
        rd_req=1;cycle;rd_req=0;if(rd_valid)$fatal(1,"uninitialized bank visible");
        for(f=0;f<FRAMES;f=f+1)begin
            admit(f+1);previous=0;
            rd_group=G;rd_req=1;cycle;rd_req=0;if(rd_valid)$fatal(1,"out of range read");
            for(t=0;t<26;t=t+1)begin
                {hidden,want_v,want_counts,want_spikes}=vectors[f*26+t];
                read_group(0,f+1,t);old_first=rd_live;old_trace=rd_trace;
                for(g=0;g<G;g=g+1)begin
                    current_cmd(t,g);
                    for(i=0;i<rows(g);i=i+1)begin
                        n=g*LANES+i;
                        if(n<HIDDEN)cmd_currents[i*64+:64]=hidden[n*64+:64];
                        else begin
                            total=0;
                            for(k=0;k<HIDDEN;k=k+1)
                                if(previous[k])total=total+((n-HIDDEN+2*k)%11)-5;
                            cmd_currents[i*64+:64]=total;
                        end
                    end
                    pulse;
                    if(fault || ready || tick_done || snapshot_tick!==t)
                        $fatal(1,"ingress/pending group %0d tick %0d",g,t);
                    // Change bus after latching; simultaneous read with write/commit
                    // must return old first group with old tick tag.
                    cmd_currents=~cmd_currents;cmd_group=65535;cmd_tick=31;
                    read_group(0,f+1,t);
                    if(rd_live!==old_first || rd_trace!==old_trace || fault || !ready ||
                       tick_done!==(g==G-1) || frame_done!==(g==G-1 && t==25) ||
                       snapshot_tick!==(g==G-1?t+1:t))
                        $fatal(1,"partial publication or commit timing g=%0d t=%0d",g,t);
                    groups_done=groups_done+1;
                end
                read_all(f+1,t+1);
                if(observed_spikes!==want_spikes || observed_counts!==want_counts ||
                   observed_v!==(TRACE?want_v:{24*N{1'b0}}))
                    $fatal(1,"oracle mismatch frame=%0d tick=%0d",f,t);
                previous=observed_spikes; // real committed RTL readback
            end
        end
        // Negative cases on independent reset sessions.
        reset;current_cmd(0,0);pulse;reject;
        reset;begin_cmd(0);pulse;reject;
        reset;begin_cmd(1);pulse;config_cmd(0);cmd_records[0]=1; pulse;reject;
        reset;begin_cmd(1);pulse;config_cmd(1);pulse;reject;
        reset;begin_cmd(1);pulse;config_cmd(0);cmd_lanes=0;pulse;reject;
        reset;begin_cmd(1);pulse;begin_cmd(2);pulse;reject;
        reset;admit(1);current_cmd(0,0);cmd_frame=2;pulse;reject;
        reset;admit(1);current_cmd(1,0);pulse;reject;
        reset;admit(1);current_cmd(0,1);pulse;reject;
        reset;admit(1);current_cmd(0,0);cmd_lanes=0;pulse;reject;
        reset;admit(1);current_cmd(0,0);cmd_records[0]=1;pulse;reject;
        reset;admit(1);current_cmd(0,0);cmd_currents[63:0]=33;pulse;
        cmd_valid=1;cycle;cmd_valid=0;reject;read_all(1,0);
        if(observed_counts || observed_spikes || observed_v)$fatal(1,"overlap publication");
        // First group writes a nonzero scratch word; duplicate group then faults.
        reset;admit(1);current_cmd(0,0);cmd_currents[63:0]=33;pulse;cycle;
        current_cmd(0,0);pulse;reject;read_all(1,0);
        if(observed_counts || observed_spikes || observed_v)$fatal(1,"partial tick publication");
        // Wrong readout ingress on initial tick, after earlier groups completed.
        reset;admit(1);
        for(g=0;g<HIDDEN/LANES;g=g+1)begin current_cmd(0,g);pulse;cycle;end
        current_cmd(0,HIDDEN/LANES);cmd_currents[(HIDDEN%LANES)*64+:64]=1;
        pulse;reject;read_all(1,0);
        if(observed_counts || observed_spikes || observed_v)$fatal(1,"initial route fault");
        // Last partial group padding on actual config and current ingress.
        if(N%LANES!=0)begin
            reset;begin_cmd(1);pulse;
            for(g=0;g<G-1;g=g+1)begin config_cmd(g);pulse;end
            config_cmd(G-1);cmd_records[(N%LANES)*256]=1;pulse;reject;
            if(snapshot_valid)$fatal(1,"partial admission publication");
            reset;admit(1);
            for(g=0;g<G-1;g=g+1)begin
                current_cmd(0,g);if(g==0)cmd_currents[63:0]=33;pulse;cycle;
            end
            current_cmd(0,G-1);cmd_currents[(N%LANES)*64]=1;pulse;reject;
            read_all(1,0);if(observed_counts || observed_spikes || observed_v)
                $fatal(1,"last group fault leaked state");
        end
        // No fresh frame from same epoch; no work after drain; drain hidden must be zero.
        reset;admit(1);
        for(t=0;t<25;t=t+1)for(g=0;g<G;g=g+1)begin current_cmd(t,g);pulse;cycle;end
        current_cmd(25,0);cmd_currents[63:0]=1;pulse;reject;
        if(snapshot_tick!=25)$fatal(1,"drain fault publication");
        reset;admit(1);
        for(t=0;t<26;t=t+1)for(g=0;g<G;g=g+1)begin current_cmd(t,g);pulse;cycle;end
        begin_cmd(1);pulse;reject;read_all(1,26);
        reset;admit(1);
        for(t=0;t<26;t=t+1)for(g=0;g<G;g=g+1)begin current_cmd(t,g);pulse;cycle;end
        current_cmd(26,0);pulse;reject;read_all(1,26);
        // Failed admission of next frame cannot destroy previous completed snapshot.
        reset;admit(1);
        for(t=0;t<26;t=t+1)for(g=0;g<G;g=g+1)begin
            current_cmd(t,g);if(t==0 && g==0)cmd_currents[63:0]=33;pulse;cycle;
        end
        begin_cmd(2);pulse;config_cmd(0);pulse;
        config_cmd(1);cmd_records[0]=1;pulse;reject;read_all(1,26);
        if(observed_counts[4:0]!==5'd1)$fatal(1,"previous frame lost");
        $display("M08_APPLICATION_RESIDENT_SCHEDULER_PASS hidden=%0d lanes=%0d trace=%0d frames=%0d ticks=%0d updates=%0d groups=%0d negatives=%0d",
                 HIDDEN,LANES,TRACE,FRAMES,FRAMES*26,FRAMES*26*N,groups_done,negatives);
        $finish;
    end
    initial begin #100000000;$fatal(1,"timeout");end
endmodule
