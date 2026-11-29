"""Offline native builder source and receipt gates; no Vivado mocked success."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_fixed_integrated_v2_review as review

class FixedIntegratedV2Tests(unittest.TestCase):
    def test_source_scope(self):
        builder=ROOT/"scripts/m08_m085_fixed_integrated_v2_bd.tcl"
        s=builder.read_text()
        for term in ("-reference m08_m085_fixed_pspl_route_top accel", ".ENABLE_RETAINED_SOURCE(1)", ".POOL_BUS_BASE(64'h000000007fef0000)",
                     "ps/M_AXI_HPM0_FPD","ps/S_AXI_HP0_FPD","HP0_DDR_LOW",
                     "set symbolic_names {csr_trusted driver_bound_verified control_route_verified interconnect_drain_ack resetn}",
                     "accel/retention_resetn","connect_bd_net $port [exactly_one_pin accel/$name]",
                     "check_retention","report_cdc","report_clock_interaction",
                     "-to_step route_design","register_setup_slack_ns","register_hold_slack_ns"):
            self.assertIn(term,s)
        for term in ("CONFIG.ENABLE_RETAINED_SOURCE", "CONFIG.POOL_BUS_BASE", "write_bitstream","program_hw_devices","open_hw_manager","CONST_VAL","set_false_path",
                     "set_multicycle_path","ALLOW_COMBINATORIAL_LOOPS","write_hw_platform"):
            self.assertNotIn(term,s)
        for n in review.SOURCE_NAMES:
            self.assertIn(n,s)
            self.assertTrue((ROOT/"rtl/m08"/n).is_file())
        subprocess.run(["bash","-n",str(ROOT/"scripts/run_m08_m085_fixed_integrated_v2_pc.sh")],check=True)

    @unittest.skipUnless(shutil.which("tclsh"),"real Tcl parser required")
    def test_real_tcl_fresh_preflight_only(self):
        builder=ROOT/"scripts/m08_m085_fixed_integrated_v2_bd.tcl"
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            d=home/"Thesis_Evidence/M08/m08_m085_fixed_integrated_v2_abcdef"
            d.mkdir(parents=True)
            for n in ("00_vivado.log","01_vivado.jou","04_stdout.txt","05_stderr.txt"):
                (d/n).touch()
            pre=home/"preflight.tcl"
            pre.write_text(r'''
proc version {args} {return 2025.2}
proc create_project {args} {error "EXPECTED_PREFLIGHT_STOP_BEFORE_VIVADO"}
set b [lindex $argv 0]
set argv [lrange $argv 1 end]
set f [open $b r]
set content [read $f]
close $f
if {![info complete $content]} {error "incomplete Tcl"}
if {[catch {source $b} msg]} {puts $msg; exit 7}
exit 0
''')
            def run():
                return subprocess.run(["tclsh",str(pre),str(builder),str(d)],
                    capture_output=True,text=True,env=dict(os.environ,HOME=str(home)))
            p=run()
            self.assertEqual(p.returncode,7,p.stdout+p.stderr)
            self.assertIn("EXPECTED_PREFLIGHT_STOP_BEFORE_VIVADO",p.stdout)
            (d/"reports").rmdir()
            (d/"stale.dcp").touch()
            p=run()
            self.assertIn("Evidence directory not fresh",p.stdout)
            self.assertNotIn("EXPECTED_PREFLIGHT_STOP",p.stdout)
            (d/"stale.dcp").unlink()
            (d/"00_vivado.log").unlink()
            (d/"00_vivado.log").symlink_to(pre)
            p=run()
            self.assertIn("Evidence directory not fresh",p.stdout)
    def test_pruned_or_missing_retention_rejected(self):
        good="".join(n+" registers=10\n" for n in sorted(review.HIER))
        self.assertEqual(set(review.retention(good)),review.HIER)
        for bad in (good.replace("registers=10","registers=0",1),
                    "\n".join(good.splitlines()[1:]),good+good,"unknown registers=10\n"):
            with self.assertRaises(ValueError):
                review.retention(bad)
    def test_missing_receipt_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):review.inspect(Path(tmp))

    def test_fixed_wrapper_is_exact_wiring_with_literal_parameters(self):
        rtl=ROOT/"rtl/m08"
        source=(rtl/"m08_m085_fixed_pspl_interface.v").read_text()
        actual=(rtl/"m08_m085_fixed_pspl_route_top.v").read_text()
        expected=source[source.index("    (* X_INTERFACE_INFO"):].replace(
            ".ENABLE_RETAINED_SOURCE(ENABLE_RETAINED_SOURCE)", ".ENABLE_RETAINED_SOURCE(1)").replace(
            ".POOL_BUS_BASE(POOL_BUS_BASE)", ".POOL_BUS_BASE(64'h000000007fef0000)").replace(
            ".GUARD_WAIT_CYCLES(GUARD_WAIT_CYCLES)", ".GUARD_WAIT_CYCLES(4096)").replace(
            ".AXI_STALL_CYCLES(AXI_STALL_CYCLES)", ".AXI_STALL_CYCLES(128)").replace(
            ".HOST_WAIT_CYCLES(HOST_WAIT_CYCLES)", ".HOST_WAIT_CYCLES(128)").replace(
            ".WORK_TIMEOUT_CYCLES(WORK_TIMEOUT_CYCLES)", ".WORK_TIMEOUT_CYCLES(8192)")
        self.assertIn("module m08_m085_fixed_pspl_route_top (",actual)
        self.assertNotIn("module m08_m085_fixed_pspl_route_top #(",actual)
        self.assertEqual(actual[actual.index("    (* X_INTERFACE_INFO"):],expected)
