`timescale 1ns/1ps
// Genuine retained AXI engine connected to synthetic DDR BFM and resident scheduler.
// Host writes only input records; readout weights consume actual result memory.
module tb_m08_application_bulk_transport #(
    parameter integer HIDDEN=32, LANES=8, TRACE=1, FRAMES=1, NEGATIVE=1, ENABLE=1
);
    localparam N=HIDDEN+10,G=(N+LANES-1)/LANES,F=(LANES+6)/7,
               IN_SLOTS=G*F,SLOTS=IN_SLOTS+G,W=HIDDEN*64+N*30;
    localparam [63:0] BASE=64'h10000,SIZE=256*SLOTS;
    localparam [31:0] MAGIC=32'h3150414e, CONFIG=32'h00010101,
                      CURRENT=32'h00010102, RESULT=TRACE?32'h00010104:32'h00010103;
    reg clk=0;always #5 clk=~clk;
    reg retention_resetn=0,operational_resetn=1,stop=0,arm=0,owner_live=1;
    reg [63:0] lease_base=BASE,lease_bytes=SIZE;
    reg [31:0] lease_generation=17;
    reg cmd_valid=0,cmd_run_tick=0;
    reg [31:0] cmd_frame=1;
    reg [4:0] cmd_tick=0;
    wire ready,result_valid,source_observed_quiet,fault,done;
    wire [31:0] result_frame,result_generation;
    wire [4:0] result_tick;
    wire [31:0] completed_read_bursts,completed_write_bursts,completed_axi_bytes;
    wire [0:0] m_axi_awid;
    wire [48:0] m_axi_awaddr;
    wire [7:0] m_axi_awlen;
    wire [2:0] m_axi_awsize;
    wire [1:0] m_axi_awburst;
    wire m_axi_awlock;
    wire [3:0] m_axi_awcache;
    wire [2:0] m_axi_awprot;
    wire [3:0] m_axi_awqos;
    wire m_axi_awvalid;
    wire m_axi_awready;
    wire [127:0] m_axi_wdata;
    wire [15:0] m_axi_wstrb;
    wire m_axi_wlast;
    wire m_axi_wvalid;
    wire m_axi_wready;
    wire [0:0] m_axi_bid;
    wire [1:0] m_axi_bresp;
    wire m_axi_bvalid;
    wire m_axi_bready;
    wire [0:0] m_axi_arid;
    wire [48:0] m_axi_araddr;
    wire [7:0] m_axi_arlen;
    wire [2:0] m_axi_arsize;
    wire [1:0] m_axi_arburst;
    wire m_axi_arlock;
    wire [3:0] m_axi_arcache;
    wire [2:0] m_axi_arprot;
    wire [3:0] m_axi_arqos;
    wire m_axi_arvalid;
    wire m_axi_arready;
    wire [0:0] m_axi_rid;
    wire [127:0] m_axi_rdata;
    wire [1:0] m_axi_rresp;
    wire m_axi_rlast;
    wire m_axi_rvalid;
    wire m_axi_rready;
    m08_application_bulk_transport #(.HIDDEN(HIDDEN),.LANES(LANES),.TRACE(TRACE),
        .ENABLE(ENABLE),.MAX_WAIT_CYCLES(128)) dut(.*);
    reg [2047:0] mem[0:SLOTS-1],config_fixture[0:IN_SLOTS-1];
    reg [W-1:0] vectors[0:FRAMES*26-1];
    reg [4095:0] filename,configfile;
    reg read_active=0,write_active=0,b_pending=0;
    reg [3:0] read_beat=0,write_beat=0;
    integer read_slot,write_slot,cycles=0;
    reg hold_ar=0,hold_w=0,bad_b=0,bad_r=0,corrupt_verify=0;
    reg check_order=0;
    integer expected_ar[0:2*IN_SLOTS+G-1],ar_expected,ar_seen,aw_seen;
    integer actual_ar,actual_aw,actual_r,actual_w,actual_b;
    assign m_axi_awready=!write_active && !b_pending && !read_active && cycles[0];
    assign m_axi_arready=!read_active && !write_active && !b_pending && cycles[0] && !hold_ar;
    assign m_axi_wready=write_active && cycles[0] && !hold_w;
    assign m_axi_bvalid=b_pending;
    assign m_axi_bid=0;
    assign m_axi_bresp=bad_b?2'b10:2'b00;
    assign m_axi_rvalid=read_active && cycles[0];
    assign m_axi_rid=0;
    assign m_axi_rresp=bad_r?2'b10:2'b00;
    assign m_axi_rlast=read_beat==15;
    assign m_axi_rdata=read_active?
        mem[read_slot][read_beat*128+:128] ^
        ((corrupt_verify && read_slot==SLOTS-1 && read_beat==0)?128'd1:128'd0):128'd0;
    always @(posedge clk)begin
        if(!retention_resetn)begin
            read_active<=0;write_active<=0;b_pending<=0;read_beat<=0;write_beat<=0;
            cycles<=0;actual_ar<=0;actual_aw<=0;actual_r<=0;actual_w<=0;actual_b<=0;
            ar_seen<=0;aw_seen<=0;
        end else begin
            cycles<=cycles+1;
            if(m_axi_arvalid && m_axi_arready)begin
                if(m_axi_araddr<BASE || m_axi_araddr>=BASE+SIZE || m_axi_araddr[7:0]!=0 ||
                   m_axi_arlen!=15 || m_axi_arsize!=4 || m_axi_arburst!=1 || m_axi_arid!=0)
                    $fatal(1,"AR outside window or burst shape");
                if(check_order && (ar_seen>=ar_expected ||
                    (m_axi_araddr-BASE)/256!=expected_ar[ar_seen]))$fatal(1,"AR slot/order");
                read_slot<=(m_axi_araddr-BASE)/256;read_beat<=0;read_active<=1;
                actual_ar<=actual_ar+1;ar_seen<=ar_seen+1;
            end
            if(m_axi_rvalid && m_axi_rready)begin
                actual_r<=actual_r+1;
                if(read_beat==15)read_active<=0;else read_beat<=read_beat+1'b1;
            end
            if(m_axi_awvalid && m_axi_awready)begin
                if(m_axi_awaddr<BASE+256*IN_SLOTS || m_axi_awaddr>=BASE+SIZE ||
                   m_axi_awaddr[7:0]!=0 || m_axi_awlen!=15 || m_axi_awsize!=4 ||
                   m_axi_awburst!=1 || m_axi_awid!=0)$fatal(1,"AW outside result window");
                if(check_order && (aw_seen>=G || (m_axi_awaddr-BASE)/256!=IN_SLOTS+aw_seen))
                    $fatal(1,"AW slot/order");
                write_slot<=(m_axi_awaddr-BASE)/256;write_beat<=0;write_active<=1;
                actual_aw<=actual_aw+1;aw_seen<=aw_seen+1;
            end
            if(m_axi_wvalid && m_axi_wready)begin
                if(m_axi_wstrb!=16'hffff || m_axi_wlast!=(write_beat==15))
                    $fatal(1,"W strobe/last");
                mem[write_slot][write_beat*128+:128]<=m_axi_wdata;actual_w<=actual_w+1;
                if(write_beat==15)begin write_active<=0;b_pending<=1;end
                else write_beat<=write_beat+1'b1;
            end
            if(m_axi_bvalid && m_axi_bready)begin b_pending<=0;actual_b<=actual_b+1;end
        end
    end
    reg [64*HIDDEN-1:0] hidden;
    reg [N-1:0] want_spikes,previous,observed_spikes;
    reg [5*N-1:0] want_counts,observed_counts;
    reg [24*N-1:0] want_v,observed_v;
    reg [2047:0] page;
    reg [7:0] live;
    reg signed [63:0] total;
    integer f,t,g,i,j,k,n,negatives,config_reads,prior_ar,prior_aw,prior_bytes,ops;
    function integer rows(input integer group);
        rows=(N-group*LANES<LANES)?N-group*LANES:LANES;
    endfunction
    function [255:0] header(input [31:0] kind,gen,frm,tk,grp,frag,bytes);
        header={bytes,frag,grp,tk,frm,gen,kind,MAGIC};
    endfunction
    task cycle;begin @(posedge clk);#1;@(negedge clk);end endtask
    task reset;
        begin
            retention_resetn=0;operational_resetn=1;stop=0;owner_live=1;arm=0;
            cmd_valid=0;cmd_run_tick=0;cmd_frame=1;cmd_tick=0;
            lease_base=BASE;lease_bytes=SIZE;lease_generation=17;
            hold_ar=0;hold_w=0;bad_b=0;bad_r=0;corrupt_verify=0;check_order=0;
            cycle;retention_resetn=1;cycle;
            if(ready || fault || result_valid)$fatal(1,"reset/default deny");
        end
    endtask
    task grant;
        begin arm=1;cycle;arm=0;#1;
            if(!ready || fault || result_valid)$fatal(1,"valid grant");
        end
    endtask
    task stage_config(input integer frm);
        integer q,r;
        begin
            for(q=0;q<IN_SLOTS;q=q+1)begin
                mem[q]=config_fixture[q];mem[q][127:96]=frm;
            end
            ar_expected=0;
            for(q=0;q<G;q=q+1)
                for(r=0;r<(rows(q)+6)/7;r=r+1)begin
                    expected_ar[ar_expected]=q*F+r;ar_expected=ar_expected+1;
                end
            config_reads=ar_expected;
            for(q=0;q<G;q=q+1)begin expected_ar[ar_expected]=IN_SLOTS+q;ar_expected=ar_expected+1;end
        end
    endtask
    task stage_tick(input integer frm,input integer tk);
        integer q,l,idx,z;
        reg signed [63:0] acc;
        begin
            ar_expected=2*G;
            for(q=0;q<G;q=q+1)begin
                expected_ar[q]=q;expected_ar[G+q]=IN_SLOTS+q;
                page=0;page[255:0]=header(CURRENT,17,frm,tk,q,0,8*rows(q));
                for(l=0;l<rows(q);l=l+1)begin
                    idx=q*LANES+l;
                    if(idx<HIDDEN)page[256+l*64+:64]=hidden[idx*64+:64];
                    else begin
                        acc=0;
                        for(z=0;z<HIDDEN;z=z+1)
                            if(previous[z])acc=acc+((idx-HIDDEN+2*z)%11)-5;
                        page[256+l*64+:64]=acc;
                    end
                end
                mem[q]=page;
            end
        end
    endtask
    task launch(input bit run_tick,input integer frm,input integer tk);
        begin cmd_run_tick=run_tick;cmd_frame=frm;cmd_tick=tk;
            cmd_valid=1;cycle;cmd_valid=0;#1;
            if(result_valid || done)$fatal(1,"published on command");
        end
    endtask
    task wait_success(input integer frm,input integer tk,input integer reads);
        integer timeout;
        begin
            timeout=0;
            while(!done && !fault && timeout<200000)begin
                if(result_valid)$fatal(1,"early result publication");
                cycle;timeout=timeout+1;
            end
            if(fault || !done || !result_valid || !ready || result_frame!==frm ||
                result_tick!==tk || result_generation!=17)$fatal(1,"bulk result fault f=%0d t=%0d",frm,tk);
            if(ar_seen!=ar_expected || aw_seen!=G ||
               completed_read_bursts-prior_ar!=reads ||
               completed_write_bursts-prior_aw!=G ||
               completed_axi_bytes-prior_bytes!=256*(reads+G))
                $fatal(1,"bulk burst accounting");
            ops=ops+1;check_order=0;
        end
    endtask
    task begin_order;
        begin ar_seen=0;aw_seen=0;check_order=1;
            prior_ar=completed_read_bursts;prior_aw=completed_write_bursts;prior_bytes=completed_axi_bytes;
        end
    endtask
    task read_results(input integer frm,input integer tk);
        integer q,l,idx,b,stride;
        begin
            observed_spikes=0;observed_counts=0;observed_v=0;stride=TRACE?4:1;
            if(!result_valid)$fatal(1,"unpublished result read");
            for(q=0;q<G;q=q+1)begin
                page=mem[IN_SLOTS+q];
                if(page[255:0]!==header(RESULT,17,frm,tk,q,0,rows(q)*stride))
                    $fatal(1,"result header");
                for(l=0;l<rows(q);l=l+1)begin
                    idx=q*LANES+l;live=page[256+l*stride*8+:8];
                    if(live[7:6]!=0)$fatal(1,"result live padding");
                    observed_spikes[idx]=live[5];observed_counts[idx*5+:5]=live[4:0];
                    if(TRACE)observed_v[idx*24+:24]=page[264+l*32+:24];
                end
                for(b=rows(q)*stride;b<224;b=b+1)
                    if(page[256+b*8+:8]!==0)$fatal(1,"result padding");
            end
        end
    endtask
    task expect_fault;
        integer timeout;
        begin
            timeout=0;
            while(!fault && timeout<200000)begin
                if(done || result_valid)$fatal(1,"fault case published");
                cycle;timeout=timeout+1;
            end
            if(!fault || ready || result_valid || done)$fatal(1,"fault not quarantined");
            cmd_valid=1;cycle;cmd_valid=0;cycle;
            if(!fault || ready || result_valid || done)$fatal(1,"fault allowed retry");
            negatives=negatives+1;
        end
    endtask
    task admit_one;
        begin stage_config(1);begin_order;launch(0,1,0);
            wait_success(1,0,config_reads+G);read_results(1,0);
            if(observed_spikes || observed_counts || observed_v)$fatal(1,"fresh snapshot");
            cycle;previous=0;hidden=0;
        end
    endtask
    task wait_ar;
        integer watchdog;
        begin watchdog=0;
            while(!m_axi_arvalid && watchdog<1000)begin cycle;watchdog=watchdog+1;end
            if(!m_axi_arvalid)$fatal(1,"missing held AR");
        end
    endtask
    task drain;
        integer watchdog;
        begin watchdog=0;
            while(!source_observed_quiet && watchdog<2000)begin
                if(result_valid || done)$fatal(1,"drain published");
                cycle;watchdog=watchdog+1;
            end
            if(!source_observed_quiet || !fault || result_valid)$fatal(1,"retained drain");
        end
    endtask
    initial begin
        if(!$value$plusargs("vectors=%s",filename) || !$value$plusargs("config=%s",configfile))
            $fatal(1,"fixtures");
        $readmemh(filename,vectors);$readmemh(configfile,config_fixture);
        @(negedge clk);reset;negatives=0;ops=0;
        if(!ENABLE)begin
            arm=1;cycle;arm=0;expect_fault;
            if(actual_ar || actual_aw)$fatal(1,"disabled traffic");
            $display("M08_APPLICATION_BULK_DISABLED_PASS");$finish;
        end
        grant;
        for(f=0;f<FRAMES;f=f+1)begin
            stage_config(f+1);begin_order;launch(0,f+1,0);
            wait_success(f+1,0,config_reads+G);read_results(f+1,0);
            if(observed_counts || observed_spikes || observed_v)$fatal(1,"frame reset");
            previous=0;cycle;
            for(t=0;t<26;t=t+1)begin
                {hidden,want_v,want_counts,want_spikes}=vectors[f*26+t];
                stage_tick(f+1,t);begin_order;launch(1,f+1,t);
                wait_success(f+1,t+1,2*G);read_results(f+1,t+1);
                if(observed_spikes!==want_spikes || observed_counts!==want_counts ||
                   observed_v!==(TRACE?want_v:{24*N{1'b0}}))
                    $fatal(1,"numerical mismatch f=%0d t=%0d",f,t);
                previous=observed_spikes;cycle;
            end
        end
        if(actual_ar!=completed_read_bursts || actual_aw!=completed_write_bursts ||
           actual_r!=16*actual_ar || actual_w!=16*actual_aw || actual_b!=actual_aw)
            $fatal(1,"physical BFM beat accounting");
        $display("M08_APPLICATION_BULK_PARITY_PASS hidden=%0d lanes=%0d trace=%0d frames=%0d ticks=%0d updates=%0d commands=%0d reads=%0d writes=%0d bytes=%0d",
                 HIDDEN,LANES,TRACE,FRAMES,26*FRAMES,26*FRAMES*N,ops,
                 actual_ar,actual_aw,completed_axi_bytes);
        if(NEGATIVE)begin
            // Independent cold simulation sessions, never board retry.
            reset;launch(0,1,0);expect_fault;if(actual_ar)$fatal(1,"prearm traffic");
            reset;lease_base=BASE+1;arm=1;cycle;arm=0;expect_fault;if(actual_ar)$fatal(1,"unaligned");
            reset;lease_bytes=SIZE-256;arm=1;cycle;arm=0;expect_fault;
            reset;lease_base=64'h1ffffffffff00;arm=1;cycle;arm=0;expect_fault;
            reset;lease_generation=0;arm=1;cycle;arm=0;expect_fault;
            reset;grant;lease_generation=18;cycle;expect_fault;
            reset;grant;stage_config(1);mem[0][0]=~mem[0][0];launch(0,1,0);expect_fault;
            reset;grant;stage_config(1);mem[0][63:32]=CURRENT;launch(0,1,0);expect_fault;
            reset;grant;stage_config(1);mem[0][95:64]=18;launch(0,1,0);expect_fault;
            reset;grant;stage_config(1);mem[0][191:160]=1;launch(0,1,0);expect_fault;
            reset;grant;stage_config(1);mem[0][223:192]=1;launch(0,1,0);expect_fault;
            reset;grant;stage_config(1);mem[(G-1)*F][255:224]=32;launch(0,1,0);expect_fault;
            reset;grant;stage_config(1);mem[(G-1)*F][2047]=1;launch(0,1,0);expect_fault;
            reset;grant;stage_config(1);mem[(G-1)*F][256]=1;launch(0,1,0);expect_fault;
            reset;grant;admit_one;stage_tick(1,0);mem[G-1][159:128]=1;launch(1,1,0);expect_fault;
            reset;grant;admit_one;stage_tick(1,0);mem[G-1][2047]=1;launch(1,1,0);expect_fault;
            reset;grant;admit_one;stage_tick(1,0);mem[G-1][256]=1;launch(1,1,0);expect_fault;
            reset;grant;admit_one;launch(1,2,0);expect_fault;
            reset;grant;stage_config(1);bad_r=1;launch(0,1,0);expect_fault;drain;
            reset;grant;stage_config(1);bad_b=1;launch(0,1,0);expect_fault;drain;
            reset;grant;stage_config(1);corrupt_verify=1;launch(0,1,0);expect_fault;
            if(actual_aw!=G)$fatal(1,"late verify failure not exercised");
            reset;grant;stage_config(1);hold_ar=1;launch(0,1,0);wait_ar;
            owner_live=0;cycle;
            if(!m_axi_arvalid || source_observed_quiet)$fatal(1,"owner loss abandoned AR");
            expect_fault;hold_ar=0;drain;
            reset;grant;stage_config(1);hold_ar=1;launch(0,1,0);wait_ar;
            repeat(140)cycle;
            if(!m_axi_arvalid || source_observed_quiet)$fatal(1,"timeout abandoned AR");
            expect_fault;hold_ar=0;drain;
            reset;grant;stage_config(1);hold_w=1;launch(0,1,0);
            while(!m_axi_wvalid && !fault)cycle;
            if(fault)$fatal(1,"no W before stop");stop=1;cycle;
            if(!m_axi_wvalid || source_observed_quiet)$fatal(1,"STOP abandoned W");
            expect_fault;hold_w=0;drain;
            reset;grant;stage_config(1);hold_ar=1;launch(0,1,0);wait_ar;
            operational_resetn=0;cycle;operational_resetn=1;expect_fault;hold_ar=0;drain;
            reset;grant;stage_config(1);hold_ar=1;launch(0,1,0);wait_ar;
            cmd_valid=1;cycle;cmd_valid=0;expect_fault;hold_ar=0;drain;
            reset;grant;arm=1;cycle;arm=0;expect_fault;
            $display("M08_APPLICATION_BULK_NEGATIVE_PASS cases=%0d",negatives);
        end
        $finish;
    end
    initial begin #100000000;$fatal(1,"watchdog");end
endmodule
