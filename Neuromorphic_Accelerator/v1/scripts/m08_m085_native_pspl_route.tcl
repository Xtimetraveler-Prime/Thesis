# Active direct topology ROUTE ONLY. Never generate programming artifacts.
if {[llength $argv] != 2} {error "usage: <evidence root> <source snapshot>"}
if {![string match "2025.2*" [version -short]]} {error "Vivado 2025.2 required"}
set out [file normalize [lindex $argv 0]]
set snap [file normalize [lindex $argv 1]]
if {![file isdirectory $snap] || [file exists [file join $out project]]} {error "fresh native review required"}
set_param general.maxThreads 2
create_project m085_native_route [file join $out project] -part xck26-sfvc784-2LV-c
set board [get_board_parts -quiet xilinx.com:kv260_som:part0:1.4]
if {[llength $board]!=1} {error "exact board preset 1.4 required"}
set_property BOARD_PART $board [current_project]
foreach p [glob -directory $snap -types f *.v *.sv] {add_files -norecurse $p}
update_compile_order -fileset sources_1
create_bd_design m085_native_route
proc pin {name} {
    set p [get_bd_pins -quiet $name]
    if {[llength $p]!=1} {error "missing/ambiguous pin $name"}
    return $p
}
proc intf {name} {
    set p [get_bd_intf_pins -quiet $name]
    if {[llength $p]!=1} {error "missing/ambiguous interface $name"}
    return $p
}
set ps [create_bd_cell -type ip -vlnv xilinx.com:ip:zynq_ultra_ps_e:3.5 ps]
apply_bd_automation -rule xilinx.com:bd_rule:zynq_ultra_ps_e -config {apply_board_preset "1"} $ps
# v6 reviewed proposal, with ONE new physical reset output for observation.
set_property -dict [list CONFIG.PSU__USE__M_AXI_GP0 1 CONFIG.PSU__MAXIGP0__DATA_WIDTH 128 \
    CONFIG.PSU__USE__M_AXI_GP1 0 CONFIG.PSU__USE__M_AXI_GP2 0 \
    CONFIG.PSU__USE__S_AXI_GP0 0 CONFIG.PSU__USE__S_AXI_GP1 0 CONFIG.PSU__USE__S_AXI_GP2 1 \
    CONFIG.PSU__USE__S_AXI_GP3 0 CONFIG.PSU__USE__S_AXI_GP4 0 CONFIG.PSU__USE__S_AXI_GP5 0 CONFIG.PSU__USE__S_AXI_GP6 0 \
    CONFIG.PSU__SAXIGP2__DATA_WIDTH 128 CONFIG.PSU__FPGA_PL0_ENABLE 1 \
    CONFIG.PSU__USE__FABRIC__RST 1 CONFIG.PSU__NUM_FABRIC_RESETS 1 \
    CONFIG.PSU__CRL_APB__PL0_REF_CTRL__FREQMHZ 100 \
    CONFIG.PSU__TTC0__WAVEOUT__ENABLE 1 CONFIG.PSU__TTC0__WAVEOUT__IO EMIO] $ps
create_bd_cell -type module -reference m08_m085_native_pspl_route_top accel
create_bd_cell -type module -reference m08_d3c_fabric_por fabric_por
create_bd_cell -type module -reference m08_m085_ps_reset_observe reset_observer
set hpm [intf ps/M_AXI_HPM0_FPD]
set hp [intf ps/S_AXI_HP0_FPD]
set ctrl [intf accel/S_AXI]
set ddr [intf accel/M_AXI]
set report [open [file join $out interface_properties.txt] {WRONLY CREAT EXCL}]
foreach i [list $hpm $hp $ctrl $ddr] {
    puts $report "INTERFACE $i"
    foreach prop [lsort [list_property $i]] {puts $report "$prop=[get_property $prop $i]"}
}
close $report
# Direct links; no transformation of addresses, ID or USER.
connect_bd_intf_net $hpm $ctrl
connect_bd_intf_net $ddr $hp
set clk [pin ps/pl_clk0]
connect_bd_net $clk [pin ps/maxihpm0_fpd_aclk] [pin ps/saxihp0_fpd_aclk] \
    [pin accel/clk] [pin fabric_por/clk] [pin reset_observer/clk]
