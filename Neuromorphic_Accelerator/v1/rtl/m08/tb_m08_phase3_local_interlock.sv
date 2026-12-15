`timescale 1ns/1ps
module tb_m08_phase3_local_interlock;
    reg clk=0; always #5 clk=~clk;
    reg cold_resetn=0, operational_resetn=1, qualify=0,cold_cut_ok=1,authority_live=1;
    reg source_fault=0,downstream_fault=0,deadline_ok=1;
    reg start_req=0,complete_req=0,publish_req=0,result_req=0;
    reg [31:0] epoch_in=7,seq_in=0;
    reg bounds_ok=1,token_ok=1,response_ok=1,publication_ok=1;
    wire start_grant,publish_grant,result_grant,completion_seen;
    wire attempted,qualified,fault,outstanding,published,result_taken;
    wire [7:0] first_cause;
    wire [31:0] epoch,last_seq,debt_seq;
    integer cases=0,i,j;
    reg [7:0] saved;
    m08_phase3_local_interlock dut(.*);
    task tick;
        begin @(posedge clk); @(negedge clk); end
    endtask
    task cold;
        begin
            cold_resetn=0;operational_resetn=1;qualify=0;cold_cut_ok=1;authority_live=1;
            source_fault=0;downstream_fault=0;deadline_ok=1;
            start_req=0;complete_req=0;publish_req=0;result_req=0;
            epoch_in=7;seq_in=0;bounds_ok=1;token_ok=1;response_ok=1;publication_ok=1;
            tick();cold_resetn=1;
            #1;if(attempted||qualified||fault||outstanding||published||result_taken||first_cause)
                $fatal(1,"cold state");
        end
    endtask
    task arm;
        begin
            qualify=1;tick();qualify=0;
            #1;if(!attempted||!qualified||fault||epoch!=7)$fatal(1,"qualification");
        end
    endtask
    task start;
        input [31:0] seq;
        begin
            seq_in=seq;start_req=1;#1;if(!start_grant)$fatal(1,"start refused");
            tick();start_req=0;#1;if(!outstanding||debt_seq!=seq)$fatal(1,"missing debt");
        end
    endtask
    task finish_debt;
        input [31:0] seq;
        begin
            seq_in=seq;complete_req=1;#1;if(!completion_seen)$fatal(1,"completion refused");
            tick();complete_req=0;#1;if(outstanding)$fatal(1,"debt not retired");
        end
    endtask
    task publish;
        input [31:0] seq;
        begin
            seq_in=seq;publish_req=1;#1;if(!publish_grant)$fatal(1,"publication refused");
            tick();publish_req=0;#1;if(!published)$fatal(1,"publication missing");
        end
    endtask
    task deny;
        begin
            #1;if(start_grant||publish_grant||result_grant)$fatal(1,"unsafe grant");
            tick();start_req=0;publish_req=0;result_req=0;qualify=0;complete_req=0;
            #1;if(!fault||first_cause==0)$fatal(1,"fault not retained");
            saved=first_cause;
            source_fault=0;downstream_fault=0;operational_resetn=1;
            authority_live=1;deadline_ok=1;bounds_ok=1;token_ok=1;
            response_ok=1;publication_ok=1;cold_cut_ok=1;epoch_in=7;seq_in=0;
            qualify=1;tick();qualify=0;
            #1;if(!fault||first_cause!==saved)$fatal(1,"rearm or first cause drift");
            cases=cases+1;
        end
    endtask
    task inject;
        input integer kind;
        begin
            case(kind)
                0: source_fault=1;
                1: downstream_fault=1;
                2: operational_resetn=0;
                3: authority_live=0;
                4: deadline_ok=0;
                5: bounds_ok=0;
                6: token_ok=0;
                7: epoch_in=8;
                8: seq_in=0;
            endcase
        end
    endtask
    initial begin
        // Two serial transactions, publication and one result.
        cold();arm();start(1);finish_debt(1);start(2);finish_debt(2);publish(3);
        seq_in=4;result_req=1;#1;if(!result_grant)$fatal(1,"result refused");
        tick();result_req=0;#1;if(!result_taken||fault||last_seq!=4)$fatal(1,"result");
        seq_in=5;result_req=1;deny();
        // All nine invalidations coincide with each new transaction/publication/result.
        for(i=0;i<3;i=i+1)for(j=0;j<9;j=j+1)begin
            cold();arm();
            if(i==0)begin seq_in=1;start_req=1;end
            else if(i==1)begin seq_in=1;publish_req=1;end
            else begin publish(1);seq_in=2;result_req=1;end
            inject(j);deny();
            if(outstanding||result_taken||(i!=2 && published))$fatal(1,"side effect");
        end
        // Fault in flight: no new work, existing matching completion still tracked.
        for(i=0;i<5;i=i+1)begin
            cold();arm();start(1);inject(i);deny();
            if(!outstanding)$fatal(1,"fault lost debt");
            finish_debt(1);if(!fault||first_cause!==saved)$fatal(1,"fault cleared on completion");
        end
        cold();arm();start(1);seq_in=2;complete_req=1;deny();
        if(!outstanding)$fatal(1,"wrong completion retired debt");
        finish_debt(1);
        cold();arm();start(1);seq_in=1;complete_req=1;response_ok=0;
        #1;if(!completion_seen)$fatal(1,"bad response not counted");
        deny();if(outstanding||first_cause!=8'h40)$fatal(1,"response failure");
        cold();arm();start(1);seq_in=1;complete_req=1;publish_req=1;deny();
        if(!outstanding||published)$fatal(1,"simultaneous completion/publication");
        cold();arm();start(1);seq_in=2;publish_req=1;deny();
        if(!outstanding||published)$fatal(1,"early publication");
        cold();arm();seq_in=1;result_req=1;deny();
        cold();arm();seq_in=1;publish_req=1;publication_ok=0;deny();
        cold();arm();publish(1);seq_in=2;result_req=1;publication_ok=0;deny();
        cold();qualify=1;cold_cut_ok=0;deny();
        cold();qualify=1;epoch_in=0;deny();
        cold();source_fault=1;qualify=1;deny();
        cold();arm();source_fault=1;downstream_fault=1;deny();
        if(first_cause!=8'h03)$fatal(1,"simultaneous first cause");
        // Between-edge pulse is explicitly OUTSIDE the sampled contract.
        cold();arm();#1;source_fault=1;#1;source_fault=0;tick();
        if(fault)$fatal(1,"unexpected asynchronous latch");
        $display("M08_PHASE3_LOCAL_INTERLOCK_PASS fault_cases=%0d invisible_pulse=1",cases);
        $finish;
    end
    initial begin #200000;$fatal(1,"timeout");end
endmodule
