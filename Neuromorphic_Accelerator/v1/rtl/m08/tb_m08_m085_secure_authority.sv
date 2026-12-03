`timescale 1ns/1ps
// Actual retained secure endpoint; artificial master ID only for tests.
module tb_m08_m085_secure_authority;
    parameter integer ENABLE=1;
    reg clk=0;always #5 clk=~clk;
    reg retention_resetn=0,operational_resetn=0;
    reg source_quiet=1,downstream_quiet=1,source_fault=0,downstream_fault=0;
    reg [159:0] source_counts=0,downstream_counts=0;
    reg [31:0] active_generation=0;
    wire authority_live,initial_ack,consumed,fault,generation_seen;
    wire publication_seen=1'b0;
    wire startup_ready=1'b0;
    wire startup_qualify;
    reg [15:0] s_axi_awid=16'h1234,s_axi_arid=16'h4567;
    reg [39:0] s_axi_awaddr=40'h00a4001000,s_axi_araddr=40'h00a4001010;
    reg [15:0] s_axi_awuser=16'hbeef,s_axi_aruser=16'hbeef;
    reg [2:0] s_axi_awprot=1,s_axi_arprot=1,s_axi_awsize=2,s_axi_arsize=2;
    reg [7:0] s_axi_awlen=0,s_axi_arlen=0;
    reg [1:0] s_axi_awburst=1,s_axi_arburst=1;
    reg s_axi_awlock=0,s_axi_arlock=0,s_axi_awvalid=0,s_axi_arvalid=0;
    wire s_axi_awready,s_axi_wready,s_axi_arready;
    reg [127:0] s_axi_wdata=1;
    reg [15:0] s_axi_wstrb=16'hf;
    reg s_axi_wlast=1,s_axi_wvalid=0,s_axi_bready=0,s_axi_rready=0;
    wire [15:0] s_axi_bid,s_axi_rid;
    wire [1:0] s_axi_bresp,s_axi_rresp;
    wire s_axi_bvalid,s_axi_rvalid,s_axi_rlast;
    wire [127:0] s_axi_rdata;
    integer cases=0;
    m08_m085_secure_authority #(.ENABLE_REVIEWED_MASTER(ENABLE),
        .MASTER_MASK(16'hffff),.MASTER_VALUE(16'hbeef)) dut(.*);
    task cold;
        begin
            @(negedge clk);retention_resetn=0;operational_resetn=0;
            source_quiet=1;downstream_quiet=1;source_fault=0;downstream_fault=0;
            source_counts=0;downstream_counts=0;active_generation=0;
            s_axi_awaddr=40'h00a4001000;s_axi_araddr=40'h00a4001010;
            s_axi_awuser=16'hbeef;s_axi_aruser=16'hbeef;
            s_axi_awprot=1;s_axi_arprot=1;s_axi_awsize=2;s_axi_arsize=2;
            s_axi_awlen=0;s_axi_arlen=0;s_axi_awburst=1;s_axi_arburst=1;
            s_axi_awlock=0;s_axi_arlock=0;s_axi_awvalid=0;s_axi_arvalid=0;
            s_axi_wdata=1;s_axi_wstrb=16'hf;s_axi_wlast=1;s_axi_wvalid=0;
            s_axi_bready=0;s_axi_rready=0;
            repeat(3)@(negedge clk);retention_resetn=1;operational_resetn=1;
            repeat(2)@(negedge clk);if(authority_live||initial_ack||consumed||fault)$fatal(1,"not closed");
        end
    endtask
    task address;
        begin
            s_axi_awvalid=1;#1;if(!s_axi_awready)$fatal(1,"AW stalled");
            @(negedge clk);s_axi_awvalid=0;
        end
    endtask
    task beat;
        begin
            s_axi_wvalid=1;#1;if(!s_axi_wready)$fatal(1,"W stalled");
            @(negedge clk);s_axi_wvalid=0;
        end
    endtask
    task response;
        input [1:0] expected;
        begin
            repeat(3)begin
                #1;if(!s_axi_bvalid||s_axi_bresp!==expected||s_axi_bid!==16'h1234)
                    $fatal(1,"bad B expected=%d got=%d",expected,s_axi_bresp);
                @(negedge clk);
            end
            s_axi_bready=1;@(negedge clk);s_axi_bready=0;
            #1;if(s_axi_bvalid)$fatal(1,"duplicate B");
            @(negedge clk);
        end
    endtask
    task write_cmd;
        input [31:0] cmd;
        input [1:0] expected;
        integer n,i;
        begin
            s_axi_wdata=cmd;n=s_axi_awlen+1;address();
            for(i=0;i<n;i=i+1)begin
                if(n!=1)s_axi_wlast=(i==n-1);
                beat();
                if(i!=n-1 && s_axi_bvalid)$fatal(1,"early B");
            end
            response(expected);
        end
    endtask
    task read_status;
        input [1:0] expected;
        input [4:0] bits;
        integer n,i,j;
        begin
            n=s_axi_arlen+1;s_axi_arvalid=1;#1;
            if(!s_axi_arready)$fatal(1,"AR stalled");
            @(negedge clk);s_axi_arvalid=0;
            for(i=0;i<n;i=i+1)begin
                for(j=0;j<2;j=j+1)begin
                    #1;if(!s_axi_rvalid||s_axi_rresp!==expected||
                          s_axi_rid!==16'h4567||s_axi_rdata!=={123'd0,bits}||
                          s_axi_rlast!==(i==n-1))$fatal(1,"bad R i=%d",i);
                    @(negedge clk);
                end
                s_axi_rready=1;@(negedge clk);s_axi_rready=0;
            end
            #1;if(s_axi_rvalid)$fatal(1,"duplicate R");
            @(negedge clk);
        end
    endtask
    task denied;
        begin
            write_cmd(1,3);
            if(authority_live||consumed||fault)$fatal(1,"denial changed state");
            cases=cases+1;
        end
    endtask
    task arm;
        begin
            write_cmd(1,0);
            if(!authority_live||!initial_ack||!consumed||fault)$fatal(1,"arm failed");
        end
    endtask
    task dead;
        begin
            if(authority_live||initial_ack||!consumed||!fault)$fatal(1,"not sticky dead");
            write_cmd(1,3);
            if(authority_live||initial_ack||!consumed||!fault)$fatal(1,"rearmed");
            cases=cases+1;
        end
    endtask
    integer i;
    initial begin
        cold();
        if(ENABLE==0)begin
            denied();read_status(3,0);
            $display("M085_SECURE_DEFAULT_DENY_PASS");$finish;
        end
        for(i=0;i<8;i=i+1)if(i!=1)begin
            cold();s_axi_awprot=i;denied();s_axi_arprot=i;read_status(3,0);
        end
        cold();s_axi_awuser=16'hbeee;denied();s_axi_aruser=16'hbeee;read_status(3,0);
        cold();s_axi_awaddr=40'h01a4001000;denied();s_axi_araddr=40'h01a4001010;read_status(3,0);
        cold();s_axi_awaddr=40'h00a4001004;denied();
        cold();s_axi_awsize=4;denied();
        cold();s_axi_awburst=2;denied();
        cold();s_axi_awlock=1;denied();
        cold();s_axi_wstrb=16'hffff;denied();
        cold();s_axi_wlast=0;denied();
        cold();s_axi_awlen=255;denied();s_axi_arlen=255;read_status(3,0);
        cold();write_cmd(3,3);if(consumed)$fatal(1,"unknown command changed state");cases=cases+1;
        // W presented before AW must stall, not be consumed.
        cold();s_axi_wvalid=1;repeat(3)begin #1;if(s_axi_wready)$fatal(1,"W before AW");@(negedge clk);end
        address();beat();response(0);
        if(!authority_live||!initial_ack)$fatal(1,"W-first arm");
        read_status(0,5'b01011);
        write_cmd(1,3);if(!authority_live)$fatal(1,"duplicate arm altered session");
        active_generation=1;@(negedge clk);
        if(!authority_live||initial_ack||!generation_seen)$fatal(1,"grant ack not consumed");
        source_counts=1;downstream_counts=1;source_quiet=0;downstream_quiet=0;
        @(negedge clk);if(!authority_live||initial_ack)$fatal(1,"normal traffic revoked");
        write_cmd(2,0);if(authority_live||initial_ack||!consumed||fault)$fatal(1,"revoke");
        write_cmd(1,3);cases=cases+1;
        cold();write_cmd(2,0);write_cmd(1,3);if(authority_live||!consumed)$fatal(1,"prearm revoke");cases=cases+1;
        // AW attributes are captured, never borrowed from a later cycle.
        cold();s_axi_awuser=0;address();s_axi_awuser=16'hbeef;beat();response(3);
        if(consumed)$fatal(1,"wrong captured master");cases=cases+1;
        cold();address();s_axi_awuser=0;s_axi_awprot=3;beat();response(0);
        if(!authority_live)$fatal(1,"AW permission not captured");cases=cases+1;
        // Lost pregrant quiet cannot be manufactured by later zero counters.
        cold();source_quiet=0;@(negedge clk);source_quiet=1;dead();
        cold();downstream_counts=1;@(negedge clk);downstream_counts=0;dead();
        cold();downstream_fault=1;@(negedge clk);downstream_fault=0;dead();
        cold();source_fault=1;@(negedge clk);source_fault=0;dead();
        cold();active_generation=1;@(negedge clk);active_generation=0;dead();
        cold();arm();active_generation=2;@(negedge clk);active_generation=0;dead();
        cold();arm();active_generation=1;@(negedge clk);active_generation=0;@(negedge clk);dead();
        cold();arm();source_quiet=0;@(negedge clk);source_quiet=1;dead();
        cold();arm();operational_resetn=0;@(negedge clk);operational_resetn=1;dead();
        cold();address();operational_resetn=0;@(negedge clk);operational_resetn=1;
        beat();response(3);dead();
        // Reset during stalled B cannot withdraw the response or reopen.
        cold();address();beat();operational_resetn=0;@(negedge clk);
        operational_resetn=1;response(0);dead();
        // Stalled secure read response is a snapshot, retained across reset.
        cold();arm();s_axi_arvalid=1;@(negedge clk);s_axi_arvalid=0;
        operational_resetn=0;repeat(3)begin @(negedge clk);#1;
            if(!s_axi_rvalid||s_axi_rdata!==128'd11||s_axi_rresp!=0||!s_axi_rlast)
                $fatal(1,"R changed on reset");
        end
        @(negedge clk);s_axi_rready=1;@(negedge clk);s_axi_rready=0;operational_resetn=1;dead();
        $display("M085_SECURE_AUTHORITY_PASS cases=%0d",cases);$finish;
    end
    initial begin #200000;$fatal(1,"timeout");end
endmodule