connect_bd_net [pin fabric_por/aresetn] [pin accel/retention_resetn] [pin reset_observer/retention_resetn]
connect_bd_net [pin ps/pl_resetn0] [pin reset_observer/ps_resetn]
connect_bd_net [pin reset_observer/operational_resetn] [pin accel/operational_ok]
# No trust/ACK external ports. Fan PWM follows prior physical pin assignment.
set fan [create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 fan_slice]
set_property -dict [list CONFIG.DIN_WIDTH 3 CONFIG.DIN_FROM 2 CONFIG.DIN_TO 2] $fan
set fp [create_bd_port -dir O M08_FAN_PWM]
connect_bd_net [pin ps/emio_ttc0_wave_o] [pin fan_slice/Din]
connect_bd_net [pin fan_slice/Dout] $fp
set xdc [file join $out fan.xdc]
set f [open $xdc {WRONLY CREAT EXCL}]
puts $f {set_property PACKAGE_PIN A12 [get_ports {M08_FAN_PWM}]}
puts $f {set_property IOSTANDARD LVCMOS33 [get_ports {M08_FAN_PWM}]}
puts $f {set_property SLEW SLOW [get_ports {M08_FAN_PWM}]}
puts $f {set_property DRIVE 4 [get_ports {M08_FAN_PWM}]}
close $f
add_files -fileset constrs_1 -norecurse $xdc
# One combined window with full address decode inside the endpoint.
set seg [get_bd_addr_segs -quiet -of_objects $ctrl]
set pspace [get_bd_addr_spaces -quiet -of_objects $hpm]
set dspace [get_bd_addr_spaces -quiet -of_objects $ddr]
set low [get_bd_addr_segs -quiet ps/SAXIGP2/HP0_DDR_LOW]
foreach x [list $seg $pspace $dspace $low] {if {[llength $x]!=1} {error "ambiguous address map: $x"}}
assign_bd_address -offset 0xA4000000 -range 0x2000 -target_address_space $pspace $seg
assign_bd_address -offset 0x00000000 -range 0x80000000 -target_address_space $dspace $low
# Persist prevalidation topology even if validation fails.
save_bd_design
if {[catch {write_bd_tcl -force [file join $out prevalidation_bd.tcl]} preexport]} {
    puts "Prevalidation Tcl export unavailable: $preexport"
}
set validation_rc [catch {validate_bd_design -force} validation_msg validation_opts]
# Check actual endpoint properties after validation; reject inferred conversion.
set f [open [file join $out validated_interfaces.txt] {WRONLY CREAT EXCL}]
foreach i [list $hpm $hp $ctrl $ddr] {
    puts $f "INTERFACE $i"
    foreach prop [lsort [list_property $i]] {puts $f "$prop=[get_property $prop $i]"}
}
foreach n [get_bd_intf_nets] {puts $f "NET $n [get_bd_intf_pins -of_objects $n]"}
foreach n [get_bd_nets] {puts $f "NET $n [get_bd_pins -of_objects $n]"}
puts $f "VALIDATION_RC=$validation_rc"
puts $f "VALIDATION_MSG=$validation_msg"
foreach p [list $clk [pin accel/clk] [pin accel/retention_resetn] [pin accel/operational_ok]] {
    puts $f "PIN $p"
    foreach prop [lsort [list_property $p]] {puts $f "$prop=[get_property $prop $p]"}
}
close $f
if {$validation_rc} {return -options $validation_opts $validation_msg}
foreach pair [list [list $hpm $ctrl 40 16] [list $ddr $hp 49 6]] {
    lassign $pair a b addr id
    foreach i [list $a $b] {
        foreach {prop expect} [list CONFIG.DATA_WIDTH 128 CONFIG.ADDR_WIDTH $addr CONFIG.ID_WIDTH $id] {
            if {[get_property $prop $i] ne $expect} {error "native width mismatch $i $prop expected $expect"}
        }
        if {[get_property CONFIG.PROTOCOL $i] ne "AXI4"} {error "native protocol mismatch $i"}
    }
    set net [get_bd_intf_nets -of_objects $a]
    if {[llength $net]!=1 || $net ne [get_bd_intf_nets -of_objects $b] ||
        [llength [get_bd_intf_pins -of_objects $net]]!=2} {error "not direct link $a $b"}
}
foreach pair [list [list $hpm 16] [list $ctrl 16] [list $ddr 1] [list $hp 1]] {
    lassign $pair i width
    foreach prop {CONFIG.AWUSER_WIDTH CONFIG.ARUSER_WIDTH} {
        if {[get_property $prop $i] ne $width} {error "native USER mismatch $i $prop"}
    }
    if {[get_property CONFIG.FREQ_HZ $i] ne "99999001"} {error "native clock metadata mismatch $i"}
}
if {[get_property CONFIG.FREQ_HZ $clk] ne "99999001" ||
    [get_property CONFIG.FREQ_HZ [pin accel/clk]] ne "99999001"} {error "native PL0 frequency mismatch"}
