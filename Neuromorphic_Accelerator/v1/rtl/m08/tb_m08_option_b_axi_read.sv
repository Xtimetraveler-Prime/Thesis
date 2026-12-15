`timescale 1ns/1ps
module tb_m08_option_b_axi_read;
    parameter integer ENABLE=1;
    reg clk=0;always #5 clk=~clk;
    reg cold_resetn=0,permit=1,fault_in=0,req_valid=0,rsp_ready=0,m_axi_arready=0;
    reg [19:0] req_offset=0;
    reg [4:0] req_beats=0;
    reg [5:0] m_axi_rid=0;
    reg [127:0] m_axi_rdata=0;
    reg [1:0] m_axi_rresp=0;
    reg m_axi_rlast=0,m_axi_rvalid=0;
    wire req_ready,rsp_valid,rsp_error,rsp_last,m_axi_arvalid,m_axi_rready,fault,busy,debt;
    wire [127:0] rsp_data;
    wire [5:0] m_axi_arid;
    wire [48:0] m_axi_araddr;
    wire [7:0] m_axi_arlen;
    wire [2:0] m_axi_arsize,m_axi_arprot;
    wire [1:0] m_axi_arburst;
    wire m_axi_arlock,m_axi_aruser;
    wire [3:0] m_axi_arcache,m_axi_arqos;
    integer cases=0,i;
    m08_option_b_axi_read #(.HIDDEN(1000),.ENABLE(ENABLE)) dut(.*);
    task tick;begin @(posedge clk);@(negedge clk);end endtask
    task cold;
        begin cold_resetn=0;permit=1;fault_in=0;req_valid=0;rsp_ready=0;
            m_axi_arready=0;m_axi_rvalid=0;m_axi_rid=0;m_axi_rresp=0;m_axi_rlast=0;
            tick();cold_resetn=1;#1;if(fault||busy||debt)$fatal(1,"cold");end
    endtask
    task offer;
        input integer off,n;
        begin req_offset=off;req_beats=n;req_valid=1;#1;
            if(!req_ready)$fatal(1,"request");tick();req_valid=0;#1;end
    endtask
    task ar;
        input integer off,n;
        begin
            if(!m_axi_arvalid||!debt||m_axi_araddr!=49'h7fe00000+off||
               m_axi_arlen!=n-1||m_axi_arid!=0||m_axi_arsize!=4||m_axi_arburst!=1)
                $fatal(1,"AR");
            tick();#1;if(!m_axi_arvalid||m_axi_araddr!=49'h7fe00000+off||m_axi_arlen!=n-1)$fatal(1,"AR hold");
            m_axi_arready=1;tick();m_axi_arready=0;#1;
            if(!m_axi_rready||!debt)$fatal(1,"R debt");
        end
    endtask
    task deliver;
        input integer value,last,err,id;
        begin
            if(!m_axi_rready)$fatal(1,"R ready");
            m_axi_rdata=value;m_axi_rlast=last;m_axi_rresp=err;m_axi_rid=id;m_axi_rvalid=1;
            tick();m_axi_rvalid=0;#1;
        end
    endtask
    task consume;
        input integer value,last,err;
        begin
            if(!rsp_valid||rsp_data!=={96'd0,value[31:0]}||rsp_last!=last||rsp_error!=err)$fatal(1,"rsp");
            tick();#1;
            if(!rsp_valid||rsp_data!=={96'd0,value[31:0]}||rsp_last!=last||rsp_error!=err)$fatal(1,"rsp hold");
            rsp_ready=1;tick();rsp_ready=0;#1;
        end
    endtask
    task denied;
        input integer off,n;
        begin
            offer(off,n);
            for(i=0;i<n;i=i+1)begin
                tick();#1;if(m_axi_arvalid||debt)$fatal(1,"denied AR");
                consume(0,i==n-1,1);
            end
            if(!fault||busy||debt)$fatal(1,"denial");
            cases=cases+1;
        end
    endtask
    task terminal;
        input integer poisoned;
        begin tick();#1;if(!fault||debt!=poisoned||m_axi_arvalid||m_axi_rready||rsp_valid)$fatal(1,"terminal");cases=cases+1;end
    endtask
    initial begin
        cold();
        if(!ENABLE)begin denied(64,2);$display("M08_OPTION_B_AXI_DEFAULT_DENY_PASS");$finish;end
        offer(64,2);ar(64,2);deliver(1,0,0,0);consume(1,0,0);deliver(2,1,0,0);consume(2,1,0);
        if(fault||busy||debt)$fatal(1,"normal");
        cold();permit=0;denied(64,2);
        cold();denied(0,1);
        cold();denied(4080,2);
        cold();denied(1056,2);
        cold();denied(790592,2);
        cold();offer(64,2);permit=0;tick();#1;ar(64,2);
        deliver(1,0,0,0);consume(1,0,1);deliver(2,1,0,0);consume(2,1,1);terminal(0);
        cold();offer(64,2);ar(64,2);deliver(1,0,2,0);consume(1,0,1);
        deliver(2,1,0,0);consume(2,1,1);terminal(0);
        cold();offer(64,2);ar(64,2);deliver(1,0,0,1);consume(1,0,1);terminal(1);
        cold();offer(64,2);ar(64,2);deliver(1,1,0,0);consume(1,1,1);terminal(1);
        cold();offer(64,1);ar(64,1);deliver(1,0,0,0);consume(1,0,1);terminal(1);
        cold();m_axi_rvalid=1;tick();m_axi_rvalid=0;terminal(0);
        if(cases!=11)$fatal(1,"coverage");
        $display("M08_OPTION_B_AXI_READ_PASS fault_cases=11 poisoned=3");$finish;
    end
    initial begin #100000;$fatal(1,"timeout");end
endmodule
