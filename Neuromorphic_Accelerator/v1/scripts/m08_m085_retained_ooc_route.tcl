# Enabled out-of-context implementation from the owner-verified synth DCP.
# Offline only. No PS/PL system, physical I/O, bitstream or hardware release.
if {[llength $argv] != 2} {error "usage: route.tcl <new evidence dir> <input DCP sha256>"}
if {![string match "2025.2*" [version -short]]} {error "requires Vivado 2025.2"}
set evidence [file normalize [lindex $argv 0]]
set base [file normalize [file join $::env(HOME) Thesis_Evidence M08]]
if {[file dirname $evidence] ne $base ||
    ![regexp {^m08_m085_retained_route_[A-Za-z0-9_]+$} [file tail $evidence]] ||
    ![file isdirectory $evidence] || [file type $evidence] ne "directory"} {
    error "requires new named owner evidence directory"
}
set allowed {00_vivado.log 01_vivado.jou 04_stdout.txt 05_stderr.txt input}
foreach entry [glob -nocomplain -directory $evidence * .*] {
    set leaf [file tail $entry]
    if {$leaf in {. ..}} {continue}
    if {$leaf ni $allowed || ($leaf eq "input" && [file type $entry] ne "directory") ||
        ($leaf ne "input" && [file type $entry] ne "file")} {error "nonfresh evidence: $leaf"}
}
set input [file join $evidence input enabled_ooc_synth.dcp]
set expected [lindex $argv 1]
if {![regexp {^[0-9a-f]{64}$} $expected] || ![file isfile $input] ||
    [file type $input] ne "file" || [lindex [exec sha256sum -- $input] 0] ne $expected} {
    error "input DCP absent or differs from owner original receipt"
}
set reports [file join $evidence reports]
file mkdir $reports
# Explicit OOC relink is essential; a normal top-level link can trim
# unconnected boundary signals or attempt package I/O implementation.
read_checkpoint $input
link_design -mode out_of_context -top m08_m085_retained_managed_neural_candidate -part xck26-sfvc784-2LV-c
set clk [get_clocks -quiet retained_ooc_clk]
if {[llength $clk] == 0} {
    create_clock -name retained_ooc_clk -period 10.000 [get_ports clk]
    set clk [get_clocks retained_ooc_clk]
}
if {[llength $clk] != 1 || abs([get_property PERIOD $clk]-10.0)>0.0001} {
    error "expected exact nominal 10 ns OOC clock"
}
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
set f [open [file join $reports 30_native_result.txt] {WRONLY CREAT EXCL}]
puts $f {schema=m08-m085-enabled-ooc-route-v1}
puts $f {status=ENABLED_OOC_ROUTE_REPORTED_NOT_SYSTEM_TIMING}
puts $f {target_part=xck26-sfvc784-2LV-c}
puts $f "vivado_version=[version -short]"
puts $f "input_dcp_sha256=$expected"
puts $f {nominal_clock_period_ns=10.000}
puts $f "internal_setup_slack_ns=$slack_max"
puts $f "internal_hold_slack_ns=$slack_min"
puts $f "internal_register_count=[llength $regs]"
puts $f {boundary_timing=UNCONSTRAINED_NOT_PS_SYSTEM}
puts $f {route_drc_methodology_review=REQUIRED}
puts $f {physical_programming_authorized=NO}
puts $f {physical_ddr_authorized=NO}
close $f
puts "M085_ENABLED_OOC_ROUTE_REPORTS_COMPLETE_NO_BITSTREAM_NO_BOARD"