# Verify inference did not associate the operational input with the AXI reset.
set assoc_reset [get_property CONFIG.ASSOCIATED_RESET [pin accel/clk]]
set assoc_bus [lsort [split [get_property CONFIG.ASSOCIATED_BUSIF [pin accel/clk]] ":"]]
if {$assoc_reset ne "retention_resetn" || $assoc_bus ne {M_AXI S_AXI}} {
    error "accelerator clock metadata mismatch: reset=$assoc_reset bus=$assoc_bus"
}
foreach n {accel/clk fabric_por/clk reset_observer/clk ps/maxihpm0_fpd_aclk ps/saxihp0_fpd_aclk} {
    if {[get_bd_nets -of_objects [pin $n]] ne [get_bd_nets -of_objects $clk]} {error "clock mismatch $n"}
}
foreach pair {{fabric_por/aresetn accel/retention_resetn} {fabric_por/aresetn reset_observer/retention_resetn} {ps/pl_resetn0 reset_observer/ps_resetn} {reset_observer/operational_resetn accel/operational_ok}} {
    lassign $pair a b
    set an [get_bd_nets -of_objects [pin $a]]
    if {[llength $an]!=1 || $an ne [get_bd_nets -of_objects [pin $b]]} {error "reset net mismatch $a $b"}
}
if {[get_bd_nets -of_objects [pin accel/retention_resetn]] eq [get_bd_nets -of_objects [pin ps/pl_resetn0]] ||
    [get_bd_nets -of_objects [pin accel/retention_resetn]] eq [get_bd_nets -of_objects [pin accel/operational_ok]]} {error "operational reset reached retained transport"}
