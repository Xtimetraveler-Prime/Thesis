# Native functional-enabled synthesis ONLY, never bitgen or board.
if {[llength $argv] != 1} {error "usage: retained_ooc.tcl <new evidence dir>"}
if {![string match "2025.2*" [version -short]]} {error "requires Vivado 2025.2"}
set evidence [file normalize [lindex $argv 0]]
set base [file normalize [file join $::env(HOME) Thesis_Evidence M08]]
if {[file dirname $evidence] ne $base ||
    ![regexp {^m08_m085_retained_ooc_[A-Za-z0-9_]+$} [file tail $evidence]] ||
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
    m08_m085_retained_axi_page_candidate.v
    m08_m085_retained_axi_bank_bridge.v
    m08_m085_retained_axi_neural_shell.v
    m08_m085_kernel_dma_lease_fence.v
    m08_m085_trusted_control_abi.v
    m08_m085_work_command_sequencer.v
    m08_m085_retained_axil_control.v
    m08_m085_retained_managed_neural_candidate.v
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
synth_design -top m08_m085_retained_managed_neural_candidate \
    -part xck26-sfvc784-2LV-c -mode out_of_context \
    -flatten_hierarchy none -generic ENABLE_RETAINED_SOURCE=1
report_utilization -hierarchical -file [file join $reports 20_ooc_utilization.rpt]
report_timing_summary -report_unconstrained -file [file join $reports 21_ooc_timing.rpt]
report_clocks -file [file join $reports 22_ooc_clocks.rpt]
write_checkpoint [file join $reports 23_enabled_ooc_synth.dcp]
# Hierarchy evidence for review, not a resource-performance claim.
set f [open [file join $reports 24_ooc_hierarchy.txt] {WRONLY CREAT EXCL}]
foreach cell [get_cells -hierarchical -filter {IS_PRIMITIVE == 0}] {
    puts $f "$cell [get_property REF_NAME $cell]"
}
close $f
set f [open [file join $reports 30_native_result.txt] {WRONLY CREAT EXCL}]
puts $f {schema=m08-m085-retained-enabled-ooc-synth-v1}
puts $f {status=ENABLED_OOC_SYNTH_ONLY_NOT_IMPLEMENTED}
puts $f {target_part=xck26-sfvc784-2LV-c}
puts $f "vivado_version=[version -short]"
puts $f {enable_retained_source=1_OOC_ONLY}
puts $f {resource_scope=ENABLED_SYNTHESIS_NOT_ROUTED_NOT_PHYSICAL}
puts $f {physical_programming_authorized=NO}
puts $f {physical_ddr_authorized=NO}
close $f
puts "M085_RETAINED_ENABLED_OOC_SYNTH_COMPLETE_NO_BITSTREAM"
