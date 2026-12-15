"""Actual Python receipt tests and Tcl control-flow replay (not native Vivado)."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_recover_integrated_v2_reports as recover
import m08_m085_fixed_integrated_v3_review as review
from m08_m085_retained_native_review import digest

TIMING="""Design Timing Summary
    WNS(ns)      TNS(ns)  TNS Failing Endpoints  TNS Total Endpoints      WHS(ns)      THS(ns)  THS Failing Endpoints  THS Total Endpoints
    -------      -------  ---------------------  -------------------      -------      -------  ---------------------  -------------------
     -3.125    -1010.000                    102                 2050        0.023        0.000                      0                 2050
Timing constraints are not met.
"""

class OriginalRouteRecoveryTests(unittest.TestCase):
    def make_fixture(self, base):
        # Synthetic files exercise the recovery mechanics; no native output
        # is fabricated in production. Only the test overrides the ledger pin.
        d=base/recover.ORIGINAL_NAME
        d.mkdir()
        for name,source in recover.SOURCE_MAP.items():
            dest=d/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/source,dest)
        for name in ("00_vivado.log","01_vivado.jou","05_stderr.txt"):
            (d/name).write_text("")
        (d/"02_vivado_exit_status.txt").write_text("vivado_exit_status=1\n")
        (d/"06_context.txt").write_text("source_revision="+recover.ORIGINAL_REV+
            "\nscope=ENABLED_INTEGRATED_V2_ROUTE_ONLY_SYMBOLIC_AUTHORITY\nphysical_programming_authorized=NO\n")
        (d/"04_stdout.txt").write_text("\n".join(recover.MARKERS)+
            "\n"+recover.TOP+"_routed.dcp' has been generated.\n")
        for name in ("10_fan_a12.xdc","11_realized_bd.tcl","12_generated_wrapper.v",
                     "20_fixed_integrated_bd_observation.txt","25_synth_retention.txt","26_synth_utilization.rpt"):
            path=d/"reports"/name
            path.parent.mkdir(exist_ok=True)
            path.write_text("synthetic test only\n")
        files=sorted(p for p in d.rglob("*") if p.is_file())
        self.assertEqual(len(files),29)
        ledger=d/"99_evidence_sha256.txt"
        ledger.write_text("".join(f"{digest(p)}  ./{p.relative_to(d).as_posix()}\n" for p in files))
        impl=d/recover.IMPL
        impl.mkdir(parents=True)
        (impl/(recover.TOP+"_routed.dcp")).write_bytes(b"synthetic checkpoint")
        for suffix in recover.REPORT_SUFFIXES:
            (impl/(recover.TOP+"_"+suffix+".rpt")).write_text(
                TIMING if suffix=="timing_summary_routed" else "synthetic report\n")
        return d,digest(ledger)

    def test_copy_negative_timing_without_rebuild_or_original_mutation(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            d,h=self.make_fixture(base)
            before={p.relative_to(d):digest(p) for p in d.rglob("*") if p.is_file()}
            out=base/"recovered"
            with patch.object(recover,"ORIGINAL_LEDGER",h):
                meta=recover.recover(d,out)
                self.assertEqual(meta["original_files_verified"],29)
                self.assertEqual(meta["native_summary"]["wns_ns"],-3.125)
                self.assertEqual(meta["native_summary"]["setup_failing_endpoints"],102)
                self.assertFalse(meta["physical_dma_allowed"])
                self.assertFalse(meta["native_vivado_replayed"])
                self.assertFalse(meta["checkpoint_included"])
                self.assertEqual(len(list(out.glob("native_reports/*.rpt"))),6)
                self.assertFalse(list(out.rglob("*.dcp")))
                with self.assertRaises(FileExistsError):recover.recover(d,out)
            after={p.relative_to(d):digest(p) for p in d.rglob("*") if p.is_file()}
            self.assertEqual(before,after)
            for line in (out/"99_recovery_sha256.txt").read_text().splitlines():
                sha,name=line.split("  ",1)
                self.assertEqual(digest(out/name),sha)

    def test_missing_native_report_and_mutated_original_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            d,h=self.make_fixture(base)
            with patch.object(recover,"ORIGINAL_LEDGER",h):
                (d/recover.IMPL/(recover.TOP+"_timing_summary_routed.rpt")).unlink()
                with self.assertRaises(ValueError):recover.recover(d,base/"missing")
                self.assertFalse((base/"missing").exists())
                (d/"04_stdout.txt").write_text("mutated")
                with self.assertRaisesRegex(ValueError,"original hash mismatch"):
                    recover.verify_original(d)
            # A plausible but different ledger is never accepted by production.
            with self.assertRaisesRegex(ValueError,"ledger changed"):
                recover.verify_original(d)

    def test_unrecognized_summary_still_preserves_raw_report(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"timing.rpt"
            p.write_text("vendor format not recognized")
            self.assertIsNone(recover.timing_summary(p))

class RouteV3SourceTests(unittest.TestCase):
    def test_scope_and_future_receipt(self):
        s=(ROOT/"scripts/m08_m085_fixed_integrated_v3_bd.tcl").read_text()
        for term in ("set run_status [get_property STATUS $run]",
                     "set wait_code [catch {wait_on_run impl_1} wait_message]",
                     "route_design completed successfully","open_checkpoint $routed",
                     "report_timing_summary -max_paths 20 -report_unconstrained",
                     "set regs [all_registers -clock $clk]",
                     "register_timing_nonnegative","global_timing_nonnegative",
                     ".POOL_BUS_BASE(64'h000000007fef0000)",
                     ".ENABLE_RETAINED_SOURCE(1)"):
            self.assertIn(term,s)
        self.assertNotIn('string match "*Complete!*" [get_property STATUS [get_runs impl_1]]',s)
        for term in ("write_bitstream","program_hw_devices","open_hw_manager","CONST_VAL",
                     "set_false_path","set_multicycle_path","ALLOW_COMBINATORIAL_LOOPS","write_hw_platform"):
            self.assertNotIn(term,s)
        self.assertIn("reports/27_impl_status.txt",review.EXPECTED)
        self.assertIn("reports/28_impl_runme.log",review.EXPECTED)
        self.assertIn("reports/39_global_max.rpt",review.EXPECTED)
        subprocess.run(["bash","-n",str(ROOT/"scripts/run_m08_m085_fixed_integrated_v3_pc.sh")],check=True)

    @unittest.skipUnless(shutil.which("tclsh"),"real Tcl required")
    def test_timing_failed_status_does_not_hide_completed_route(self):
        text=(ROOT/"scripts/m08_m085_fixed_integrated_v3_bd.tcl").read_text()
        start=text.index("set wait_code [catch {wait_on_run impl_1} wait_message]")
        stop=text.index("\nreport_drc",start)
        guard=text[start:stop]
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            src=root/"builder.tcl"
            src.write_text(text)
            # Execute the exact new guard in Tcl with explicitly synthetic
            # project-run APIs. This tests control flow, not Vivado behavior.
            harness=root/"harness.tcl"
            harness.write_text(r'''
set project_dir $::env(TEST_ROOT)
set reports [file join $project_dir reports]
set wrapper_top m08_m085_fixed_integrated_v3_bd_wrapper
proc wait_on_run {args} {error "synthetic wait reports timing failure"}
proc get_runs {args} {return impl_1}
proc get_property {p args} {
    if {$p eq "STATUS"} {return "route_design ERROR: Timing constraints not met"}
    if {$p eq "PROGRESS"} {return "100%"}
    error "unexpected property"
}
proc close_project {} {}
proc open_checkpoint {path} {
    if {![file isfile $path]} {error "missing checkpoint"}
    puts "SYNTHETIC_GUARD_REACHED_CHECKPOINT"
}
set f [open [file join $project_dir builder.tcl] r]
set full [read $f]
close $f
if {![info complete $full]} {error "incomplete Tcl builder"}
if {[catch {source [file join $project_dir guard.tcl]} msg]} {puts $msg;exit 7}
''' )
            (root/"guard.tcl").write_text(guard)
            impl=root/"m08_m085_fixed_integrated_v3_bd.runs/impl_1"
            impl.mkdir(parents=True)
            log=impl/"runme.log"
            log.write_text("route_design completed successfully\n")
            dcp=impl/"m08_m085_fixed_integrated_v3_bd_wrapper_routed.dcp"
            dcp.write_bytes(b"synthetic dcp")
            def run():
                (root/"reports").mkdir()
                result=subprocess.run(["tclsh",str(harness)],capture_output=True,text=True,
                    env=dict(os.environ,TEST_ROOT=str(root)))
                status=(root/"reports/27_impl_status.txt").read_text()
                shutil.rmtree(root/"reports")
                return result,status
            p,status=run()
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertIn("SYNTHETIC_GUARD_REACHED_CHECKPOINT",p.stdout)
            self.assertIn("run_status=route_design ERROR: Timing constraints not met",status)
            self.assertIn("wait_return_code=1",status)
            log.write_text("route_design failed\n")
            p,status=run()
            self.assertEqual(p.returncode,7,p.stdout+p.stderr)
            self.assertIn("Native route completion not observed",p.stdout)
            self.assertNotIn("SYNTHETIC_GUARD_REACHED_CHECKPOINT",p.stdout)
            dcp.unlink()
            p,status=run()
            self.assertEqual(p.returncode,7,p.stdout+p.stderr)
            self.assertIn("routed_checkpoint_exists=0",status)
            self.assertNotIn("SYNTHETIC_GUARD_REACHED_CHECKPOINT",p.stdout)
