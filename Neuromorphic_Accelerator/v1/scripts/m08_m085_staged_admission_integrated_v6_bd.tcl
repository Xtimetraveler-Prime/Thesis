# Enabled integrated PS/PL route-only diagnostic. SYMBOLIC authority ports, no bitstream or physical release.
if {[llength $argv] != 1} {
    error "usage: m08_m085_staged_admission_integrated_v6_bd.tcl <NEW_EMPTY_m08_m085_staged_admission_integrated_v6_*_dir>"
}
if {![string match "2025.2*" [version -short]]} {
    error "M08.5 PS/PL quarantine requires exact Vivado 2025.2"
}
set evidence [file normalize [lindex $argv 0]]
set base [file normalize [file join $::env(HOME) Thesis_Evidence M08]]
if {[file dirname $evidence] ne $base ||
    ![regexp {^m08_m085_staged_admission_integrated_v6_[A-Za-z0-9_]+$} [file tail $evidence]] ||
    ![file isdirectory $evidence] || [file type $evidence] ne "directory"} {
    error "M08.5 PS/PL only accepts a NEW named directory in ~/Thesis_Evidence/M08"
}
# stdout/stderr are created by the owner runner's shell redirections
# before Vivado enters this Tcl script. The Tcl preflight must agree with
# that exact four-file startup contract. No ledger, result, previous project,
# directory, symlink or other file may preexist.
set allowed_precreated {00_vivado.log 01_vivado.jou 04_stdout.txt 05_stderr.txt}
foreach entry [glob -nocomplain -directory $evidence * .*] {
    set leaf [file tail $entry]
    if {$leaf in {. ..}} {continue}
    if {$leaf ni $allowed_precreated ||
        [file type $entry] ne "file" || ![file isfile $entry]} {
        error "Evidence directory not fresh or unexpected content: $leaf"
    }
}
set part xck26-sfvc784-2LV-c
set rtl_root [file normalize [file join [file dirname [info script]] .. rtl]]
set m08_root [file join $rtl_root m08]
set project_dir [file join $evidence project]
set reports [file join $evidence reports]
file mkdir $reports
create_project m08_m085_staged_admission_integrated_v6_bd $project_dir -part $part

# Pin actual source files by copying their exact original bytes into a
# private, exclusive read-only input snapshot. Do not pull from accepted
# bitstream workspaces; no numerical oracle outputs are injected in RTL.
set source_names {
    m08_host_staged_page_bank.sv
    m08_paged_m06_lif_engine.v
    m08_m085_staged_page_admission.v
    m08_m085_axi128_local_capture_engine.v
    m08_m085_axi_retained_observer.v
    m08_m085_staged_admission_page_candidate.v
    m08_m085_staged_admission_bank_bridge.v
    m08_m085_staged_admission_neural_shell.v
    m08_m085_kernel_dma_lease_fence.v
    m08_m085_trusted_control_abi.v
    m08_m085_work_command_sequencer.v
    m08_m085_retained_axil_control.v
    m08_m085_staged_admission_managed_candidate.v
    m08_m085_staged_admission_pspl_route_top.v
}
set source_dir [file join $evidence source_snapshot]
file mkdir $source_dir
foreach leaf $source_names {
    set original [file join $m08_root $leaf]
    if {![file isfile $original] || [file type $original] ne "file" ||
        [file size $original] < 100} {
        error "Required first-party M08.5 source is missing or malformed: $leaf"
    }
    set snap [file join $source_dir $leaf]
    file copy $original $snap
    add_files -fileset sources_1 -norecurse $snap
}
set por_src [file join $rtl_root m08_d3c_fabric_por.v]
if {![file isfile $por_src]} {error "Missing first-party fabric POR source"}
file copy $por_src [file join $source_dir m08_d3c_fabric_por.v]
add_files -fileset sources_1 -norecurse [file join $source_dir m08_d3c_fabric_por.v]
update_compile_order -fileset sources_1
set boards [get_board_parts -quiet xilinx.com:kv260_som:part0:*]
if {[llength $boards] == 0} {
    error "Exact KV260 SOM Vivado board preset not installed"
}
set_property BOARD_PART [lindex [lsort -dictionary $boards] end] [current_project]
foreach vlnv {
    xilinx.com:ip:zynq_ultra_ps_e:3.5
    xilinx.com:ip:smartconnect:1.0
    xilinx.com:ip:xlslice:1.0
} {
    if {[llength [get_ipdefs -all -quiet $vlnv]] != 1} {
        error "Missing or ambiguous required vendor IP: $vlnv"
    }
}
create_bd_design m08_m085_staged_admission_integrated_v6_bd
set ps [create_bd_cell -type ip -vlnv xilinx.com:ip:zynq_ultra_ps_e:3.5 ps]
apply_bd_automation -rule xilinx.com:bd_rule:zynq_ultra_ps_e \
    -config {apply_board_preset "1"} $ps
