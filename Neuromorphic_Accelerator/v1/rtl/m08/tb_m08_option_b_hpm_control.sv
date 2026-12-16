`timescale 1ns/1ps
// Genuine retained AXI engine connected to synthetic DDR BFM and resident scheduler.
// Host writes only input records; readout weights consume actual result memory.
module tb_m08_option_b_hpm_control #(
    parameter integer HIDDEN=32, LANES=16, TRACE=1, FRAMES=1, NEGATIVE=1, ENABLE=1
);
    localparam N=HIDDEN+10,G=(N+LANES-1)/LANES,F=(LANES+6)/7,
               IN_SLOTS=G*F,SLOTS=IN_SLOTS+G,W=HIDDEN*64+N*30;
    localparam [63:0] BASE=64'h7fe00000,SIZE=64'h100000;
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
    // Inject only an observed downstream violation; the real source AXI
    // response stays legal so its accepted debt can drain.
    reg inject_hp_rvalid=0,inject_hp_rid=0;
    m08_option_b_hpm_control #(.HIDDEN(HIDDEN),.LANES(LANES),.TRACE(TRACE),
        .ENABLE_APPLICATION(ENABLE),.POOL_BASE(BASE),
        .ENABLE_REVIEWED_MASTER(1),.MASTER_MASK(16'hffff),.MASTER_VALUE(SECURE_USER),
        .ENABLE_NORMAL_MASTER(1),.NORMAL_MASK(16'hffff),.NORMAL_VALUE(NORMAL_USER),
        .EXPLICIT_STARTUP_QUALIFY(1)) dut(
        .hp_awvalid(m_axi_awvalid),.hp_awready(m_axi_awready),.hp_wvalid(m_axi_wvalid),.hp_wready(m_axi_wready),
        .hp_bvalid(m_axi_bvalid),.hp_bready(m_axi_bready),.hp_arvalid(m_axi_arvalid),.hp_arready(m_axi_arready),
        .hp_rvalid(m_axi_rvalid||inject_hp_rvalid),.hp_rready(m_axi_rready),
        .hp_aw_payload({m_axi_awid,m_axi_awaddr,m_axi_awlen,m_axi_awsize,m_axi_awburst,m_axi_awlock,m_axi_awcache,m_axi_awprot,m_axi_awqos}),
        .hp_ar_payload({m_axi_arid,m_axi_araddr,m_axi_arlen,m_axi_arsize,m_axi_arburst,m_axi_arlock,m_axi_arcache,m_axi_arprot,m_axi_arqos}),
        .hp_w_payload({m_axi_wdata,m_axi_wstrb,m_axi_wlast}),
        .hp_b_payload({m_axi_bid,m_axi_bresp}),.hp_r_payload({(m_axi_rid|inject_hp_rid),m_axi_rdata,m_axi_rresp,m_axi_rlast}),.*);
    // Cycle-by-cycle differential against the original qualified predicate.
    always @(posedge clk)if(retention_resetn)begin
        if(dut.runtime_live !== (authority_live && active_generation==1))
            $fatal(1,"runtime authority differential");
        if(dut.permit !== (authority_live && active_generation==1 && ENABLE))
            $fatal(1,"runtime permit differential");
    end
    localparam integer HG=(HIDDEN+15)/16,STRIDE=HG*16;
    localparam integer OUT_BASE=((64+784*STRIDE+255)/256)*256+64;
    reg pending=0,hold_ar=0;
    reg [4:0] left=0;
    integer address=0,actual_ar=0,actual_r=0,cycles=0;
    assign m_axi_awready=0;assign m_axi_wready=0;
    assign m_axi_bvalid=0;assign m_axi_bid=0;assign m_axi_bresp=0;
    assign m_axi_arready=!pending&&!hold_ar;
    assign m_axi_rvalid=pending;
    assign m_axi_rid=0;assign m_axi_rresp=0;
    assign m_axi_rlast=left==1;
    function [127:0] weight_beat(input integer off);
        integer k;
        begin
            weight_beat=0;
            if(off>=64&&off<64+STRIDE)
                for(k=0;k<16;k=k+1)
                    if(off-64+k<HIDDEN)weight_beat[k*8+:8]=33;
            if(off>=OUT_BASE&&off<OUT_BASE+HIDDEN*16)
                for(k=0;k<10;k=k+1)weight_beat[k*8+:8]=9;
        end
    endfunction
    assign m_axi_rdata=weight_beat(address);
    always @(posedge clk)begin
        if(!retention_resetn)begin pending<=0;left<=0;address<=0;actual_ar<=0;actual_r<=0;cycles<=0;end
        else begin
            cycles<=cycles+1;
            if(m_axi_awvalid||m_axi_wvalid||m_axi_bready)$fatal(1,"unexpected write");
            if(m_axi_arvalid&&m_axi_arready)begin
                if(m_axi_araddr<BASE||m_axi_araddr>=BASE+SIZE||m_axi_arlen>15||
                   m_axi_araddr[11:0]+16*(m_axi_arlen+1)>4096||m_axi_arid!=0||
                   m_axi_arsize!=4||m_axi_arburst!=1)$fatal(1,"AR shape");
                address<=m_axi_araddr-BASE;left<=m_axi_arlen+1;pending<=1;actual_ar<=actual_ar+1;
            end
            if(m_axi_rvalid&&m_axi_rready)begin
                actual_r<=actual_r+1;address<=address+16;left<=left-1'b1;
                if(left==1)pending<=0;
            end
        end
    end
    integer t,g,k,j,n,valid,dest,l,watchdog,checks=0,cases=0;
    reg [15:0] mask;
    reg [31:0] want;
    reg [127:0] record;
    task cycle;begin @(posedge clk);#1;@(negedge clk);end endtask
    task reset;
        begin
            retention_resetn=0;resetn=0;startup_ready=1;hold_ar=0;
            inject_hp_rvalid=0;inject_hp_rid=0;
            s_axi_awvalid=0;s_axi_wvalid=0;s_axi_arvalid=0;s_axi_bready=0;s_axi_rready=0;
            cycle;retention_resetn=1;cycle;
            if(ready||fault||result_valid||authority_live||active_generation)$fatal(1,"reset/default deny");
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
        begin
            qualify();
            write_word(SECURE,32'h4e504101,SECURE_USER,3'b001,16'hf,3);
            read_word(SECURE+40'h20,SECURE_USER,3'b001,32'h314f424e,0);
            read_word(SECURE+40'h50,SECURE_USER,3'b001,SIZE,0);
            read_word(SECURE+40'h80,SECURE_USER,3'b001,32'h00020100,0);
            write_word(SECURE,32'h4e424f01,SECURE_USER,3'b001,16'hf,0);
            if(!ready||fault||!authority_live||active_generation!=1||!generation_seen)$fatal(1,"grant");
            normal_read(0,32'h3143424e);normal_read(8,(HIDDEN<<16)|(16<<8)|TRACE);
            normal_read(12,SIZE);normal_read(16,1);
        end
    endtask
    task stage(input integer mode,nonzero);
        integer q,w;
        begin
            normal_write(12'h020,1,0);normal_write(12'h024,mode,0);
            for(q=0;q<25;q=q+1)
                for(w=0;w<28;w=w+1)begin
                    if(actual_ar!=0)$fatal(1,"partial frame read");
                    normal_write(12'h030,nonzero&&q==0&&w==0?1:0,0);
                end
        end
    endtask
    task finish_result;
        integer z;
        begin
            watchdog=0;
            while(!result_valid&&!fault&&watchdog<1000000)begin cycle;watchdog=watchdog+1;end
            if(!result_valid||fault||result_frame!=1||result_generation!=1||
               result_tick!=25||!source_observer_quiet||!hp_quiet||
               source_observer_counts!==hp_counts)$fatal(1,"result");
            if(actual_r!=HG+HIDDEN||completed_read_bursts!=actual_ar||completed_axi_bytes!=16*actual_r)
                $fatal(1,"traffic");
            normal_read(16,2);normal_read(20,1);normal_read(24,1);normal_read(28,25);
            for(z=0;z<10;z=z+1)normal_read(12'h050+4*z,1);
            normal_read(12'h078,0);
            for(z=0;z<32;z=z+1)normal_read(12'h100+4*z,0);
            normal_write(12'h07c,1,0);cycle;
            if(!ready||result_valid||fault)$fatal(1,"retire");
        end
    endtask
    initial begin
        reset();
        write_word(NORMAL+40'h20,1,NORMAL_USER,3'b011,16'hf,3);
        if(publication_seen||actual_ar)$fatal(1,"prearm exposure");
        cases=cases+1;
        if(!ENABLE)begin qualify();write_word(SECURE,32'h4e424f01,SECURE_USER,3'b001,16'hf,3);
            if(authority_live||ready||actual_ar)$fatal(1,"default deny");
            $display("M08_OPTION_B_HPM_DEFAULT_DENY_PASS");$finish;
        end
        // Dirty initial cut before qualification must still disqualify
        // this cold attempt; generation-qualified runtime remains denied.
        inject_hp_rvalid=1;#1;
        if(dut.permit||authority_live||ready)$fatal(1,"dirty initial admission");
        cycle;inject_hp_rvalid=0;#1;
        if(!authority_fault||!authority_consumed||dut.permit||result_valid)
            $fatal(1,"dirty initial cut not retained");
        cases=cases+1;
        reset();grant();stage(TRACE,1);
        if(TRACE)begin
            for(t=0;t<26;t=t+1)for(g=0;g<HG+1;g=g+1)begin
                watchdog=0;
                while(!dut.trace_valid&&!fault&&watchdog<1000000)begin cycle;watchdog=watchdog+1;end
                if(!dut.trace_valid||fault)$fatal(1,"trace wait");
                l=g==HG;dest=l?0:16*g;valid=l?10:HIDDEN-dest;if(valid>16)valid=16;
                mask=16'hffff>>(16-valid);
                want={mask,dest[9:0],l[0],t[4:0]};normal_read(12'h034,want);
                for(j=0;j<16;j=j+1)begin
                    record=0;
                    if(j<valid)begin
                        if(!l)begin record[31:0]=t==0?33:0;record[119:112]=1;record[127:120]=t==0;end
                        else if(t!=0)begin record[31:0]=t==1?9*HIDDEN:0;record[119:112]=1;record[127:120]=t==1;end
                    end
                    for(k=0;k<4;k=k+1)normal_read(12'h080,record[32*k+:32]);
                    if(j<valid)checks=checks+1;
                end
            end
        end
        finish_result();
        reset();grant();normal_write(12'h020,1,0);normal_write(12'h024,0,0);
        for(k=0;k<24;k=k+1)normal_write(12'h030,0,0);
        normal_write(12'h030,32'h00010000,3);cycle;
        if(!fault||actual_ar||result_valid||authority_live)$fatal(1,"padding");
        cases=cases+1;
        reset();grant();hold_ar=1;stage(0,1);
        watchdog=0;while(!m_axi_arvalid&&watchdog<100000)begin cycle;watchdog=watchdog+1;end
        if(!m_axi_arvalid)$fatal(1,"missing AR");
        resetn=0;#1;
        if(dut.permit||ready||result_valid||!m_axi_arvalid)$fatal(1,"immediate reset deny/debt");
        repeat(4)cycle;
        if(!fault||authority_live||!m_axi_arvalid||source_observer_quiet||result_valid)$fatal(1,"retained AR");
        hold_ar=0;repeat(100)cycle;
        if(result_valid||ready||authority_live||!fault||actual_ar!=1||pending)$fatal(1,"fault drain");
        cases=cases+1;
        // Fault at the independent HP observation cut after real AR acceptance.
        // Source reader must retire the entire already accepted legal burst;
        // downstream observer remains poisoned, not falsely declared quiet.
        reset();grant();hold_ar=1;stage(0,1);
        watchdog=0;while(!m_axi_arvalid&&watchdog<100000)begin cycle;watchdog=watchdog+1;end
        if(!m_axi_arvalid)$fatal(1,"missing fault-case AR");
        hold_ar=0;cycle;
        if(!pending||actual_ar!=1||actual_r!=0)$fatal(1,"fault-case AR not accepted");
        n=left;inject_hp_rid=1;cycle;inject_hp_rid=0;#1;
        if(!hp_fault||authority_live||dut.permit||ready||result_valid||!fault)
            $fatal(1,"observer fault deny");
        repeat(200)cycle;
        if(actual_ar!=1||actual_r!=n||pending||hp_quiet||!fault||ready||result_valid||authority_live)
            $fatal(1,"observer fault drain/quarantine");
        cases=cases+1;
        // The normal HPM bridge must deny a status transaction whose
        // observation fault arrives during the new CSR snapshot stage.
        reset();grant();
        s_axi_araddr=NORMAL+40'h10;s_axi_aruser=NORMAL_USER;s_axi_arprot=3'b011;
        s_axi_arvalid=1;#1;
        if(!s_axi_arready)$fatal(1,"status AR");
        cycle;s_axi_arvalid=0;
        watchdog=0;
        while(!dut.control.status_pending&&watchdog<1000)begin cycle;watchdog=watchdog+1;end
        if(!dut.control.status_pending||s_axi_rvalid)$fatal(1,"status capture missing");
        inject_hp_rvalid=1;cycle;inject_hp_rvalid=0;#1;
        if(!hp_fault||authority_live||dut.permit||ready||result_valid)
            $fatal(1,"status capture fault not denied");
        watchdog=0;
        while(!s_axi_rvalid&&watchdog<1000)begin cycle;watchdog=watchdog+1;end
        if(!s_axi_rvalid||s_axi_rresp!==2'b11||s_axi_rdata!==128'd0||
           s_axi_rid!==s_axi_arid||!s_axi_rlast)$fatal(1,"faulted status escaped");
        repeat(3)cycle;
        if(!s_axi_rvalid||s_axi_rresp!==2'b11||s_axi_rdata!==128'd0)
            $fatal(1,"denied response not held");
        s_axi_rready=1;cycle;s_axi_rready=0;
        if(s_axi_rvalid||actual_ar||ready||result_valid||!fault)
            $fatal(1,"status fault retired incorrectly");
        cases=cases+1;
        if(checks!=(TRACE?26*N:0)||cases!=6)$fatal(1,"coverage");
        $display("M08_OPTION_B_PROTECTED_FRAME_PASS hidden=%0d trace=%0d records=%0d cases=%0d",HIDDEN,TRACE,checks,cases);$finish;
    end
    initial begin #100000000;$fatal(1,"timeout");end
endmodule
