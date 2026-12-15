`timescale 1ns/1ps
module tb_m08_m085_axi_bounded_page;
    parameter integer ENABLE=1;
    parameter [63:0] BASE=64'h12340000;
    reg clk=0;
    always #5 clk=~clk;
    reg retention_resetn=0, local_reset=0, stop=0, req=0, req_write=0;
    reg [63:0] req_addr=0;
    reg [2047:0] req_write_page=0;
    reg owner_lease_active=1, compute_idle=1, page_bank_idle=1;
    wire admission_closed,source_observed_quiet,done,read_complete,error,busy,poisoned;
    wire [2047:0] read_page;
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
    reg m_axi_awready=0;
    wire [127:0] m_axi_wdata;
    wire [15:0] m_axi_wstrb;
    wire m_axi_wlast;
    wire m_axi_wvalid;
    reg m_axi_wready=0;
    reg [0:0] m_axi_bid=0;
    reg [1:0] m_axi_bresp=0;
    reg m_axi_bvalid=0;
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
    reg m_axi_arready=0;
    reg [0:0] m_axi_rid=0;
    reg [127:0] m_axi_rdata=0;
    reg [1:0] m_axi_rresp=0;
    reg m_axi_rlast=0;
    reg m_axi_rvalid=0;
    wire m_axi_rready;
    wire aw_open,mon_fault,mon_quiet;
    wire [4:0] w_beats,r_remaining;
    wire [159:0] counts;
    m08_m085_axi128_bounded_page_engine #(
        .MAX_WAIT_CYCLES(5),.ENABLE_SOURCE_TRANSPORT(ENABLE),.POOL_BUS_BASE(BASE)
    ) dut(.*);
    m08_m085_axi_retained_observer observer(
        .clk(clk),.retention_resetn(retention_resetn),.local_reset(local_reset),
        .awvalid(m_axi_awvalid),.awready(m_axi_awready),
        .wvalid(m_axi_wvalid),.wready(m_axi_wready),
        .bvalid(m_axi_bvalid),.bready(m_axi_bready),
        .arvalid(m_axi_arvalid),.arready(m_axi_arready),
        .rvalid(m_axi_rvalid),.rready(m_axi_rready),
        .aw_payload({m_axi_awid,m_axi_awaddr,m_axi_awlen,m_axi_awsize,
                     m_axi_awburst,m_axi_awlock,m_axi_awcache,m_axi_awprot,m_axi_awqos}),
        .ar_payload({m_axi_arid,m_axi_araddr,m_axi_arlen,m_axi_arsize,
                     m_axi_arburst,m_axi_arlock,m_axi_arcache,m_axi_arprot,m_axi_arqos}),
        .w_payload({m_axi_wdata,m_axi_wstrb,m_axi_wlast}),
        .b_payload({m_axi_bid,m_axi_bresp}),
        .r_payload({m_axi_rid,m_axi_rdata,m_axi_rresp,m_axi_rlast}),
        .aw_open(aw_open),.w_beats(w_beats),.r_remaining(r_remaining),
        .fault(mon_fault),.quiet(mon_quiet),.counts(counts)
    );
    integer which,i;
    reg [2047:0] original;
    function [127:0] word;
        input integer n;
        begin word={32'h87654321,32'h12345678,n,32'hfedcba98}; end
    endfunction
    task tick;
        begin @(posedge clk); #1; end
    endtask
    task check;
        input condition;
        input [8*100-1:0] msg;
        begin if(condition!==1'b1) $fatal(1,"case %0d: %0s",which,msg); end
    endtask
    task start;
        input wr;
        begin
            req=1; req_write=wr; req_addr=64'h12340000; req_write_page=original;
            tick; req=0;
            check(busy,"start should retain an active burst");
            if(wr) check(m_axi_awvalid,"AW must be presented");
            else check(m_axi_arvalid,"AR must be presented");
        end
    endtask
    task take_aw;
        begin
            check(m_axi_awvalid && m_axi_awaddr==49'h12340000 &&
                  m_axi_awlen==15 && m_axi_awsize==4,"AW identity");
            m_axi_awready=1; tick; m_axi_awready=0;
            check(aw_open && m_axi_wvalid,"accepted AW tracked");
        end
    endtask
    task take_ar;
        begin
            check(m_axi_arvalid && m_axi_araddr==49'h12340000 &&
                  m_axi_arlen==15 && m_axi_arsize==4,"AR identity");
            m_axi_arready=1; tick; m_axi_arready=0;
            check(r_remaining==16 && m_axi_rready,"accepted AR tracked");
        end
    endtask
    task write_beat;
        input integer n;
        begin
            check(m_axi_wvalid && m_axi_wdata==word(n) &&
                  m_axi_wstrb==16'hffff && m_axi_wlast==(n==15),
                  "frozen W snapshot, full strobe and last");
            m_axi_wready=1; tick; m_axi_wready=0;
            check(w_beats==n+1,"monitor write beat accounting");
        end
    endtask
    task read_beat;
        input integer n;
        input last;
        begin
            check(m_axi_rready,"retained RREADY");
            m_axi_rvalid=1; m_axi_rdata=word(n); m_axi_rlast=last;
            tick; m_axi_rvalid=0;
        end
    endtask
    task write_response;
        begin
            check(m_axi_bready,"retained BREADY");
            m_axi_bvalid=1; tick; m_axi_bvalid=0; #1;
            check(!busy && mon_quiet && !aw_open && w_beats==0,
                  "write obligation fully observed");
        end
    endtask
    task no_rearm;
        begin
            req=0; tick; stop=0; local_reset=0; owner_lease_active=1;
            req=1; req_write=1; tick; req=0;
            check(admission_closed && !busy && !m_axi_awvalid && !m_axi_arvalid,
                  "one-way admission isolation");
            check(source_observed_quiet,"source quiet, not physical ACK");
        end
    endtask
    task quarantined;
        begin
            check(poisoned && !done && !read_complete && read_page==0 &&
                  completed_axi_bytes==0,"fault must not publish useful result");
            no_rearm;
            check(poisoned,"sticky quarantine");
        end
    endtask
    initial begin
        if (!$value$plusargs("CASE=%d",which)) which=0;
        for(i=0;i<16;i=i+1) original[i*128 +:128]=word(i);
        tick; tick; retention_resetn=1; tick;
        case(which)
            0: begin
                start(1); take_aw;
                for(i=0;i<16;i=i+1) write_beat(i);
                write_response;
                check(done && !poisoned && completed_axi_bytes==256,"normal write");
                tick; start(0); take_ar;
                for(i=0;i<16;i=i+1) read_beat(i,i==15);
                #1;
                check(done && read_complete && read_page==original &&
                      completed_read_bursts==1 && completed_write_bursts==1 &&
                      completed_axi_bytes==512 && mon_quiet && !mon_fault,
                      "normal 256-byte exact round trip");
                check(counts=={32'd1,32'd16,32'd1,32'd1,32'd16},"all five counts");
                stop=1; tick; no_rearm; check(!poisoned,"clean stop");
            end
            1,2,3: begin
                start(1);
                if(which==1) begin
                    tick; stop=1; req_addr=64'h2000; req_write_page=0;
                    tick; check(m_axi_awvalid && !source_observed_quiet,
                                "STOP stalled AW remains outstanding");
                end
                take_aw;
                for(i=0;i<16;i=i+1) begin
                    if(which==2 && i==5) begin
                        stop=1; req_write_page=0; tick;
                        check(m_axi_wvalid && !source_observed_quiet,"STOP stalled W");
                    end
                    write_beat(i);
                end
                if(which==3) begin stop=1; tick; tick; end
                check(busy && aw_open && w_beats==16 && !source_observed_quiet,
                      "delayed B still owed");
                write_response;
                check(done && !poisoned && !mon_fault &&
                      completed_axi_bytes==256,"graceful write completion");
                no_rearm;
            end
            4,5: begin
                start(0);
                if(which==4) begin stop=1; tick; check(m_axi_arvalid,"STOP stalled AR"); end
                take_ar;
                for(i=0;i<16;i=i+1) begin
                    if(which==5 && i==15) begin
                        stop=1; tick; tick;
                        check(r_remaining==1 && busy && !source_observed_quiet,
                              "final R still owed");
                    end
                    read_beat(i,i==15);
                end
                #1;
                check(done && read_complete && read_page==original &&
                      !poisoned && mon_quiet && !mon_fault,"graceful read completion");
                no_rearm;
            end
            6,7,8: begin
                start(1);
                if(which==6) owner_lease_active=0; // same edge as accepted AW
                if(which==8) begin local_reset=1; tick; local_reset=0; end
                take_aw;
                for(i=0;i<16;i=i+1) begin
                    if(which==7 && i==3) begin
                        repeat(7) tick;
                        check(poisoned && busy && m_axi_wvalid &&
                              aw_open && w_beats==3,"timeout retains W obligation");
                    end
                    write_beat(i);
                end
                check(poisoned && m_axi_bready && !source_observed_quiet,
                      "fault cannot abandon B");
                write_response; quarantined;
                if(which==8) check(mon_fault,"monitor retains reset fault");
                else check(!mon_fault,"legal drained bus despite transport fault");
            end
            9,10,11: begin
                start(0); take_ar;
                for(i=0;i<16;i=i+1) begin
                    if(i==5 && which==9) begin
                        local_reset=1; tick; local_reset=0;
                        check(poisoned && r_remaining==5'd11 && m_axi_rready,
                              "operational reset retains read debt");
                    end
                    if(i==5 && which==10) begin
                        m_axi_rid=1; read_beat(i,0); m_axi_rid=0;
                        check(poisoned && r_remaining==11 && busy,"wrong RID cannot settle debt");
                    end
                    read_beat(i,(i==15 || (which==11 && i==5)));
                end
                #1; check(!busy && mon_quiet && mon_fault,"faulted read drained, monitor sticky");
                quarantined;
            end
            12: begin
                start(1); take_aw;
                for(i=0;i<16;i=i+1) write_beat(i);
                m_axi_bid=1; m_axi_bvalid=1; tick; m_axi_bvalid=0; m_axi_bid=0;
                check(busy && m_axi_bready && aw_open && poisoned && mon_fault,
                      "wrong BID cannot settle write");
                write_response; quarantined;
            end
            13: begin
                start(0); take_ar;
                for(i=0;i<16;i=i+1) read_beat(i,0);
                #1;
                check(busy && m_axi_rready && poisoned && mon_fault,
                      "missing RLAST retains transport even after sixteen beats");
                read_beat(15,1); #1;
                check(!busy,"late last can end transport, never clear poison");
                quarantined;
            end
            14: begin
                stop=1; req=1; req_addr=64'h12340000; tick; req=0;
                check(!busy && !poisoned && admission_closed && mon_quiet,
                      "same-cycle STOP denies new request");
                no_rearm;
            end
            15: begin
                check(ENABLE==0 && admission_closed,"default source transport denies");
                req=1; req_addr=64'h12340000; tick; req=0;
                check(poisoned && !busy && mon_quiet && counts==0,"disabled request denied");
            end
            16: begin
                m_axi_bvalid=1; tick; m_axi_bvalid=0; tick;
                check(poisoned && mon_fault && !busy,"orphan response quarantine");
                no_rearm;
            end
            17: begin
                start(1); take_aw;
                for(i=0;i<16;i=i+1) write_beat(i);
                repeat(7) tick;
                check(poisoned && busy && m_axi_bready && aw_open,
                      "timeout while waiting for B retains debt");
                write_response; quarantined;
            end
            18,19,20,21,22,23,24,25: begin
                case(which)
                    18:req_addr=64'h1233ff00; // below pool
                    19:req_addr=64'h12340700; // slot seven
                    20:req_addr=64'h12340001; // misaligned
                    21:req_addr=64'h1000012340000; // high address alias
                    22:req_addr=64'h1234ff00; // inside reserved pool, outside seven pages
                    23:req_addr=64'h12350000; // next pool
                    24:req_addr=64'h12340000; // invalid BASE parameter
                    25:req_addr=64'hffffffffffffff00;
                endcase
                req=1; req_write=which%2; tick; req=0;
                check(poisoned && admission_closed && !busy &&
                      !m_axi_awvalid && !m_axi_arvalid && counts==0,
                      "illegal request must never present address");
                no_rearm;
            end
            26: begin
                for(integer slot=0;slot<7;slot=slot+1) begin
                    req_addr=64'h12340000+slot*256;req_write=0;req=1;
                    tick;req=0;
                    check(m_axi_arvalid && m_axi_araddr==req_addr &&
                          m_axi_arlen==15 && m_axi_arsize==4,
                          "exact legal slot address");
                    m_axi_arready=1;tick;m_axi_arready=0;
                    for(i=0;i<16;i=i+1)read_beat(i,i==15);
                    #1;check(done && read_page==original && !poisoned,"legal slot completes");
                    tick;
                end
                check(completed_axi_bytes==1792 && counts=={32'd0,32'd0,32'd0,32'd7,32'd112},"all seven slots exact");
            end
            default:$fatal(1,"unknown case");
        endcase
        $display("M085_BOUNDED_PAGE_RTL_PASS case=%0d",which);
        $finish;
    end
    initial begin #100000; $fatal(1,"watchdog"); end
endmodule