# This IS A PROPOSED NEW PS configuration, not live boot-verified AFI.
set_property -dict [list \
    CONFIG.PSU__USE__M_AXI_GP0 {1} \
    CONFIG.PSU__MAXIGP0__DATA_WIDTH {128} \
    CONFIG.PSU__USE__M_AXI_GP1 {0} \
    CONFIG.PSU__USE__M_AXI_GP2 {0} \
    CONFIG.PSU__USE__S_AXI_GP2 {1} \
    CONFIG.PSU__SAXIGP2__DATA_WIDTH {128} \
    CONFIG.PSU__FPGA_PL0_ENABLE {1} \
    CONFIG.PSU__USE__FABRIC__RST {0} \
    CONFIG.PSU__CRL_APB__PL0_REF_CTRL__FREQMHZ {100} \
    CONFIG.PSU__TTC0__WAVEOUT__ENABLE {1} \
    CONFIG.PSU__TTC0__WAVEOUT__IO EMIO] $ps
# No inferred alternate PS master or HP port is accepted.
proc exactly_one_pin {name} {
    set pin [get_bd_pins -quiet $name]
    if {[llength $pin] != 1} {error "Required unique BD pin missing: $name"}
    return $pin
}
proc exactly_one_intf {name} {
    set pin [get_bd_intf_pins -quiet $name]
    if {[llength $pin] != 1} {error "Required unique BD interface missing: $name"}
    return $pin
}
set hpm0 [exactly_one_intf ps/M_AXI_HPM0_FPD]
set hp0 [exactly_one_intf ps/S_AXI_HP0_FPD]
set hpm_width [get_property CONFIG.DATA_WIDTH $hpm0]
set hp_width [get_property CONFIG.DATA_WIDTH $hp0]
if {$hpm_width ne "128" || $hp_width ne "128"} {
    error "PS HPM0/HP0 width mismatch hpm=$hpm_width hp=$hp_width"
}
foreach prop {
    CONFIG.PSU__USE__M_AXI_GP1
    CONFIG.PSU__USE__M_AXI_GP2
} {
    if {[string trim [get_property $prop $ps]] ne "0"} {
        error "Unreviewed PS HPM path was enabled: $prop"
    }
}
foreach name {ps/M_AXI_HPM1_FPD ps/M_AXI_HPM0_LPD} {
    if {[llength [get_bd_intf_pins -quiet $name]] != 0} {
        error "Unexpected alternate PS HPM master: $name"
    }
}
set plclk [exactly_one_pin ps/pl_clk0]
set measured_clock [get_property CONFIG.FREQ_HZ $plclk]
if {![string is wideinteger -strict $measured_clock] ||
    [expr {abs(($measured_clock+0)-100000000)}] > 1000} {
    error "Nominal PS PL0 100 MHz clock missing: $measured_clock"
}
# Explicitly annotated 32-bit AXI4-Lite and 128-bit AXI4 pins are required.
# Failure to infer either interface is a DESIGN BLOCKER, never fallback to
# loose signal wires or a quiet JTAG path.
set dut [create_bd_cell -type module \
    -reference m08_m085_staged_admission_pspl_route_top accel]
