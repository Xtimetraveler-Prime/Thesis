// Actual source simulation, input/expected output generated from frozen scalar oracle.
module tb_m08_application_page24;
    reg clk=0;always #5 clk=~clk;
    reg resetn=0,start=0;
    reg [2:0] expected_page=0;
    reg [4:0] expected_tick=0;
    reg [2047:0] page_in=0;
    reg [447:0] currents_in=0;
    wire busy,done,fault;
    wire [2047:0] page_out;
    wire [6:0] spikes_out;
    m08_application_page24 dut(.*);
    // packed vector = page id, tick, input page, currents, expected page, spike bits
    reg [4558:0] vectors[0:4095];
    reg [2047:0] want,prior;
    reg [6:0] want_spikes,prior_spikes;
    reg [4095:0] filename;
    integer n,i,cycles;
    task step;begin @(posedge clk);#1;@(negedge clk);end endtask
    task pulse;begin start=1;step;start=0;end endtask
    task reset;begin resetn=0;step;resetn=1;step;end endtask
    task reject;
        begin
            prior=page_out;prior_spikes=spikes_out;
            pulse;
            repeat(12)begin
                step;
                if(done || page_out!==prior || spikes_out!==prior_spikes)
                    $fatal(1,"partial publication on invalid page");
            end
            if(!fault || busy)$fatal(1,"invalid page did not latch fault");
            pulse;step;if(!fault || busy || done)$fatal(1,"fault accepted retry");
        end
    endtask
    initial begin
        if(!$value$plusargs("vectors=%s",filename) || !$value$plusargs("n=%d",n) ||
           n<1 || n>4096)$fatal(1,"vector arguments");
        $readmemh(filename,vectors,0,n-1);
        @(negedge clk);reset;
        for(i=0;i<n;i=i+1)begin
            {expected_page,expected_tick,page_in,currents_in,want,want_spikes}=vectors[i];
            prior=page_out;prior_spikes=spikes_out;
            pulse;
            // Change bus inputs while busy: latched data must remain authoritative.
            page_in=0;currents_in=0;expected_page=7;expected_tick=31;
            for(cycles=0;cycles<12 && !done && !fault;cycles=cycles+1)begin
                if(page_out!==prior || spikes_out!==prior_spikes)
                    $fatal(1,"early publication");
                step;
            end
            if(fault || !done || busy || page_out!==want || spikes_out!==want_spikes)
                $fatal(1,"vector %0d mismatch busy=%b done=%b fault=%b",i,busy,done,fault);
            step;
            if(done)$fatal(1,"done not pulse");
        end
        // Invalid last record must not expose six prior scratch updates.
        {expected_page,expected_tick,page_in,currents_in,want,want_spikes}=vectors[0];
        page_in[256+6*256+31]=~page_in[256+6*256+31];
        reject;
        reset;
        {expected_page,expected_tick,page_in,currents_in,want,want_spikes}=vectors[0];
        expected_tick=expected_tick+1'b1;reject;
        reset;
        {expected_page,expected_tick,page_in,currents_in,want,want_spikes}=vectors[0];
        page_in[256+6*256+224+:16]=4097;reject;
        reset;
        {expected_page,expected_tick,page_in,currents_in,want,want_spikes}=vectors[0];
        pulse;start=1;step;start=0;step;
        if(!fault || busy || done || page_out!=0)$fatal(1,"overlap accepted");
        $display("M08_APPLICATION_PAGE24_ORACLE_PASS vectors=%0d",n);
        $finish;
    end
    initial begin #2000000;$fatal(1,"timeout");end
endmodule
