# Offline OOC synthesis, actual primitive netlist functional simulation input.
# No route, target access, bitstream or hardware manager.
if {$argc != 1} {error "receipt directory required"}
set receipt [file normalize [lindex $argv 0]]
# Query the actual synthesis process, not a marketing/version banner.
set actual_version [version -short]
set f [open [file join $receipt vivado_version_short.txt] w]
puts $f $actual_version
close $f
if {$actual_version ne "2025.2"} {error "Vivado 2025.2 required; Tcl reported $actual_version"}
read_verilog [file join $receipt inputs rtl m08 m08_option_b_weight_reader.v]
read_verilog [file join $receipt inputs rtl m08 m08_option_b_accumulator.v]
synth_design -top m08_option_b_accumulator -part xck26-sfvc784-2LV-c -generic HIDDEN=1000 -mode out_of_context
set rams [get_cells -hier -filter {REF_NAME =~ RAMB*}]
set f [open [file join $receipt block_ram_cells.txt] w]
foreach cell $rams {puts $f "$cell [get_property REF_NAME $cell]"}
close $f
if {[llength $rams] == 0} {error "scaled synchronous block RAM not inferred"}
report_utilization -file [file join $receipt utilization.rpt]
write_checkpoint -force [file join $receipt bank_synth.dcp]
write_verilog -force -mode funcsim [file join $receipt bank_funcsim.v]
puts "M08_OPTION_B_BANK_OOC_SYNTH_ONLY"
