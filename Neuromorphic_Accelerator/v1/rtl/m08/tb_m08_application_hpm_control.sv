`timescale 1ns/1ps
// Genuine retained AXI engine connected to synthetic DDR BFM and resident scheduler.
// Host writes only input records; readout weights consume actual result memory.
module tb_m08_application_hpm_control #(
    parameter integer HIDDEN=32, LANES=8, TRACE=1, FRAMES=1, NEGATIVE=1, ENABLE=1
);
    localparam N=HIDDEN+10,G=(N+LANES-1)/LANES,F=(LANES+6)/7,
               IN_SLOTS=G*F,SLOTS=IN_SLOTS+G,W=HIDDEN*64+N*30;
    localparam [63:0] BASE=64'h10000,SIZE=256*SLOTS;
    localparam [31:0] MAGIC=32'h3150414e, CONFIG=32'h00010101,
                      CURRENT=32'h00010102, RESULT=TRACE?32'h00010104:32'h00010103;
    reg clk=0;always #5 clk=~clk;
    reg retention_resetn=0,resetn=0,startup_ready=1;
    wire startup_qualify;
    wire ready,result_valid,fault,done;
    wire [31:0] result_frame,result_generation;
    wire [4:0] result_tick;
    wire [31:0] completed_read_bursts,completed_write_bursts,completed_axi_bytes;
    wire [31:0] active_generation;
    wire authority_live,initial_ack,authority_consumed,authority_fault,generation_seen,publication_seen;
    wire source_observer_quiet,source_observer_fault,hp_quiet,hp_fault;
    wire [159:0] source_observer_counts,hp_counts;
    reg [15:0] s_axi_awid=16'h1234,s_axi_arid=16'h2345;
    reg [39:0] s_axi_awaddr=0,s_axi_araddr=0;
    reg [15:0] s_axi_awuser=0,s_axi_aruser=0;
    reg [2:0] s_axi_awprot=0,s_axi_arprot=0;
    reg [7:0] s_axi_awlen=0,s_axi_arlen=0;
    reg [2:0] s_axi_awsize=2,s_axi_arsize=2;
    reg [1:0] s_axi_awburst=1,s_axi_arburst=1;
    reg s_axi_awlock=0,s_axi_awvalid=0,s_axi_arlock=0,s_axi_arvalid=0;
    wire s_axi_awready,s_axi_arready;
    reg [127:0] s_axi_wdata=0;
    reg [15:0] s_axi_wstrb=0;
    reg s_axi_wlast=1,s_axi_wvalid=0,s_axi_bready=0,s_axi_rready=0;
    wire s_axi_wready,s_axi_bvalid,s_axi_rvalid,s_axi_rlast;
    wire [15:0] s_axi_bid,s_axi_rid;
    wire [1:0] s_axi_bresp,s_axi_rresp;
    wire [127:0] s_axi_rdata;
    localparam [39:0] NORMAL=40'ha4000000,SECURE=40'ha4001000;
    localparam [15:0] NORMAL_USER=16'h0080,SECURE_USER=16'h0040;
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
    // Same synthetic bus at both cuts: tests observation wiring, not a real interconnect.
    m08_application_hpm_control #(.HIDDEN(HIDDEN),.LANES(LANES),.TRACE(TRACE),
        .ENABLE_APPLICATION(ENABLE),.POOL_BASE(BASE),
        .ENABLE_REVIEWED_MASTER(1),.MASTER_MASK(16'hffff),.MASTER_VALUE(SECURE_USER),
        .ENABLE_NORMAL_MASTER(1),.NORMAL_MASK(16'hffff),.NORMAL_VALUE(NORMAL_USER),
        .EXPLICIT_STARTUP_QUALIFY(1)) dut(
        .hp_awvalid(m_axi_awvalid),.hp_awready(m_axi_awready),.hp_wvalid(m_axi_wvalid),.hp_wready(m_axi_wready),
        .hp_bvalid(m_axi_bvalid),.hp_bready(m_axi_bready),.hp_arvalid(m_axi_arvalid),.hp_arready(m_axi_arready),
        .hp_rvalid(m_axi_rvalid),.hp_rready(m_axi_rready),
        .hp_aw_payload({m_axi_awid,m_axi_awaddr,m_axi_awlen,m_axi_awsize,m_axi_awburst,m_axi_awlock,m_axi_awcache,m_axi_awprot,m_axi_awqos}),
        .hp_ar_payload({m_axi_arid,m_axi_araddr,m_axi_arlen,m_axi_arsize,m_axi_arburst,m_axi_arlock,m_axi_arcache,m_axi_arprot,m_axi_arqos}),
        .hp_w_payload({m_axi_wdata,m_axi_wstrb,m_axi_wlast}),
        .hp_b_payload({m_axi_bid,m_axi_bresp}),.hp_r_payload({m_axi_rid,m_axi_rdata,m_axi_rresp,m_axi_rlast}),.*);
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
            retention_resetn=0;resetn=0;startup_ready=1;
            s_axi_awvalid=0;s_axi_wvalid=0;s_axi_arvalid=0;s_axi_bready=0;s_axi_rready=0;
            s_axi_awlen=0;s_axi_arlen=0;s_axi_awsize=2;s_axi_arsize=2;
            hold_ar=0;hold_w=0;bad_b=0;bad_r=0;corrupt_verify=0;check_order=0;
            cycle;retention_resetn=1;cycle;
            if(ready || fault || result_valid || authority_live || active_generation)
                $fatal(1,"reset/default deny");
        end
    endtask
    task write_word(input [39:0] addr,input [31:0] value,input [15:0] user_bits,
                    input [2:0] prot,input [15:0] strobes,input [1:0] resp);
        integer watchdog;
        begin
            s_axi_awaddr=addr;s_axi_awuser=user_bits;s_axi_awprot=prot;
            s_axi_awvalid=1;watchdog=0;#1;
            while(!s_axi_awready && watchdog<1000)begin cycle;watchdog=watchdog+1;end
            if(!s_axi_awready)$fatal(1,"AW timeout");
            cycle;s_axi_awvalid=0;
            s_axi_wdata={96'd0,value} << (32*addr[3:2]);s_axi_wstrb=strobes;
            s_axi_wvalid=1;watchdog=0;#1;
            while(!s_axi_wready && watchdog<1000)begin cycle;watchdog=watchdog+1;end
            if(!s_axi_wready)$fatal(1,"W timeout");
            cycle;s_axi_wvalid=0;
            watchdog=0;
            while(!s_axi_bvalid && watchdog<1000)begin cycle;watchdog=watchdog+1;end
            if(!s_axi_bvalid || s_axi_bresp!==resp || s_axi_bid!==s_axi_awid)
                $fatal(1,"B response addr=%h got=%b want=%b",addr,s_axi_bresp,resp);
            cycle;
            if(!s_axi_bvalid || s_axi_bresp!==resp || s_axi_bid!==s_axi_awid)
                $fatal(1,"B not retained");
            s_axi_bready=1;cycle;s_axi_bready=0;
        end
    endtask
    task normal_write(input [11:0] addr,input [31:0] val,input [1:0] resp);
        begin write_word(NORMAL+addr,val,NORMAL_USER,3'b011,16'hf << (4*addr[3:2]),resp);end
    endtask
    task read_word(input [39:0] addr,input [15:0] user_bits,input [2:0] prot,
                   input [31:0] value,input [1:0] resp);
        reg [127:0] expected;
        integer watchdog;
        begin
            expected={96'd0,value} << (32*addr[3:2]);
            s_axi_araddr=addr;s_axi_aruser=user_bits;s_axi_arprot=prot;s_axi_arvalid=1;
            watchdog=0;#1;
            while(!s_axi_arready && watchdog<1000)begin cycle;watchdog=watchdog+1;end
            if(!s_axi_arready)$fatal(1,"AR timeout");
            cycle;s_axi_arvalid=0;watchdog=0;
            while(!s_axi_rvalid && watchdog<1000)begin cycle;watchdog=watchdog+1;end
            if(!s_axi_rvalid || !s_axi_rlast || s_axi_rid!==s_axi_arid ||
               s_axi_rresp!==resp || s_axi_rdata!==expected)
                $fatal(1,"R addr=%h got=%h/%b want=%h/%b",addr,s_axi_rdata,s_axi_rresp,expected,resp);
            cycle;
            if(!s_axi_rvalid || !s_axi_rlast || s_axi_rdata!==expected || s_axi_rresp!==resp)
                $fatal(1,"R not retained");
            s_axi_rready=1;cycle;s_axi_rready=0;
        end
    endtask
    task normal_read(input [11:0] addr,input [31:0] val);
        begin read_word(NORMAL+addr,NORMAL_USER,3'b011,val,0);end
    endtask
    task qualify;
        begin write_word(SECURE+40'he0,32'h4d085101,SECURE_USER,3'b001,16'hf,ENABLE?0:3);
            resetn=1;cycle;end
    endtask
    task grant;
        begin qualify;
            // Test4's ARM word must never authorize an application image.
            write_word(SECURE,1,SECURE_USER,3'b001,16'hf,3);
            if(authority_live || authority_consumed || active_generation)$fatal(1,"legacy ARM accepted");
            read_word(SECURE+40'h20,SECURE_USER,3'b001,32'h3153504e,0);
            read_word(SECURE+40'h30,SECURE_USER,3'b001,32'h00010000,0);
            read_word(SECURE+40'h40,SECURE_USER,3'b001,(HIDDEN<<16)|(LANES<<8)|TRACE,0);
            read_word(SECURE+40'h50,SECURE_USER,3'b001,SIZE,0);
            read_word(SECURE+40'h60,SECURE_USER,3'b001,BASE[31:0],0);
            read_word(SECURE+40'h70,SECURE_USER,3'b001,BASE[63:32],0);
            read_word(SECURE+40'h80,SECURE_USER,3'b001,32'h00010100,0);
            read_word(SECURE+40'h20,NORMAL_USER,3'b011,0,3);
            write_word(SECURE+40'h20,1,SECURE_USER,3'b001,16'hf,3);
            write_word(SECURE,32'h4e504101,SECURE_USER,3'b001,16'hf,0);
            if(!ready || fault || result_valid || !authority_live || active_generation!=1 ||
               !generation_seen || !authority_consumed)$fatal(1,"valid grant");
            normal_read(0,32'h3143504e);normal_read(4,32'h00010000);
            normal_read(8,(HIDDEN<<16)|(LANES<<8)|TRACE);normal_read(12,SIZE);
            normal_read(16,1);
        end
    endtask
    task stage_config(input integer frm);
        integer q,r;
        begin
            for(q=0;q<IN_SLOTS;q=q+1)begin
                mem[q]=config_fixture[q];mem[q][127:96]=frm;mem[q][95:64]=1;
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
                page=0;page[255:0]=header(CURRENT,1,frm,tk,q,0,8*rows(q));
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
        begin
            normal_write(12'h020,frm,0);
            normal_write(12'h024,(run_tick?32'h100:0)|tk,0);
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
                result_tick!==tk || result_generation!=1)$fatal(1,"bulk result fault f=%0d t=%0d",frm,tk);
            if(ar_seen!=ar_expected || aw_seen!=G ||
               completed_read_bursts-prior_ar!=reads ||
               completed_write_bursts-prior_aw!=G ||
               completed_axi_bytes-prior_bytes!=256*(reads+G))
                $fatal(1,"bulk burst accounting");
            ops=ops+1;check_order=0;
            normal_read(16,3);normal_read(20,1);normal_read(24,frm);normal_read(28,tk);
            normal_read(48,completed_read_bursts);normal_read(52,completed_write_bursts);
            normal_read(56,completed_axi_bytes);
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
                if(page[255:0]!==header(RESULT,1,frm,tk,q,0,rows(q)*stride))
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
            if(!fault || ready || result_valid || done || authority_live)$fatal(1,"fault not quarantined");
            normal_write(12'h020,99,3);
            if(!fault || ready || result_valid || done || authority_live)$fatal(1,"fault allowed retry");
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
            while(!(source_observer_quiet && hp_quiet) && watchdog<2000)begin
                if(result_valid || done)$fatal(1,"drain published");
                cycle;watchdog=watchdog+1;
            end
            if(!(source_observer_quiet && hp_quiet) || !fault || result_valid)$fatal(1,"retained drain");
        end
    endtask
    initial begin
        if(!$value$plusargs("vectors=%s",filename) || !$value$plusargs("config=%s",configfile))
            $fatal(1,"fixtures");
        $readmemh(filename,vectors);$readmemh(configfile,config_fixture);
        @(negedge clk);reset;negatives=0;ops=0;
        if(!ENABLE)begin
            qualify;write_word(SECURE,32'h4e504101,SECURE_USER,3'b001,16'hf,3);
            if(authority_live || active_generation || ready || actual_ar || actual_aw)
                $fatal(1,"disabled traffic");
            $display("M08_APPLICATION_HPM_DISABLED_PASS");$finish;
        end
        // Pre-ARM denial and wrong secure identity do not publish or issue traffic.
        normal_write(12'h020,1,3);
        write_word(SECURE,32'h4e504101,NORMAL_USER,3'b001,16'hf,3);
        if(publication_seen || actual_ar || actual_aw || authority_live)$fatal(1,"prearm exposure");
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
        $display("M08_APPLICATION_HPM_PARITY_PASS hidden=%0d lanes=%0d trace=%0d frames=%0d ticks=%0d updates=%0d commands=%0d reads=%0d writes=%0d bytes=%0d",
                 HIDDEN,LANES,TRACE,FRAMES,26*FRAMES,26*FRAMES*N,ops,
                 actual_ar,actual_aw,completed_axi_bytes);
        if(source_observer_counts!==hp_counts ||
           source_observer_counts!=={actual_aw,actual_w,actual_b,actual_ar,actual_r} ||
           source_observer_fault || hp_fault)$fatal(1,"two cut observation");
        if(NEGATIVE)begin
            reset;grant;
            write_word(NORMAL+32'h20,1,SECURE_USER,3'b011,16'hf,3);
            write_word(NORMAL+32'h20,1,NORMAL_USER,3'b001,16'hf,3);
            write_word(NORMAL+32'h20,1,NORMAL_USER,3'b011,16'h3,3);
            write_word(NORMAL+40'h100000000+32'h20,1,NORMAL_USER,3'b011,16'hf,3);
            read_word(NORMAL+32'h10,SECURE_USER,3'b011,0,3);
            if(publication_seen || fault || actual_ar || actual_aw)$fatal(1,"denied access exposure");
            negatives=negatives+5;
            reset;grant;normal_write(12'h024,0,3);expect_fault;
            reset;grant;normal_write(12'h020,1,0);normal_write(12'h020,2,3);expect_fault;
            reset;grant;normal_write(12'h020,1,0);normal_write(12'h024,32'h200,3);expect_fault;
            reset;grant;normal_write(12'h02c,32'h1234,3);expect_fault;
            reset;grant;stage_config(1);hold_ar=1;launch(0,1,0);wait_ar;
            normal_write(12'h020,2,3);
            if(!m_axi_arvalid)$fatal(1,"overlap dropped AR");expect_fault;hold_ar=0;drain;
            reset;grant;stage_config(1);hold_ar=1;launch(0,1,0);wait_ar;
            // A valid STOP is acknowledged before the engine latches terminal quarantine.
            normal_write(12'h028,32'h53544f50,0);
            if(!m_axi_arvalid)$fatal(1,"STOP dropped AR");expect_fault;hold_ar=0;drain;
            reset;grant;stage_config(1);hold_ar=1;launch(0,1,0);wait_ar;
            resetn=0;cycle;resetn=1;
            if(!m_axi_arvalid)$fatal(1,"reset dropped AR");expect_fault;hold_ar=0;drain;
            reset;grant;stage_config(1);hold_ar=1;launch(0,1,0);wait_ar;
            write_word(SECURE,2,SECURE_USER,3'b001,16'hf,0);
            if(!m_axi_arvalid)$fatal(1,"revoke dropped AR");expect_fault;hold_ar=0;drain;
            write_word(SECURE,32'h4e504101,SECURE_USER,3'b001,16'hf,3);
            reset;grant;stage_config(1);mem[0][0]=~mem[0][0];launch(0,1,0);expect_fault;
            reset;grant;stage_config(1);corrupt_verify=1;launch(0,1,0);expect_fault;
            if(actual_aw!=G)$fatal(1,"late readback fault not exercised");
            $display("M08_APPLICATION_HPM_NEGATIVE_PASS cases=%0d",negatives);
        end
        $finish;
    end
    initial begin #100000000;$fatal(1,"watchdog");end
endmodule