# No Vivado module-reference parameter override/readback. The exact
# source snapshot has an unparameterized top and fixed child literals.
set fixed_source [file join $source_dir m08_m085_staged_admission_pspl_route_top.v]
set f [open $fixed_source r]
set fixed_text [read $f]
close $f
foreach literal [list "module m08_m085_staged_admission_pspl_route_top (" ".ENABLE_RETAINED_SOURCE(1)" ".POOL_BUS_BASE(64'h000000007fef0000)"] {
    if {[string first $literal $fixed_text] < 0} {error "Missing fixed source literal: $literal"}
}
if {[string first "module m08_m085_staged_admission_pspl_route_top #(" $fixed_text] >= 0} {
    error "Diagnostic top must not expose module-reference generics"
}
set observed_base {0x7fef0000}
puts "M085_STAGED_ADMISSION_INTEGRATED_V6_SOURCE_LITERAL_ENABLE=1 BASE=$observed_base (not live PS route proof)"
set dut_control [exactly_one_intf accel/S_AXI]
set dut_ddr [exactly_one_intf accel/M_AXI]
if {[get_property CONFIG.DATA_WIDTH $dut_control] ne "32" ||
    [get_property CONFIG.DATA_WIDTH $dut_ddr] ne "128"} {
    error "M08.5 inferred control/data width mismatch"
}
if {[get_property CONFIG.PROTOCOL $dut_control] ni {AXI4LITE AXI4Lite}} {
    error "M08.5 inferred control protocol is not AXI4-Lite"
}
# Explicit 128-bit HPM0 to 32-bit AXI4-Lite SmartConnect conversion.
set control_sc [create_bd_cell -type ip \
    -vlnv xilinx.com:ip:smartconnect:1.0 control_sc]
set hp0_sc [create_bd_cell -type ip \
    -vlnv xilinx.com:ip:smartconnect:1.0 hp0_sc]
foreach sc [list $control_sc $hp0_sc] {
    set_property -dict [list CONFIG.NUM_SI {1} CONFIG.NUM_MI {1}] $sc
}
connect_bd_intf_net $hpm0 [exactly_one_intf control_sc/S00_AXI]
connect_bd_intf_net [exactly_one_intf control_sc/M00_AXI] $dut_control
connect_bd_intf_net $dut_ddr [exactly_one_intf hp0_sc/S00_AXI]
connect_bd_intf_net [exactly_one_intf hp0_sc/M00_AXI] $hp0

# Unlike the original M08.4 JTAG design, the PS PL0 clock and HPM0/HP0
# ports are a proposed dependency. POR is intentionally independent of
# PS pl_resetn0 (it is NOT a physical interconnect drain/reset proof).
set por [create_bd_cell -type module \
    -reference m08_d3c_fabric_por fabric_por]
connect_bd_net $plclk \
    [exactly_one_pin accel/clk] \
    [exactly_one_pin fabric_por/clk] \
    [exactly_one_pin control_sc/aclk] \
    [exactly_one_pin hp0_sc/aclk] \
    [exactly_one_pin ps/maxihpm0_fpd_aclk] \
    [exactly_one_pin ps/saxihp0_fpd_aclk]
set por_reset [exactly_one_pin fabric_por/aresetn]
connect_bd_net $por_reset \
    [exactly_one_pin accel/retention_resetn] \
    [exactly_one_pin control_sc/aresetn] \
    [exactly_one_pin hp0_sc/aresetn]

# Nondeployable symbolic input boundary. None of these ports is a physical
# authority or an actual board pin assignment. Keep the full data path
# reachable for implementation; no fake HIGH, no constant-zero pruning.
# POR resets the transport/SmartConnect only; operational reset is separate.
set symbolic_names {csr_trusted driver_bound_verified control_route_verified interconnect_drain_ack resetn}
foreach name $symbolic_names {
    if {$name eq "resetn"} {
        set port [create_bd_port -dir I -type rst symbolic_$name]
        set_property CONFIG.POLARITY ACTIVE_LOW $port
    } else {
        set port [create_bd_port -dir I symbolic_$name]
    }
    connect_bd_net $port [exactly_one_pin accel/$name]
}
# Expose only a compact observer summary, not hundreds of package pins.
# The existing control path reads neural results through DDR; these outputs
# prevent observer pruning for diagnostic timing without inventing authority.
foreach name {retained_busy retained_closed retained_fault source_observer_quiet source_observer_fault} {
    set port [create_bd_port -dir O symbolic_$name]
    connect_bd_net [exactly_one_pin accel/$name] $port
}
# The full 160-bit counter bus is not a board I/O; unused count bits may
# prune. This diagnostic is not the final instrumented resource result.
# TTC0 EMIO -> PL fan PWM output with the same constraints as the
# original validated K26 experiments. Routing is not cooling proof.
set fan_slice [create_bd_cell -type ip -vlnv xilinx.com:ip:xlslice:1.0 fan_slice]
set_property -dict [list \
    CONFIG.DIN_WIDTH 3 CONFIG.DIN_FROM 2 CONFIG.DIN_TO 2] $fan_slice
