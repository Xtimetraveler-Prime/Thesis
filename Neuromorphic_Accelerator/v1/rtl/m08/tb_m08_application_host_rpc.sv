`timescale 1ns/1ps
// Test-only stdin/stdout bridge to actual HPM + retained AXI + scheduler.
// No reference vectors, weight computation or host neural arithmetic in HDL.
module tb_m08_application_host_rpc #(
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
    reg [2047:0] mem[0:SLOTS-1];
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
    // Actual normal HPM read with returned value, no expected numerical input.
    task rpc_read(input [11:0] addr);
        reg [31:0] val;
        integer watchdog;
        begin
            s_axi_araddr=NORMAL+addr;s_axi_aruser=NORMAL_USER;s_axi_arprot=3'b011;
            s_axi_arvalid=1;watchdog=0;#1;
            while(!s_axi_arready && watchdog<1000)begin cycle;watchdog=watchdog+1;end
            if(!s_axi_arready)$fatal(1,"RPC AR timeout");
            cycle;s_axi_arvalid=0;watchdog=0;
            while(!s_axi_rvalid && watchdog<1000)begin cycle;watchdog=watchdog+1;end
            if(!s_axi_rvalid || !s_axi_rlast || s_axi_rid!==s_axi_arid || s_axi_rresp!=0)
                $fatal(1,"RPC R error");
            val=s_axi_rdata[32*addr[3:2]+:32];
            s_axi_rready=1;cycle;s_axi_rready=0;
            $display("RPC %08h",val);$fflush();
        end
    endtask
    integer rc,slot;
    reg [7:0] op;
    reg [31:0] addr,value;
    reg [2047:0] raw;
    initial begin
        @(negedge clk);reset;grant;
        $display("RPC READY");$fflush();
        // Commands block simulation between operations. CPU memory is a BFM
        // array; stage and acquire commands model ordering, not actual cache.
        forever begin
            rc=$fscanf(32'h80000000,"%s",op);
            if(rc!=1)$fatal(1,"RPC input");
            case(op)
                "R":begin
                    rc=$fscanf(32'h80000000,"%h",addr);
                    if(rc!=1 || addr>=4096)$fatal(1,"RPC offset");
                    // Advance device time during polling, not a physical timing result.
                    repeat(32)cycle;
                    rpc_read(addr[11:0]);
                end
                "W":begin
                    rc=$fscanf(32'h80000000,"%h %h",addr,value);
                    if(rc!=2 || addr>=4096)$fatal(1,"RPC write");
                    normal_write(addr[11:0],value,0);
                    $display("RPC OK");$fflush();
                end
                "P":begin
                    rc=$fscanf(32'h80000000,"%d %h",slot,raw);
                    if(rc!=2 || slot<0 || slot>=IN_SLOTS || !ready || fault)
                        $fatal(1,"RPC ingress");
                    mem[slot]=raw;
                    $display("RPC OK");$fflush();
                end
                "G":begin
                    rc=$fscanf(32'h80000000,"%d",slot);
                    if(rc!=1 || slot<IN_SLOTS || slot>=SLOTS || !result_valid || !ready || fault)
                        $fatal(1,"RPC result");
                    $display("RPC %0512h",mem[slot]);$fflush();
                end
                "F":begin
                    if(!ready || fault)$fatal(1,"RPC publish");
                    $display("RPC OK");$fflush();
                end
                "A":begin
                    if(!ready || !result_valid || fault)$fatal(1,"RPC acquire");
                    $display("RPC OK");$fflush();
                end
                "Q":begin
                    if(!ready || fault || !source_observer_quiet || !hp_quiet ||
                       source_observer_counts!==hp_counts ||
                       source_observer_counts!=={actual_aw,actual_w,actual_b,actual_ar,actual_r})
                        $fatal(1,"RPC final observed bus accounting");
                    $display("RPC END");$fflush();$finish;
                end
                default:$fatal(1,"RPC opcode");
            endcase
        end
    end
    initial begin #100000000;$fatal(1,"RPC watchdog");end
endmodule