if {[llength [get_bd_intf_nets]]!=2} {error "unexpected additional AXI route"}
save_bd_design
write_bd_tcl -force [file join $out realized_bd.tcl]
set bd [get_files -quiet *m085_native_route.bd]
if {[llength $bd]!=1} {error "unique BD required"}
generate_target all $bd
set wrap [make_wrapper -files $bd -top]
if {[llength $wrap]!=1} {error "unique generated wrapper required"}
file copy [lindex $wrap 0] [file join $out generated_wrapper.v]
add_files -norecurse $wrap
set_property top [file rootname [file tail [lindex $wrap 0]]] [current_fileset]
update_compile_order -fileset sources_1
# No XSA from this enabled diagnostic, no bitstream. Retain hierarchy for
# real route evidence; no artificial external authorization inputs.
set top [get_property top [current_fileset]]
set_property STEPS.SYNTH_DESIGN.ARGS.FLATTEN_HIERARCHY none [get_runs synth_1]
launch_runs synth_1 -jobs 1
wait_on_run synth_1
if {![string match "*Complete!*" [get_property STATUS [get_runs synth_1]]]} {error "native synthesis incomplete"}
open_run synth_1
proc check_active {path} {
    set f [open $path {WRONLY CREAT EXCL}]
    foreach required {m08_m085_secure_authority m08_m085_normal_control_bridge m08_m085_hpm_control_candidate m08_m085_axi128_local_capture_engine m08_m085_axi_retained_observer m08_m085_staged_page_admission m08_m085_staged_admission_bank_bridge m08_host_staged_page_bank m08_paged_m06_lif_engine m08_m085_ps_reset_observe} {
        set found {}
        foreach c [get_cells -hierarchical -filter {IS_PRIMITIVE == 0}] {
            set ref [get_property REF_NAME $c]
            set orig [get_property -quiet ORIG_REF_NAME $c]
            if {[string match ${required}* $ref] || [string match ${required}* $orig]} {lappend found $c}
        }
        set count 0
        foreach c $found {
            set pattern "[get_property NAME $c]/*"
            incr count [llength [get_cells -hierarchical -filter "NAME =~ $pattern && IS_PRIMITIVE == 1 && REF_NAME =~ FD*"]]
        }
        puts $f "$required registers=$count"
        if {$count==0} {close $f;error "missing/pruned active hierarchy $required"}
    }
    close $f
}
check_active [file join $out synth_active.txt]
report_utilization -hierarchical -file [file join $out synth_utilization.rpt]
close_design
launch_runs impl_1 -to_step route_design -jobs 1
set wait_rc [catch {wait_on_run impl_1} wait_msg]
set impl [get_runs impl_1]
set run_dir [get_property DIRECTORY $impl]
set dcp [file join $run_dir ${top}_routed.dcp]
set logfile [file join $run_dir runme.log]
set f [open [file join $out impl_status.txt] {WRONLY CREAT EXCL}]
puts $f "wait_rc=$wait_rc"
puts $f "wait_msg=$wait_msg"
puts $f "status=[get_property STATUS $impl]"
puts $f "progress=[get_property PROGRESS $impl]"
puts $f "routed_checkpoint_exists=[file isfile $dcp]"
close $f
if {![file isfile $dcp] || ![file isfile $logfile]} {error "native route checkpoint/log absent"}
set f [open $logfile r]
set runtext [read $f]
close $f
if {[string first "route_design completed successfully" $runtext]<0} {error "native route not completed"}
close_project
open_checkpoint $dcp
check_active [file join $out route_active.txt]
report_drc -file [file join $out route_drc.rpt]
report_timing_summary -max_paths 20 -report_unconstrained -file [file join $out route_timing.rpt]
report_utilization -hierarchical -file [file join $out route_utilization.rpt]
report_clocks -file [file join $out route_clocks.rpt]
report_route_status -file [file join $out route_status.rpt]
report_methodology -file [file join $out route_methodology.rpt]
report_clock_interaction -file [file join $out clock_interaction.rpt]
report_cdc -file [file join $out route_cdc.rpt]
report_io -file [file join $out route_io.rpt]
if {[get_property PACKAGE_PIN [get_ports M08_FAN_PWM]] ne "A12" ||
    [get_property IOSTANDARD [get_ports M08_FAN_PWM]] ne "LVCMOS33"} {error "fan constraint missing"}
set clk [get_clocks -quiet clk_pl_0]
if {[llength $clk]!=1 || abs([get_property PERIOD $clk]-10.0)>0.001} {error "missing nominal 100MHz PL0 clock"}
set regs [all_registers -clock $clk]
if {[llength $regs]==0} {error "no PL0 registers"}
foreach delay {max min} {
    set p [get_timing_paths -from $regs -to $regs -delay_type $delay -max_paths 1]
    set g [get_timing_paths -delay_type $delay -max_paths 1]
    if {[llength $p]!=1 || [llength $g]!=1} {error "missing $delay timing path"}
    set local_$delay [get_property SLACK $p]
    set global_$delay [get_property SLACK $g]
    report_timing -from $regs -to $regs -delay_type $delay -max_paths 30 -file [file join $out register_$delay.rpt]
    report_timing -delay_type $delay -max_paths 30 -file [file join $out global_$delay.rpt]
}
set f [open [file join $out native_route_result.txt] {WRONLY CREAT EXCL}]
puts $f "status=OFFLINE_DIRECT_ACTIVE_ROUTE_ONLY"
puts $f "pl0_period_ns=[get_property PERIOD $clk]"
puts $f "register_setup_slack_ns=$local_max"
puts $f "register_hold_slack_ns=$local_min"
puts $f "global_setup_slack_ns=$global_max"
puts $f "global_hold_slack_ns=$global_min"
puts $f "register_timing_nonnegative=[expr {$local_max>=0 && $local_min>=0}]"
puts $f "global_timing_nonnegative=[expr {$global_max>=0 && $global_min>=0}]"
puts $f "authority=DOCUMENTED_APU_MID_HYPOTHESIS_NOT_PHYSICAL_ATTESTATION"
puts $f "physical_release=NO"
puts $f "bitstream=NOT_CREATED"
close $f
puts "M085_NATIVE_DIRECT_ROUTE_DIAGNOSTIC_COMPLETE_NO_BITSTREAM"
