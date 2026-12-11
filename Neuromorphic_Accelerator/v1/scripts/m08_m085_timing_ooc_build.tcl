# New timing candidate: enabled OOC synth/place/route, never bitgen or board.
if {[llength $argv] != 1} {error "usage: retained_ooc.tcl <new evidence dir>"}
if {![string match "2025.2*" [version -short]]} {error "requires Vivado 2025.2"}
set evidence [file normalize [lindex $argv 0]]
set base [file normalize [file join $::env(HOME) Thesis_Evidence M08]]
if {[file dirname $evidence] ne $base ||
    ![regexp {^m08_m085_timing_ooc_[A-Za-z0-9_]+$} [file tail $evidence]] ||
    ![file isdirectory $evidence] || [file type $evidence] ne "directory"} {
    error "requires new named owner evidence directory"
}
foreach entry [glob -nocomplain -directory $evidence * .*] {
    set leaf [file tail $entry]
    if {$leaf in {. ..}} {continue}
    if {$leaf ni {00_vivado.log 01_vivado.jou 04_stdout.txt 05_stderr.txt} ||
        [file type $entry] ne "file"} {error "nonfresh evidence: $leaf"}
}
set root [file normalize [file join [file dirname [info script]] .. rtl m08]]
set snap [file join $evidence source_snapshot]
set reports [file join $evidence reports]
file mkdir $snap $reports
foreach leaf {
    m08_host_staged_page_bank.sv
    m08_paged_m06_lif_engine.v
    m08_m085_ddr_page_admission.v
    m08_m085_axi128_retained_page_engine.v
    m08_m085_axi_retained_observer.v
    m08_m085_timing_axi_page_candidate.v
    m08_m085_timing_axi_bank_bridge.v
    m08_m085_timing_axi_neural_shell.v
    m08_m085_kernel_dma_lease_fence.v
    m08_m085_trusted_control_abi.v
    m08_m085_work_command_sequencer.v
    m08_m085_retained_axil_control.v
    m08_m085_timing_managed_neural_candidate.v
} {
    set original [file join $root $leaf]
    if {![file isfile $original] || [file type $original] ne "file"} {
        error "missing first-party source: $leaf"
    }
    set dest [file join $snap $leaf]
    file copy $original $dest
    if {[file extension $leaf] eq ".sv"} {read_verilog -sv $dest} else {read_verilog $dest}
}
set xdc [file join $reports 10_ooc_clock.xdc]
set f [open $xdc {WRONLY CREAT EXCL}]
puts $f {create_clock -name retained_ooc_clk -period 10.000 [get_ports clk]}
close $f
read_xdc $xdc
synth_design -top m08_m085_timing_managed_neural_candidate \
    -part xck26-sfvc784-2LV-c -mode out_of_context \
    -flatten_hierarchy none -generic ENABLE_RETAINED_SOURCE=1
report_utilization -hierarchical -file [file join $reports 05_synth_utilization.rpt]
report_timing_summary -report_unconstrained -file [file join $reports 06_synth_timing.rpt]
report_clocks -file [file join $reports 07_synth_clocks.rpt]
write_checkpoint [file join $reports 08_enabled_ooc_synth.dcp]
# Hierarchy evidence for review, not a resource-performance claim.
set f [open [file join $reports 09_synth_hierarchy.txt] {WRONLY CREAT EXCL}]
foreach cell [get_cells -hierarchical -filter {IS_PRIMITIVE == 0}] {
    puts $f "$cell [get_property REF_NAME $cell]"
}
close $f

set clk [get_clocks -quiet retained_ooc_clk]
if {[llength $clk] != 1 || abs([get_property PERIOD $clk]-10.0)>0.0001} {error "expected 10 ns clock"}
# Preserve meaningful enabled hierarchy; do not silently report a pruned design.
proc hierarchy_receipt {path} {
    set f [open $path {WRONLY CREAT EXCL}]
    set refs {}
    foreach c [get_cells -hierarchical -filter {IS_PRIMITIVE == 0}] {
        set ref [get_property REF_NAME $c]
        puts $f "$c $ref"
        lappend refs $ref
    }
    close $f
    foreach required {m08_paged_m06_lif_engine m08_host_staged_page_bank
                      m08_m085_axi128_retained_page_engine m08_m085_axi_retained_observer} {
        if {[lsearch -glob $refs "${required}*"] < 0} {error "missing enabled hierarchy $required"}
    }
}
hierarchy_receipt [file join $reports 10_linked_hierarchy.txt]
opt_design
place_design
write_checkpoint [file join $reports 11_enabled_ooc_placed.dcp]
route_design
report_utilization -hierarchical -file [file join $reports 20_ooc_route_utilization.rpt]
report_timing_summary -report_unconstrained -file [file join $reports 21_ooc_route_timing.rpt]
report_clocks -file [file join $reports 22_ooc_route_clocks.rpt]
report_route_status -file [file join $reports 23_ooc_route_status.rpt]
report_drc -file [file join $reports 24_ooc_route_drc.rpt]
report_methodology -file [file join $reports 25_ooc_route_methodology.rpt]
hierarchy_receipt [file join $reports 26_routed_hierarchy.txt]
write_checkpoint [file join $reports 27_enabled_ooc_routed.dcp]
# Restrict the quantitative check to internal same-clock register paths.
# Boundary ports have no board-level clock insertion or input/output delays.
set regs [all_registers -clock $clk]
if {[llength $regs] == 0} {error "no internal clocked registers"}
foreach delay {max min} {
    set paths [get_timing_paths -from $regs -to $regs -delay_type $delay -max_paths 1]
    if {[llength $paths] != 1} {error "missing internal $delay timing path"}
    set value [get_property SLACK [lindex $paths 0]]
    if {![string is double -strict $value]} {error "invalid internal slack"}
    set slack_$delay $value
    report_timing -from $regs -to $regs -delay_type $delay -max_paths 10 \
        -file [file join $reports 28_internal_${delay}_paths.rpt]
}
# Query the actual reports; a loop is never waived and negative slack is reported.
set drc_text [report_drc -return_string]
set method_text [report_methodology -return_string]
set loop_drc [regexp {LUTLP-1} $drc_text]
set loop_method [regexp {TIMING-23} $method_text]
set f [open [file join $reports 30_native_result.txt] {WRONLY CREAT EXCL}]
puts $f "combinational_loop_drc=$loop_drc"
puts $f "combinational_loop_methodology=$loop_method"
puts $f {schema=m08-m085-timing-ooc-route-v1}
puts $f {status=TIMING_CANDIDATE_OOC_ROUTE_REPORTED_NOT_SYSTEM_TIMING}
puts $f {target_part=xck26-sfvc784-2LV-c}
puts $f "vivado_version=[version -short]"
puts $f {candidate=TIMING_REFINED_V1_2}
puts $f {nominal_clock_period_ns=10.000}
puts $f "internal_setup_slack_ns=$slack_max"
puts $f "internal_hold_slack_ns=$slack_min"
puts $f "internal_register_count=[llength $regs]"
puts $f {boundary_timing=UNCONSTRAINED_NOT_PS_SYSTEM}
puts $f {route_drc_methodology_review=REQUIRED}
puts $f {physical_programming_authorized=NO}
puts $f {physical_ddr_authorized=NO}
close $f
puts "M085_TIMING_OOC_ROUTE_REPORTS_COMPLETE_NO_BITSTREAM_NO_BOARD"