set fan_port [create_bd_port -dir O M08_FAN_PWM]
connect_bd_net [exactly_one_pin ps/emio_ttc0_wave_o] \
    [exactly_one_pin fan_slice/Din]
connect_bd_net [exactly_one_pin fan_slice/Dout] $fan_port

# Routing decoder maps; these are *ADDRESS REGIONS* not allocated Linux
# memory, physical DDR authorization, or proof of IOMMU/AFI boot settings.
set control_segs [get_bd_addr_segs -quiet -of_objects $dut_control]
set ps_spaces [get_bd_addr_spaces -quiet -of_objects $hpm0]
if {[llength $control_segs] != 1 || [llength $ps_spaces] != 1} {
    error "M08.5 missing exactly one AXI-Lite register segment or HPM0 space"
}
assign_bd_address -offset 0xA4000000 -range 0x00001000 \
    -target_address_space [lindex $ps_spaces 0] [lindex $control_segs 0]
set hp0_low [get_bd_addr_segs -quiet ps/SAXIGP2/HP0_DDR_LOW]
set pl_spaces [get_bd_addr_spaces -quiet -of_objects $dut_ddr]
if {[llength $hp0_low] != 1 || [llength $pl_spaces] != 1} {
    error "M08.5 missing exact HP0_DDR_LOW or actual accelerator AXI4 space"
}
assign_bd_address -offset 0x00000000 -range 0x80000000 \
    -target_address_space [lindex $pl_spaces 0] [lindex $hp0_low 0]
