`timescale 1ns/1ps
module tb_m08_phase3_fault_bridge;
    parameter integer SRC_HALF=7;
    parameter integer DST_HALF=5;
    reg src_clk=0,dst_clk=0,src_run=1;
    always #SRC_HALF if(src_run) src_clk=~src_clk;
    always #DST_HALF dst_clk=~dst_clk;
    reg src_cold_resetn=0,dst_cold_resetn=0;
    reg src_operational_resetn=1,src_event=0,invalidate_req=0;
    wire src_invalid,intent_seen,mutation_permitted,dst_ready,dst_fault,watchdog_fault;
    reg qualify=0,start_req=0,complete_req=0,publish_req=0,result_req=0;
    reg [31:0] epoch_in=7,seq_in=0;
    wire start_grant,publish_grant,result_grant,completion_seen;
    wire attempted,qualified,fault,outstanding,published,result_taken;
    wire [7:0] first_cause;
    wire [31:0] epoch,last_seq,debt_seq;
    integer cases=0,k;
    m08_phase3_fault_bridge #(.TIMEOUT_CYCLES(32)) bridge(
        .src_clk(src_clk),.dst_clk(dst_clk),.src_cold_resetn(src_cold_resetn),
        .dst_cold_resetn(dst_cold_resetn),.src_operational_resetn(src_operational_resetn),
        .src_event(src_event),.invalidate_req(invalidate_req),.dst_fault_retained(fault),
        .src_invalid(src_invalid),.intent_seen(intent_seen),.mutation_permitted(mutation_permitted),
        .dst_ready(dst_ready),.dst_fault(dst_fault),.watchdog_fault(watchdog_fault));
    m08_phase3_local_interlock consumer(
        .clk(dst_clk),.cold_resetn(dst_cold_resetn),.operational_resetn(1'b1),
        .qualify(qualify),.cold_cut_ok(dst_ready),.authority_live(1'b1),
        .source_fault(dst_fault),.downstream_fault(1'b0),.deadline_ok(1'b1),
        .start_req(start_req),.complete_req(complete_req),.publish_req(publish_req),
        .result_req(result_req),.epoch_in(epoch_in),.seq_in(seq_in),
        .bounds_ok(1'b1),.token_ok(1'b1),.response_ok(1'b1),.publication_ok(1'b1),
        .start_grant(start_grant),.publish_grant(publish_grant),.result_grant(result_grant),
        .completion_seen(completion_seen),.attempted(attempted),.qualified(qualified),
        .fault(fault),.outstanding(outstanding),.published(published),.result_taken(result_taken),
        .first_cause(first_cause),.epoch(epoch),.last_seq(last_seq),.debt_seq(debt_seq));
    task dtick;
        begin @(posedge dst_clk); @(negedge dst_clk); end
    endtask
    task cold;
        input integer run_source;
        begin
            src_run=1;src_cold_resetn=0;dst_cold_resetn=0;
            src_operational_resetn=1;src_event=0;invalidate_req=0;
            qualify=0;start_req=0;complete_req=0;publish_req=0;result_req=0;
            epoch_in=7;seq_in=0;
            repeat(4)@(negedge src_clk);
            @(negedge dst_clk);
            if(src_invalid||fault||dst_ready||mutation_permitted||watchdog_fault)
                $fatal(1,"cold state");
            @(negedge src_clk);src_cold_resetn=1;src_run=run_source;
            @(negedge dst_clk);dst_cold_resetn=1;
        end
    endtask
    task arm;
        begin
            wait(dst_ready);@(negedge dst_clk);
            qualify=1;dtick();qualify=0;
            #1;if(!qualified||fault)$fatal(1,"arm");
        end
    endtask
    task denied;
        begin
            wait(fault);@(negedge dst_clk);
            seq_in=1;start_req=1;
            #1;if(start_grant||publish_grant||result_grant)$fatal(1,"fault grant");
            dtick();start_req=0;
            if(!fault||first_cause!=1)$fatal(1,"first cause");
        end
    endtask
    task start;
        begin
            @(negedge dst_clk);seq_in=1;start_req=1;
            #1;if(!start_grant)$fatal(1,"healthy start");
            dtick();start_req=0;
            #1;if(!outstanding)$fatal(1,"debt missing");
        end
    endtask
    initial begin
        // Healthy clock exchange across many challenge cycles.
        cold(1);arm();repeat(120)dtick();
        if(!dst_ready||fault||watchdog_fault||mutation_permitted)$fatal(1,"false timeout");
        start();seq_in=1;complete_req=1;dtick();complete_req=0;
        seq_in=2;publish_req=1;#1;if(!publish_grant)$fatal(1,"healthy publish");
        dtick();publish_req=0;seq_in=3;result_req=1;
        #1;if(!result_grant)$fatal(1,"healthy result");
        dtick();result_req=0;if(!result_taken||fault)$fatal(1,"healthy lifecycle");
        cases=cases+1;

        // One source-edge event survives loss of raw pulse.
        cold(1);arm();@(negedge src_clk);src_event=1;
        @(negedge src_clk);src_event=0;
        if(!src_invalid)$fatal(1,"source retention");
        denied();if(mutation_permitted)$fatal(1,"spontaneous event authorized mutation");
        cases=cases+1;

        // Planned mutation requires returned acknowledgement, not just request.
        cold(1);arm();start();@(negedge src_clk);invalidate_req=1;
        #1;if(mutation_permitted)$fatal(1,"early mutation");
        @(negedge src_clk);invalidate_req=0;
        wait(mutation_permitted);@(negedge dst_clk);
        if(!intent_seen||!src_invalid||!fault||!outstanding)$fatal(1,"ack or debt");
        seq_in=1;complete_req=1;#1;if(!completion_seen)$fatal(1,"completion blocked");
        dtick();complete_req=0;
        if(outstanding||!fault)$fatal(1,"debt retirement");
        denied();cases=cases+1;

        // Source operational reset is not the retention reset.
        cold(1);arm();@(negedge src_clk);src_operational_resetn=0;
        @(negedge src_clk);src_operational_resetn=1;
        denied();if(!src_invalid||mutation_permitted)$fatal(1,"reset retention");
        cases=cases+1;

        // Stopped source before initial challenge: qualification never ready.
        cold(0);wait(watchdog_fault);@(negedge dst_clk);
        if(dst_ready||qualified||!fault)$fatal(1,"startup timeout");
        denied();cases=cases+1;

        // Stopped source after admission; resumption cannot clear fault.
        cold(1);arm();@(negedge src_clk);src_run=0;
        wait(watchdog_fault);denied();
        src_run=1;repeat(100)dtick();
        if(dst_ready||!fault||!watchdog_fault)$fatal(1,"watchdog recovery");
        cases=cases+1;

        // Explicit counterexample: source invalidation has not crossed the
        // synchronizer yet. Destination can grant in the propagation window.
        // Observe at first destination edge after the source captures event.
        cold(1);arm();@(negedge src_clk);src_event=1;
        @(posedge src_clk);#1;
        if(!src_invalid)$fatal(1,"event missing");
        // At most one dst edge has occurred since the source latch changed.
        // Drive request now and examine combinational grant before next edge.
        seq_in=1;start_req=1;#0.1;
        if(!start_grant||dst_fault)$fatal(1,"expected CDC visibility gap");
        start_req=0;
        @(negedge src_clk);src_event=0;
        denied();cases=cases+1;

        // Sub-source-cycle pulse can still escape; not a physical fault proof.
        cold(1);arm();@(negedge src_clk);#1;src_event=1;#1;src_event=0;
        repeat(30)dtick();
        if(src_invalid||fault)$fatal(1,"unexpected asynchronous capture");
        cases=cases+1;
        $display("M08_PHASE3_FAULT_BRIDGE_PASS cases=%0d cdc_gap=1 invisible_source_pulse=1",cases);
        $finish;
    end
    initial begin #200000;$fatal(1,"timeout");end
endmodule
