# Export only from a copied accepted project and its exact routed checkpoint.
if {[llength $argv]!=2} {error "usage: <copied workspace> <receipt>"}
if {![string match "2025.2*" [version -short]]} {error "Vivado 2025.2 required"}
set work [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
set name nps1_application_route
set top nps1_application_route_wrapper
set run_dir [file join $work project $name.runs impl_1]
set dcp [file join $run_dir nps1_application_route_wrapper_routed.dcp]
set bit [file join $run_dir $top.bit]
set xsa [file join $out nps1_application.xsa]
foreach p [list $bit $xsa [file join $out nps1_application.bit]] {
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
set bd [get_files -quiet *nps1_application_route.bd]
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
foreach {key expected} {{# of routable nets} 13587 {# of fully routed nets} 13587 {# of nets with routing errors} 0} {
    if {![regexp "$key\\.*\\s*:\\s*$expected\\s*:" $status]} {error "route mismatch: $key"}
}
foreach report {export_drc.rpt export_methodology.rpt} {
    if {![regexp {Checks found:\s*0\s*(\n|$)} [readtext [file join $out $report]]]} {error "not clean: $report"}
}
set clk [get_clocks -quiet clk_pl_0]
if {[llength $clk]!=1 || abs([get_property PERIOD $clk]-10.0)>0.001} {error "PL0 clock mismatch"}
set f [open [file join $out export_checks.txt] {WRONLY CREAT EXCL}]
foreach delay {max min} expected {1.672 0.015} {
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
puts $f "physical_release=NO"
close $f
# Explicit export only.
write_bitstream $bit
write_hw_platform -fixed -include_bit -file $xsa
file copy $bit [file join $out nps1_application.bit]
close_project
puts "M08_TRACK_B_TRACE_OFF_EXACT_EXPORT_COMPLETE"
