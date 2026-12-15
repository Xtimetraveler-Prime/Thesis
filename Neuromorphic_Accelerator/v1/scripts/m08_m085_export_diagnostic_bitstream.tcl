# Offline export of the exact previously accepted routed design only.
# No device connection, project rebuild, timing exception, or flash operation.
if {[llength $argv] != 2} {error "usage: <verified checkpoint copy> <receipt directory>"}
if {![string match "2025.2*" [version -short]]} {error "Vivado 2025.2 required"}
set dcp [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
if {![file isfile $dcp] || ![file isdirectory $out]} {error "missing export input"}
set bit [file join $out m085_deny_diagnostic.bit]
if {[file exists $bit]} {error "fresh export required"}
set_param general.maxThreads 2
open_checkpoint $dcp
if {![string equal -nocase [get_property PART [current_design]] xck26-sfvc784-2LV-c]} {
    error "wrong part"
}
report_route_status -file [file join $out export_route_status.rpt]
report_drc -file [file join $out export_drc.rpt]
report_methodology -file [file join $out export_methodology.rpt]
report_timing_summary -max_paths 20 -report_unconstrained -file [file join $out export_timing.rpt]
report_io -file [file join $out export_io.rpt]
proc readtext {p} {set f [open $p r];set s [read $f];close $f;return $s}
set route [readtext [file join $out export_route_status.rpt]]
foreach {key expected} {{# of routable nets} 19583 {# of fully routed nets} 19583 {# of nets with routing errors} 0} {
    if {![regexp "$key\\.*\\s*:\\s*$expected\\s*:" $route]} {error "route mismatch: $key"}
}
foreach report {export_drc.rpt export_methodology.rpt} {
    if {![regexp {Checks found:\s*0\s*(\n|$)} [readtext [file join $out $report]]]} {
        error "native checks not clean: $report"
    }
}
set clk [get_clocks -quiet clk_pl_0]
if {[llength $clk]!=1 || abs([get_property PERIOD $clk]-10.0)>0.001} {error "PL clock changed"}
set f [open [file join $out export_checks.txt] {WRONLY CREAT EXCL}]
puts $f "part=[get_property PART [current_design]]"
puts $f "pl0_period_ns=[get_property PERIOD $clk]"
foreach delay {max min} {
    set p [get_timing_paths -delay_type $delay -max_paths 1]
    if {[llength $p]!=1} {close $f;error "missing timing path"}
    set slack [get_property SLACK $p]
    if {$slack<0} {close $f;error "negative timing slack"}
    puts $f "$delay\_slack_ns=$slack"
}
set port [get_ports M08_FAN_PWM]
if {[get_property PACKAGE_PIN $port] ne "A12" || [get_property IOSTANDARD $port] ne "LVCMOS33"} {
    close $f;error "fan pin mismatch"
}
set fn [get_nets -segments -of_objects $port]
set buf {}
foreach pin [get_pins -of_objects $fn -filter {DIRECTION == OUT}] {
    set cell [get_cells -of_objects $pin]
    if {[get_property REF_NAME $cell] eq "OBUF"} {lappend buf $cell}
}
if {[llength $buf]!=1} {close $f;error "unique fan OBUF not established"}
set ground 0
foreach pin [get_pins -of_objects [get_nets -segments -of_objects [get_pins -of_objects $buf -filter {DIRECTION == IN}]] -filter {DIRECTION == OUT}] {
    if {[get_property REF_NAME [get_cells -of_objects $pin]] eq "GND"} {incr ground}
}
if {$ground!=1} {close $f;error "fan GND driver not established"}
puts $f "fan=GND_OBUF_A12"
puts $f "physical_release=NO"
puts $f "arm_enabled=NO"
close $f
# The bitstream contains the active RTL but the accepted diagnostic firmware
# denies all ARM requests; it is not a standalone safe/authorized image.
# No override of bitstream properties, DRC checks or configuration settings.
write_bitstream $bit
puts "M085_OFFLINE_DIAGNOSTIC_BITSTREAM_EXPORTED"
