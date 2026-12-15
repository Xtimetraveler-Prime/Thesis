`timescale 1ns/1ps
module tb_m08_m085_normal_control_bridge;
    parameter integer ENABLE=1;
    reg clk=0;always #5 clk=~clk;
    reg retention_resetn=0,authority_live=0;
    wire publication_seen;
    reg [15:0] s_axi_awid=16'h1234,s_axi_arid=16'h5678;
    reg [39:0] s_axi_awaddr=40'h00a4000000,s_axi_araddr=40'h00a4000000;
    reg [15:0] s_axi_awuser=16'hcafe,s_axi_aruser=16'hcafe;
    reg [2:0] s_axi_awprot=3,s_axi_arprot=3,s_axi_awsize=2,s_axi_arsize=2;
    reg [7:0] s_axi_awlen=0,s_axi_arlen=0;
    reg [1:0] s_axi_awburst=1,s_axi_arburst=1;
    reg s_axi_awlock=0,s_axi_arlock=0,s_axi_awvalid=0,s_axi_arvalid=0;
    wire s_axi_awready,s_axi_arready,s_axi_wready;
    reg [127:0] s_axi_wdata=0;
    reg [15:0] s_axi_wstrb=15;
    reg s_axi_wlast=1,s_axi_wvalid=0,s_axi_bready=0,s_axi_rready=0;
    wire [15:0] s_axi_bid,s_axi_rid;
    wire [1:0] s_axi_bresp,s_axi_rresp;
    wire s_axi_bvalid,s_axi_rvalid,s_axi_rlast;
    wire [127:0] s_axi_rdata;
    wire [11:0] m_axi_awaddr,m_axi_araddr;
    wire [2:0] m_axi_awprot,m_axi_arprot;
    wire m_axi_awvalid,m_axi_wvalid,m_axi_arvalid;
    reg m_axi_awready=0,m_axi_wready=0,m_axi_arready=0;
    wire [31:0] m_axi_wdata;
    wire [3:0] m_axi_wstrb;
    reg [1:0] m_axi_bresp=0,m_axi_rresp=0;
    reg m_axi_bvalid=0,m_axi_rvalid=0;
    wire m_axi_bready,m_axi_rready;
    reg [31:0] m_axi_rdata=32'h89abcdef;
    integer aw_count=0,w_count=0,ar_count=0,cases=0;
    m08_m085_normal_control_bridge #(.ENABLE_REVIEWED_MASTER(ENABLE),
        .MASTER_MASK(16'hffff),.MASTER_VALUE(16'hcafe)) dut(.*);
    always @(posedge clk)begin
        if(m_axi_awvalid && m_axi_awready)aw_count<=aw_count+1;
        if(m_axi_wvalid && m_axi_wready)w_count<=w_count+1;
        if(m_axi_arvalid && m_axi_arready)ar_count<=ar_count+1;
    end
    task cold;
        begin
            @(negedge clk);retention_resetn=0;authority_live=0;
            s_axi_awaddr=40'h00a4000000;s_axi_araddr=40'h00a4000000;
            s_axi_awuser=16'hcafe;s_axi_aruser=16'hcafe;s_axi_awprot=3;s_axi_arprot=3;
            s_axi_awsize=2;s_axi_arsize=2;s_axi_awlen=0;s_axi_arlen=0;
            s_axi_awburst=1;s_axi_arburst=1;s_axi_awlock=0;s_axi_arlock=0;
            s_axi_wlast=1;s_axi_wstrb=15;s_axi_awvalid=0;s_axi_wvalid=0;s_axi_arvalid=0;
            s_axi_bready=0;s_axi_rready=0;m_axi_awready=0;m_axi_wready=0;
            m_axi_arready=0;m_axi_bvalid=0;m_axi_rvalid=0;m_axi_bresp=0;m_axi_rresp=0;
            repeat(2)@(negedge clk);retention_resetn=1;authority_live=1;
            @(negedge clk);aw_count=0;w_count=0;ar_count=0;
        end
    endtask
    task aw;
        begin
            s_axi_awvalid=1;#1;if(!s_axi_awready)$fatal(1,"AW unavailable");
            @(negedge clk);s_axi_awvalid=0;
        end
    endtask
    task w;
        begin
            s_axi_wvalid=1;#1;if(!s_axi_wready)$fatal(1,"W unavailable");
            @(negedge clk);s_axi_wvalid=0;
        end
    endtask
    task ar;
        begin
            s_axi_arvalid=1;#1;if(!s_axi_arready)$fatal(1,"AR unavailable");
            @(negedge clk);s_axi_arvalid=0;
        end
    endtask
    task b;
        input [1:0] expected;
        begin
            repeat(3)begin #1;
                if(!s_axi_bvalid || s_axi_bresp!==expected || s_axi_bid!==16'h1234)
                    $fatal(1,"B mismatch expected=%d got=%d",expected,s_axi_bresp);
                @(negedge clk);
            end
            s_axi_bready=1;@(negedge clk);s_axi_bready=0;
            #1;if(s_axi_bvalid)$fatal(1,"duplicate B");
            @(negedge clk);
        end
    endtask
    task r;
        input [1:0] expected;
        input [127:0] data;
        input integer n;
        integer i;
        begin
            for(i=0;i<n;i=i+1)begin
                repeat(2)begin #1;
                    if(!s_axi_rvalid || s_axi_rresp!==expected || s_axi_rdata!==data ||
                       s_axi_rid!==16'h5678 || s_axi_rlast!==(i==n-1))
                        $fatal(1,"R mismatch at %d",i);
                    @(negedge clk);
                end
                s_axi_rready=1;@(negedge clk);s_axi_rready=0;
            end
            #1;if(s_axi_rvalid)$fatal(1,"duplicate R");
            @(negedge clk);
        end
    endtask
    task no_forward;
        begin
            if(publication_seen || m_axi_awvalid || m_axi_wvalid || m_axi_arvalid || aw_count || w_count || ar_count)
                $fatal(1,"denial forwarded a transaction");
        end
    endtask
    task deny_write;
        integer i,n;
        begin
            n=s_axi_awlen+1;aw();
            for(i=0;i<n;i=i+1)begin
                if(n>1)s_axi_wlast=(i==n-1);
                w();no_forward();
                if(i<n-1 && s_axi_bvalid)$fatal(1,"early B");
            end
            b(3);no_forward();cases=cases+1;
        end
    endtask
    task deny_read;
        begin ar();r(3,0,s_axi_arlen+1);no_forward();cases=cases+1;end
    endtask
    task forward_write;
        input integer lane;
        input integer revoke;
        input [1:0] resp;
        begin
            #1;if(!publication_seen || !m_axi_awvalid || !m_axi_wvalid || m_axi_awaddr!==lane*4 ||
                  m_axi_awprot!=3 || m_axi_wdata!==32'h12345678 || m_axi_wstrb!=15)
                $fatal(1,"bad lane extraction");
            m_axi_awready=1;@(negedge clk);m_axi_awready=0;
            if(revoke)authority_live=0;
            repeat(3)begin #1;
                if(m_axi_awvalid || !m_axi_wvalid || m_axi_wdata!==32'h12345678)
                    $fatal(1,"outstanding W lost");
                @(negedge clk);
            end
            m_axi_wready=1;@(negedge clk);m_axi_wready=0;
            m_axi_bresp=resp;m_axi_bvalid=1;
            #1;if(!m_axi_bready)$fatal(1,"B not drained");
            @(negedge clk);m_axi_bvalid=0;
            b(revoke?3:resp);
            if(!publication_seen || aw_count!=1 || w_count!=1)$fatal(1,"write obligation/history count");
        end
    endtask
    integer i;
    initial begin
        cold();
        if(ENABLE==0)begin deny_write();deny_read();$display("M085_NORMAL_DEFAULT_DENY_PASS");$finish;end
        for(i=0;i<8;i=i+1)if(i!=3)begin cold();s_axi_awprot=i;deny_write();s_axi_arprot=i;deny_read();end
        cold();s_axi_awuser=16'hcaff;deny_write();s_axi_aruser=16'hcaff;deny_read();
        cold();s_axi_awaddr=40'h01a4000000;deny_write();s_axi_araddr=40'h00a4001000;deny_read();
        cold();s_axi_awaddr=40'h00a4000001;deny_write();s_axi_araddr=40'h00a4000002;deny_read();
        cold();s_axi_awsize=4;deny_write();s_axi_arsize=0;deny_read();
        cold();s_axi_awburst=2;deny_write();s_axi_arburst=2;deny_read();
        cold();s_axi_awlock=1;deny_write();s_axi_arlock=1;deny_read();
        cold();s_axi_awlen=255;deny_write();s_axi_arlen=255;deny_read();
        cold();s_axi_wstrb=16'hffff;deny_write();
        cold();s_axi_awaddr=40'h00a4000004;deny_write();
        cold();s_axi_wlast=0;deny_write();
        cold();authority_live=0;deny_write();deny_read();
        cold();authority_live=0;aw();authority_live=1;w();b(3);no_forward();cases=cases+1;
        cold();aw();authority_live=0;@(negedge clk);authority_live=1;w();b(3);no_forward();cases=cases+1;
        cold();s_axi_awuser=0;aw();s_axi_awuser=16'hcafe;w();b(3);no_forward();cases=cases+1;
        for(i=0;i<4;i=i+1)begin
            cold();s_axi_awaddr=40'h00a4000000+i*4;
            s_axi_wstrb=16'hf<<(i*4);s_axi_wdata={96'd0,32'h12345678}<<(32*i);
            s_axi_wvalid=1;repeat(2)begin #1;if(s_axi_wready)$fatal(1,"W before AW consumed");@(negedge clk);end
            aw();w();forward_write(i,0,i==3?2:0);cases=cases+1;
            cold();s_axi_araddr=40'h00a4000000+i*4;ar();
            repeat(2)begin #1;if(!m_axi_arvalid || m_axi_araddr!==i*4 || m_axi_arprot!=3)
                $fatal(1,"AR lost");@(negedge clk);end
            m_axi_arready=1;@(negedge clk);m_axi_arready=0;
            m_axi_rvalid=1;@(negedge clk);m_axi_rvalid=0;
            r(0,{96'd0,32'h89abcdef}<<(32*i),1);
            if(ar_count!=1)$fatal(1,"AR count");cases=cases+1;
        end
        cold();s_axi_wdata=32'h12345678;aw();w();forward_write(0,1,0);cases=cases+1;
        cold();ar();authority_live=0;repeat(3)begin #1;if(!m_axi_arvalid)$fatal(1,"lost AR");@(negedge clk);end
        m_axi_arready=1;@(negedge clk);m_axi_arready=0;m_axi_rvalid=1;
        @(negedge clk);m_axi_rvalid=0;r(3,0,1);cases=cases+1;
        $display("M085_NORMAL_BRIDGE_PASS cases=%0d",cases);$finish;
    end
    initial begin #200000;$fatal(1,"timeout");end
endmodule
