# Offline single-process v6 route restart. No project launcher or RTL changes.
if {[llength $argv] != 2} {error "usage: lowmem_resume.tcl <fresh evidence> <threads>"}
if {![string match "2025.2*" [version -short]]} {error "requires Vivado 2025.2"}
set evidence [file normalize [lindex $argv 0]]
set threads [lindex $argv 1]
if {$threads ni {1 2}} {error "only one or two threads permitted"}
set root [file normalize [file join $::env(HOME) Thesis_Evidence M08]]
if {[file dirname $evidence] ne $root ||
    ![regexp {^m08_m085_v6_lowmem_[A-Za-z0-9_]+$} [file tail $evidence]]} {error "invalid evidence directory"}
set checkpoint [file join $evidence input_physopt.dcp]
set reports [file join $evidence reports]
if {![file isfile $checkpoint] || [file size $checkpoint]!=8405066 ||
    ![file isdirectory $reports] || [llength [glob -nocomplain -directory $reports *]]!=0} {
    error "missing pinned checkpoint copy or nonfresh reports"
}
set_param general.maxThreads $threads
if {[get_param general.maxThreads]!=$threads} {error "thread cap rejected"}
puts "M085_V6_LOWMEM_THREADS=[get_param general.maxThreads]"
open_checkpoint $checkpoint
if {[get_property PART [current_design]] ne "xck26-sfvc784-2LV-c" ||
    [get_property NAME [current_design]] ne "m08_m085_staged_admission_integrated_v6_bd_wrapper"} {
    error "wrong checkpoint design or part"
}
set clk [get_clocks -quiet clk_pl_0]
set virtual_clk [get_clocks -quiet M085_SYMBOLIC_100]
if {[llength $clk]!=1 || abs([get_property PERIOD $clk]-10.0)>0.0001 ||
    [llength $virtual_clk]!=1 || abs([get_property PERIOD $virtual_clk]-10.0)>0.0001} {
    error "original clock constraints missing"
}
proc check_retention {path} {
    set f [open $path {WRONLY CREAT EXCL}]
    foreach required {m08_paged_m06_lif_engine m08_host_staged_page_bank m08_m085_axi128_local_capture_engine m08_m085_axi_retained_observer m08_m085_staged_admission_bank_bridge m08_m085_staged_page_admission} {
        set found {}
        foreach c [get_cells -hierarchical -filter {IS_PRIMITIVE == 0}] {
            set ref [get_property REF_NAME $c]
            set orig [get_property -quiet ORIG_REF_NAME $c]
            if {[string match ${required}* $ref] || [string match ${required}* $orig]} {lappend found $c}
        }
        if {[llength $found] < 1} {close $f; error "Missing enabled hierarchy: $required"}
        set count 0
        foreach c $found {
            set pattern "[get_property NAME $c]/*"
            incr count [llength [get_cells -hierarchical -filter "NAME =~ $pattern && IS_PRIMITIVE == 1 && REF_NAME =~ FD*"]]
        }
        puts $f "$required registers=$count"
        if {$count == 0} {close $f; error "Pruned enabled hierarchy: $required"}
    }
    close $f
}
check_retention [file join $reports 25_input_physopt_retention.txt]
# Same default route_design command as the interrupted project run.
# Preserve the result immediately, before expensive diagnostic reports.
route_design
write_checkpoint [file join $reports 36_fixed_integrated_ROUTE_ONLY.dcp]
puts "M085_V6_LOWMEM_ROUTED_CHECKPOINT_SAVED"
report_drc -file [file join $reports 30_route_drc.rpt]
report_timing_summary -max_paths 20 -report_unconstrained -file [file join $reports 31_route_timing.rpt]
report_utilization -hierarchical -file [file join $reports 32_route_utilization.rpt]
report_clocks -file [file join $reports 33_route_clocks.rpt]
report_route_status -file [file join $reports 34_route_status.rpt]
report_methodology -file [file join $reports 35_route_methodology.rpt]
report_clock_interaction -file [file join $reports 37_clock_interaction.rpt]
report_cdc -file [file join $reports 38_cdc.rpt]
if {[get_property PACKAGE_PIN [get_ports M08_FAN_PWM]] ne "A12" ||
    [get_property IOSTANDARD [get_ports M08_FAN_PWM]] ne "LVCMOS33"} {error "Fan output constraint missing"}
