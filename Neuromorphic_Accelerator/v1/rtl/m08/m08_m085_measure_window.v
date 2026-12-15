// Passive, single-cold-session measurement candidate. No outputs to control,
// reset, authority, ACK, or AXI readiness. Not connected in accepted bitstream.
// Window includes first sampled work_busy cycle; excludes first sampled
// idle final completed count. Includes gaps between commands, not boot/STOP.
// stall_cycles is the union of VALID&&!READY on five AXI channels; channel
// stalls may overlap. Response wait with VALID low is NOT a channel stall.
module m08_m085_measure_window #(
    parameter integer COMMANDS=75
)(
    input wire clk,retention_resetn,
    input wire work_busy,work_fault,
    input wire [31:0] completed_commands,completed_neurons,completed_pages,
    input wire observer_fault,observer_quiet,
    input wire [159:0] observer_counts, // AW,W,B,AR,R
    input wire [4:0] stalled, // AW,W,B,AR,R
    output reg started,finished,invalid,
    output reg [63:0] window_cycles,busy_cycles,stall_cycles,
    output reg [319:0] channel_stall_cycles,
    output reg [159:0] terminal_counts,
    output reg [31:0] terminal_neurons,terminal_pages
);
    integer i;
    wire end_window=started && !work_busy && completed_commands==COMMANDS;
    wire sample=(started || work_busy) && !finished && !end_window;
    always @(posedge clk) begin
        if(!retention_resetn)begin
            started<=0;finished<=0;invalid<=0;
            window_cycles<=0;busy_cycles<=0;stall_cycles<=0;
            channel_stall_cycles<=0;terminal_counts<=0;
            terminal_neurons<=0;terminal_pages<=0;
        end else begin
            if(work_fault || observer_fault || completed_commands>COMMANDS)
                invalid<=1;
            if(!started && !finished && work_busy)begin
                started<=1;
                if(completed_commands!=0)invalid<=1;
            end
            if(!started && !work_busy && completed_commands!=0)invalid<=1;
            if(sample)begin
                if(&window_cycles)invalid<=1;
                else window_cycles<=window_cycles+1'b1;
                if(work_busy)begin
                    if(&busy_cycles)invalid<=1;
                    else busy_cycles<=busy_cycles+1'b1;
                end
                if(|stalled)begin
                    if(&stall_cycles)invalid<=1;
                    else stall_cycles<=stall_cycles+1'b1;
                end
                for(i=0;i<5;i=i+1)if(stalled[i])begin
                    if(&channel_stall_cycles[i*64+:64])invalid<=1;
                    else channel_stall_cycles[i*64+:64]<=channel_stall_cycles[i*64+:64]+1'b1;
                end
            end
            if(end_window && !finished)begin
                finished<=1;
                terminal_counts<=observer_counts;
                terminal_neurons<=completed_neurons;
                terminal_pages<=completed_pages;
                if(!observer_quiet || |stalled)invalid<=1;
            end
            if(finished && (work_busy || completed_commands!=COMMANDS ||
                observer_counts!=terminal_counts || completed_neurons!=terminal_neurons ||
                completed_pages!=terminal_pages))invalid<=1;
        end
    end
endmodule
