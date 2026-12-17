# Export only from a copied accepted project and its exact routed checkpoint.
if {[llength $argv]!=2} {error "usage: <copied workspace> <receipt>"}
if {![string match "2025.2*" [version -short]]} {error "Vivado 2025.2 required"}
set work [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
set name nbo1_option_b_route
set top nbo1_option_b_route_wrapper
set run_dir [file join $work project $name.runs impl_1]
set dcp [file join $run_dir nbo1_option_b_route_wrapper_routed.dcp]
set bit [file join $run_dir $top.bit]
set xsa [file join $out nbo1_option_b.xsa]
foreach p [list $bit $xsa [file join $out nbo1_option_b.bit]] {
    if {[file exists $p]} {error "fresh export output required: $p"}
}
set_param general.maxThreads 2
open_project [file join $work project $name.xpr]
if {[get_property PART [current_project]] ne "xck26-sfvc784-2LV-c" ||
    [get_property BOARD_PART [current_project]] ne "xilinx.com:kv260_som:part0:1.4" ||
    [get_property TOP [get_filesets sources_1]] ne $top} {error "project identity mismatch"}
if {[file normalize [get_property DIRECTORY [get_runs impl_1]]] ne $run_dir} {
    error "implementation run not relocated to copy"
}
foreach f [get_files -all] {
    set path [file normalize [get_property NAME $f]]
    if {[string first "$work/" $path]!=0} {error "unrelocated source: $path"}
}
set bd [get_files -quiet *nbo1_option_b_route.bd]
if {[llength $bd]!=1 || ![file isfile $dcp]} {error "unique BD and routed checkpoint required"}
open_run impl_1
if {[get_property PART [current_design]] ne "xck26-sfvc784-2LV-c"} {error "wrong routed part"}
report_route_status -file [file join $out export_route_status.rpt]
report_drc -file [file join $out export_drc.rpt]
report_methodology -file [file join $out export_methodology.rpt]
report_timing_summary -max_paths 20 -report_unconstrained -file [file join $out export_timing.rpt]
report_io -file [file join $out export_io.rpt]
proc readtext {p} {set f [open $p r];set s [read $f];close $f;return $s}
set status [readtext [file join $out export_route_status.rpt]]
foreach {key expected} {{# of routable nets} 27388 {# of fully routed nets} 27388 {# of nets with routing errors} 0} {
    if {![regexp "$key\\.*\\s*:\\s*$expected\\s*:" $status]} {error "route mismatch: $key"}
}
# Only the two individually reviewed DSP recommendations are allowed.
set drc [readtext [file join $out export_drc.rpt]]
if {![regexp {Checks found:\s*2\s*(\n|$)} $drc] ||
    ![regexp {\|\s*DPOP-3\s*\|\s*Warning\s*\|\s*PREG Output pipelining\s*\|\s*1\s*\|} $drc] ||
    ![regexp {\|\s*DPOP-4\s*\|\s*Warning\s*\|\s*MREG Output pipelining\s*\|\s*1\s*\|} $drc] ||
    [regexp {Critical Warning|LUTLP-1|#\d+ Error} $drc] ||
    [regexp -all {accumulator/reader/req_offset1/P\[47:0\]} $drc]!=2} {
    error "unreviewed DRC"
}
if {![regexp {Checks found:\s*0\s*(\n|$)} [readtext [file join $out export_methodology.rpt]]]} {
    error "not clean: methodology"
}
set timing [readtext [file join $out export_timing.rpt]]
if {![regexp -line {^\s*0\.237\s+0\.000\s+0\s+52489\s+0\.011\s+0\.000\s+0\s+52489\s+3\.500\s+0\.000\s+0\s+17240\s*$} $timing] ||
    [string first "All user specified timing constraints are met." $timing]<0} {error "timing summary mismatch"}
foreach name {no_clock constant_clock pulse_width_clock unconstrained_internal_endpoints no_input_delay no_output_delay multiple_clock generated_clocks loops partial_input_delay partial_output_delay latch_loops} {
    if {[regexp -all -line [format {^\d+\. checking %s \(0\)$} $name] $timing]!=2} {error "timing coverage: $name"}
}
report_clocks -file [file join $out export_clocks.rpt]
report_clock_interaction -file [file join $out export_clock_interaction.rpt]
set clk [get_clocks -quiet clk_pl_0]
if {[llength $clk]!=1 || abs([get_property PERIOD $clk]-10.0)>0.001} {error "PL0 clock mismatch"}
set banks [get_cells -hier -filter {REF_NAME == RAMB18E2}]
if {[llength $banks]!=16} {error "expected 16 accumulator BRAMs"}
foreach bank $banks {
    if {![string match */accumulator/* $bank]} {error "unexpected BRAM hierarchy"}
}
set f [open [file join $out export_checks.txt] {WRONLY CREAT EXCL}]
foreach delay {max min} expected {0.237 0.011} {
    set p [get_timing_paths -delay_type $delay -max_paths 1]
    if {[llength $p]!=1} {error "missing timing path"}
    set slack [get_property SLACK $p]
    if {$slack<0 || abs($slack-$expected)>0.001} {error "timing differs from accepted route"}
    puts $f "$delay=$slack"
}
set port [get_ports M08_FAN_PWM]
if {[get_property PACKAGE_PIN $port] ne "A12" || [get_property IOSTANDARD $port] ne "LVCMOS33"} {error "fan pin mismatch"}
set buf {}
foreach pin [get_pins -of_objects [get_nets -segments -of_objects $port] -filter {DIRECTION == OUT}] {
    set cell [get_cells -of_objects $pin]
    if {[get_property REF_NAME $cell] eq "OBUF"} {lappend buf $cell}
}
if {[llength $buf]!=1} {error "fan OBUF absent"}
set ground 0
foreach pin [get_pins -of_objects [get_nets -segments -of_objects [get_pins -of_objects $buf -filter {DIRECTION == IN}]] -filter {DIRECTION == OUT}] {
    if {[get_property REF_NAME [get_cells -of_objects $pin]] eq "GND"} {incr ground}
}
if {$ground!=1} {error "fan ground absent"}
puts $f "fan=GND_OBUF_A12"
puts $f "accumulator_ramb18=16"
puts $f "physical_release=NO"
close $f
# Explicit export only.
write_bitstream $bit
write_hw_platform -fixed -include_bit -file $xsa
file copy $bit [file join $out nbo1_option_b.bit]
close_project
puts "M08_OPTION_B_TRACK_B_RMW_EXACT_EXPORT_COMPLETE"