check_retention [file join $reports 29_route_retention.txt]
# Capture real register-to-register slacks separately from symbolic I/O.
set clk [get_clocks -quiet clk_pl_0]
if {[llength $clk] != 1 || abs([get_property PERIOD $clk]-10.0)>0.0001} {error "Missing 100 MHz PL0 timing clock"}
set regs [all_registers -clock $clk]
if {[llength $regs] == 0} {error "No retained registers"}
foreach delay {max min} {
    set paths [get_timing_paths -from $regs -to $regs -delay_type $delay -max_paths 1]
    if {[llength $paths] != 1} {error "Missing $delay register timing path"}
    set val [get_property SLACK [lindex $paths 0]]
    if {![string is double -strict $val]} {error "Unparseable $delay slack"}
    set slack_$delay $val
    report_timing -from $regs -to $regs -delay_type $delay -max_paths 30 -file [file join $reports 39_register_$delay.rpt]
    set all_paths [get_timing_paths -delay_type $delay -max_paths 1]
    if {[llength $all_paths] != 1} {error "Missing global $delay timing path"}
    set global_$delay [get_property SLACK [lindex $all_paths 0]]
    report_timing -delay_type $delay -max_paths 30 -file [file join $reports 39_global_$delay.rpt]
}
set f [open [file join $reports 40_native_result.txt] {WRONLY CREAT EXCL}]
puts $f {schema=m08-m085-staged-admission-v6-lowmem-resume-v1}
puts $f {status=OFFLINE_ENABLED_ROUTE_DIAGNOSTIC_NOT_PHYSICAL_SIGNOFF}
puts $f {implementation_mode=SINGLE_PROCESS_FROM_OWNER_PHYSOPT_DCP}
puts $f "max_threads=[get_param general.maxThreads]"
puts $f {target_part=xck26-sfvc784-2LV-c}
puts $f "vivado_version=[version -short]"
puts $f {snapshot_architecture=REGISTERED_WORD_WRITE_PIPELINE}
puts $f {transport_payload_architecture=LOCAL_IDLE_WRITE_CAPTURE_SINGLE_QUALIFIED_READ_BUFFER}
puts $f {admission_architecture=LOCAL_METADATA_CAPTURE_STATIC_VALIDATE_LIVE_LAUNCH}
puts $f {enable_retained_source=1}
puts $f {pool_bus_base=0x7fef0000_CPU_ONLY_OBSERVED}
puts $f {authority=SYMBOLIC_EXTERNAL_NOT_AUTHORITY}
puts $f "register_setup_slack_ns=$slack_max"
puts $f "register_hold_slack_ns=$slack_min"
puts $f "global_setup_slack_ns=$global_max"
puts $f "global_hold_slack_ns=$global_min"
puts $f "register_timing_nonnegative=[expr {$slack_max>=0 && $slack_min>=0}]"
puts $f "global_timing_nonnegative=[expr {$global_max>=0 && $global_min>=0}]"
puts $f {symbolic_io_timing=ASSUMPTION_NOT_BOARD_CONSTRAINT}
puts $f {resource_scope=ENABLED_NEURAL_TRANSPORT_DIAGNOSTIC_UNUSED_OUTPUTS_MAY_PRUNE}
puts $f {physical_programming_authorized=NO}
puts $f {physical_ddr_authorized=NO}
puts $f {bitstream=NOT_CREATED}
close $f
# Preserve reports even when timing or DRC is bad. This is a diagnostic
# route, not an image; no suppression, waiver, or programming operation.
puts "M085_V6_LOWMEM_ROUTE_REPORTS_COMPLETE_NO_BITSTREAM_NO_BOARD"