validate_bd_design -force
# Review actually realized clocks/routes/trust nets, not just source strings.
foreach name {
    accel/clk control_sc/aclk hp0_sc/aclk
    ps/maxihpm0_fpd_aclk ps/saxihp0_fpd_aclk
} {
    set n [get_bd_nets -quiet -of_objects [exactly_one_pin $name]]
    set clk_n [get_bd_nets -quiet -of_objects $plclk]
    if {[llength $n] != 1 || $n ne $clk_n} {
        error "Clock is not tied to nominal PL0: $name"
    }
}
foreach name {accel/retention_resetn control_sc/aresetn hp0_sc/aresetn} {
    set n [get_bd_nets -quiet -of_objects [exactly_one_pin $name]]
    set rn [get_bd_nets -quiet -of_objects $por_reset]
    if {[llength $n] != 1 || $n ne $rn} {
        error "Reset is not driven from the source-only POR: $name"
    }
}
foreach name $symbolic_names {
    set n [get_bd_nets -quiet -of_objects [exactly_one_pin accel/$name]]
    set pn [get_bd_nets -quiet -of_objects [get_bd_ports symbolic_$name]]
    if {[llength $n] != 1 || $n ne $pn} {
        error "Missing independent symbolic input: $name"
    }
    if {[llength [get_bd_pins -quiet -of_objects $n -filter {DIR == O}]] != 0} {
        error "Symbolic input has unexpected internal driver: $name"
    }
}
set xdc [file join $reports 10_fan_a12.xdc]
set f [open $xdc {WRONLY CREAT EXCL}]
puts $f {set_property PACKAGE_PIN A12 [get_ports {M08_FAN_PWM}]}
puts $f {set_property IOSTANDARD LVCMOS33 [get_ports {M08_FAN_PWM}]}
puts $f {set_property SLEW SLOW [get_ports {M08_FAN_PWM}]}
puts $f {set_property DRIVE 4 [get_ports {M08_FAN_PWM}]}
# Virtual timing-only interface assumption: authority signals synchronous
# to a hypothetical 100 MHz source. Not a CDC or physical I/O signoff.
puts $f {create_clock -name M085_SYMBOLIC_100 -period 10.000}
puts $f {set_input_delay -clock M085_SYMBOLIC_100 -max 2.000 [get_ports {symbolic_csr_trusted symbolic_driver_bound_verified symbolic_control_route_verified symbolic_interconnect_drain_ack symbolic_resetn}]}
puts $f {set_input_delay -clock M085_SYMBOLIC_100 -min 0.000 [get_ports {symbolic_csr_trusted symbolic_driver_bound_verified symbolic_control_route_verified symbolic_interconnect_drain_ack symbolic_resetn}]}
puts $f {set_output_delay -clock M085_SYMBOLIC_100 -max 2.000 [get_ports {symbolic_retained_busy symbolic_retained_closed symbolic_retained_fault symbolic_source_observer_quiet symbolic_source_observer_fault}]}
puts $f {set_output_delay -clock M085_SYMBOLIC_100 -min 0.000 [get_ports {symbolic_retained_busy symbolic_retained_closed symbolic_retained_fault symbolic_source_observer_quiet symbolic_source_observer_fault}]}
close $f
add_files -fileset constrs_1 -norecurse $xdc
save_bd_design
set bd_files [get_files -all -quiet *m08_m085_staged_admission_integrated_v6_bd.bd]
if {[llength $bd_files] != 1} {
    error "M08.5 cannot identify unique quarantined PSPL block diagram"
}
# Capture actual native BD topology with symbolic authority.
set report [file join $reports 20_fixed_integrated_bd_observation.txt]
set f [open $report {WRONLY CREAT EXCL}]
puts $f {schema=m08-m085-staged-admission-integrated-bd-v6}
puts $f {status=OFFLINE_ENABLED_SYMBOLIC_BD_NOT_DEPLOYABLE}
puts $f "configured_pool_bus_base=$observed_base"
puts $f {configuration_source=FIXED_VERILOG_CHILD_LITERAL_NOT_BD_GENERIC}
puts $f {target_part=xck26-sfvc784-2LV-c}
puts $f {vivado_version=2025.2}
puts $f {ps_master=ps/M_AXI_HPM0_FPD}
puts $f {ps_slave=ps/S_AXI_HP0_FPD}
puts $f {ps_hpm0_width=128}
puts $f {ps_hp0_width=128}
puts $f {pl_control_protocol=AXI4LITE}
puts $f {pl_control_width=32}
puts $f {pl_data_protocol=AXI4}
puts $f {pl_data_width=128}
puts $f {pl0_nominal_hz=100000000}
puts $f {mmio_map=0xA4000000/0x1000_SOURCE_ONLY}
puts $f {hp0_route_map=0x00000000/0x80000000_NOT_DMA_OWNERSHIP}
puts $f {csr_trusted=SYMBOLIC_EXTERNAL_NOT_AUTHORITY}
puts $f {driver_bound_verified=SYMBOLIC_EXTERNAL_NOT_AUTHORITY}
puts $f {control_route_verified=SYMBOLIC_EXTERNAL_NOT_AUTHORITY}
puts $f {interconnect_drain_ack=SYMBOLIC_EXTERNAL_NOT_AUTHORITY}
puts $f {native_synth=SEE_NATIVE_RESULT}
puts $f {native_route=SEE_NATIVE_RESULT}
puts $f {bitstream=FORBIDDEN}
puts $f {pool_bus_base=0x7fef0000_CPU_ONLY_OBSERVED}
puts $f {operational_reset=SYMBOLIC_EXTERNAL}
puts $f {retention_reset=POR_NOT_PHYSICAL_DRAIN_PROOF}
puts $f {linux_dma_driver=NOT_PRESENT}
puts $f {board_programming=NOT_PERFORMED}
close $f
# Capture realized BD and generated top before synthesis.
write_bd_tcl -force [file join $reports 11_realized_bd.tcl]
generate_target all $bd_files
set wrapper [make_wrapper -files $bd_files -top]
if {[llength $wrapper] != 1 || ![file isfile [lindex $wrapper 0]]} {
    error "Missing generated retained quarantine wrapper"
}
set wrapper_path [lindex $wrapper 0]
set wrapper_top [file rootname [file tail $wrapper_path]]
if {$wrapper_top ne "m08_m085_staged_admission_integrated_v6_bd_wrapper"} {
    error "Unexpected wrapper top: $wrapper_top"
}
file copy $wrapper_path [file join $reports 12_generated_wrapper.v]
add_files -norecurse $wrapper_path
set_property top $wrapper_top [current_fileset]
set_property STEPS.SYNTH_DESIGN.ARGS.FLATTEN_HIERARCHY none [get_runs synth_1]
update_compile_order -fileset sources_1
if {[get_property top [current_fileset]] ne $wrapper_top} {
    error "Top changed during compile order update"
}
launch_runs synth_1 -jobs 2
wait_on_run synth_1
if {![string match "*Complete!*" [get_property STATUS [get_runs synth_1]]]} {
    error "Retained quarantine native synth failed"
}
open_run synth_1
# Fail closed on a pruned neural or bounded AXI implementation. Require
# actual primitive registers in each named hierarchy at both checkpoints.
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
check_retention [file join $reports 25_synth_retention.txt]
report_utilization -hierarchical -file [file join $reports 26_synth_utilization.rpt]
close_design
launch_runs impl_1 -to_step route_design -jobs 2
set wait_code [catch {wait_on_run impl_1} wait_message]
set run [get_runs impl_1]
set run_status [get_property STATUS $run]
set run_progress [get_property PROGRESS $run]
set impl_dir [file join $project_dir m08_m085_staged_admission_integrated_v6_bd.runs impl_1]
set run_log [file join $impl_dir runme.log]
set routed [file join $impl_dir ${wrapper_top}_routed.dcp]
# Record scheduler status verbatim, including timing failures. STATUS is
# not a substitute for native route completion or actual timing data.
set f [open [file join $reports 27_impl_status.txt] {WRONLY CREAT EXCL}]
puts $f "wait_return_code=$wait_code"
puts $f "run_status=$run_status"
puts $f "run_progress=$run_progress"
puts $f "routed_checkpoint_exists=[file isfile $routed]"
close $f
puts "M085_IMPL_WAIT=$wait_code STATUS=$run_status PROGRESS=$run_progress"
if {$wait_code != 0} {puts "M085_IMPL_WAIT_MESSAGE=$wait_message"}
if {[file isfile $run_log]} {file copy $run_log [file join $reports 28_impl_runme.log]}
if {![file isfile $routed] || [file size $routed] == 0 || ![file isfile $run_log]} {
    error "No new routed checkpoint/run log; preserve original logs"
}
set f [open $run_log r]
set run_text [read $f]
close $f
if {[string first "route_design completed successfully" $run_text] < 0} {
    error "Native route completion not observed; preserve original logs"
}
# A timing-failed run can still have a valid routed design. Analyze the
# actual fresh checkpoint rather than depending on project-run STATUS.
close_project
open_checkpoint $routed
report_drc -file [file join $reports 30_route_drc.rpt]
report_timing_summary -max_paths 20 -report_unconstrained -file [file join $reports 31_route_timing.rpt]
report_utilization -hierarchical -file [file join $reports 32_route_utilization.rpt]
report_clocks -file [file join $reports 33_route_clocks.rpt]
report_route_status -file [file join $reports 34_route_status.rpt]
report_methodology -file [file join $reports 35_route_methodology.rpt]
report_clock_interaction -file [file join $reports 37_clock_interaction.rpt]
report_cdc -file [file join $reports 38_cdc.rpt]
write_checkpoint [file join $reports 36_fixed_integrated_ROUTE_ONLY.dcp]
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
puts $f {schema=m08-m085-staged-admission-integrated-route-only-v6}
puts $f {status=OFFLINE_ENABLED_ROUTE_DIAGNOSTIC_NOT_PHYSICAL_SIGNOFF}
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
puts "M085_STAGED_ADMISSION_INTEGRATED_V6_ROUTE_DIAGNOSTIC_NO_BITSTREAM_NO_BOARD"
