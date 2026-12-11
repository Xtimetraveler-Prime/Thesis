"""Offline tests of recovery safety; no mock native timing claims."""
import json
import zipfile
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_v6_lowmem_resume_v2 as m

class LowmemResumeV2Tests(unittest.TestCase):
    def test_original_pins_and_single_process_scope(self):
        self.assertEqual(len(m.PINS),26)
        self.assertEqual(sum(n.startswith("source_snapshot/") for n in m.PINS),15)
        for n,h in m.PINS.items():
            if n in m.SOURCE_MAP:
                self.assertEqual(m.digest(ROOT/m.SOURCE_MAP[n]),h)
        t=m.TCL.read_text()
        self.assertIn("set_param general.maxThreads $threads",t)
        self.assertLess(t.index("set_param general.maxThreads"),t.index("open_checkpoint $checkpoint"))
        self.assertLess(t.index("\nroute_design\n"),t.index("write_checkpoint"))
        self.assertLess(t.index("write_checkpoint"),t.index("report_drc -file"))
        for forbidden in ("launch_runs","create_project","synth_design","place_design","phys_opt_design",
                          "write_bitstream","set_false_path","set_multicycle_path","program_hw_devices"):
            self.assertNotIn(forbidden,t)
        if shutil.which("tclsh"):
            q=subprocess.run(["tclsh"],input='set f [open {'+str(m.TCL)+'} r]\nputs [info complete [read $f]]\nclose $f\n',text=True,capture_output=True,check=True)
            self.assertEqual(q.stdout.strip(),"1")

    def fixture(self,base):
        original=base/m.ORIGINAL_NAME
        original.mkdir()
        log=original/"04_stdout.txt"
        log.write_text("phys_opt_design completed successfully\n"+m.TOP+"_physopt.dcp' has been generated.\nPhase 5 Rip-up And Reroute\n")
        ck=original/m.CHECKPOINT
        ck.parent.mkdir(parents=True)
        with zipfile.ZipFile(ck,"w") as archive:
            archive.writestr("dcp.xml",f'<Checkpoint><Top Name="{m.TOP}"/><Part Name="xck26-sfvc784-2LV-c"/><PRODUCT Name="Vivado v2025.2 (64-bit)"/><BUILD_NUMBER Name="6299465"/></Checkpoint>')
        pin={"04_stdout.txt":m.digest(log)}
        return original,ck,pin

    def test_prepare_copy_and_failed_receipt_without_native_execution(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td);orig,ck,pin=self.fixture(base)
            run=base/"new";run.mkdir()
            with patch.object(m,"PINS",pin),patch.object(m,"INPUT_SIZE",ck.stat().st_size),patch.object(m,"INPUT_SHA",m.digest(ck)):
                before=m.digest(ck)
                c=m.prepare(orig,run,2)
                self.assertEqual(c["input_checkpoint_sha256"],before)
                self.assertEqual(c["parallel_vivado_jobs"],1)
                self.assertFalse(c["original_ledger_present"])
                self.assertFalse(c["input_checkpoint_newly_observed"])
                self.assertEqual(c["input_checkpoint_manifest"]["Top"],m.TOP)
                self.assertEqual(m.digest(run/"input_physopt.dcp"),before)
                with self.assertRaisesRegex(ValueError,"nonfresh"):
                    m.prepare(orig,run,2)
                (run/"execution.json").write_text(json.dumps({"vivado_exit_status":-9}))
                m.write_ledger(run)
                self.assertEqual(m.inspect(run)["status"],"LOWMEM_NATIVE_FAILURE_PRESERVED")
                self.assertEqual(m.digest(ck),before)
                self.assertFalse((orig/"99_evidence_sha256.txt").exists())
                (run/"input_physopt.dcp").write_bytes(b"tampered")
                with self.assertRaisesRegex(ValueError,"receipt hash mismatch"):
                    m.inspect(run)

    def test_reject_changed_original_or_wrong_size(self):
        with tempfile.TemporaryDirectory() as td:
            orig,ck,pin=self.fixture(Path(td))
            with patch.object(m,"PINS",pin),patch.object(m,"INPUT_SIZE",ck.stat().st_size),patch.object(m,"INPUT_SHA",m.digest(ck)):
                self.assertEqual(m.verify_original(orig),ck)
                ck.write_bytes(b"x")
                with self.assertRaisesRegex(ValueError,"checkpoint size"):
                    m.verify_original(orig)
                (orig/"04_stdout.txt").write_text("changed")
                with self.assertRaisesRegex(ValueError,"original receipt changed"):
                    m.verify_original(orig)

    def test_manifest_mismatch_even_with_matching_hash(self):
        with tempfile.TemporaryDirectory() as td:
            ck=Path(td)/"fake.dcp"
            with zipfile.ZipFile(ck,"w") as archive:
                archive.writestr("dcp.xml",'<Checkpoint><Top Name="wrong_top"/></Checkpoint>')
            with patch.object(m,"INPUT_SIZE",ck.stat().st_size),patch.object(m,"INPUT_SHA",m.digest(ck)):
                with self.assertRaisesRegex(ValueError,"manifest mismatch: Top"):
                    m.verify_checkpoint(ck)

    @unittest.skipUnless(shutil.which("tclsh"),"Tcl interpreter required")
    def test_session_alias_identity_guard(self):
        # Exercise actual Tcl pre-route validation with synthetic Vivado
        # responses, including renamed design object and uppercase part.
        # This is not native Vivado execution.
        script=m.TCL.read_text()
        guard=script[script.index("set observed_name "):script.index("proc check_retention")]
        with tempfile.TemporaryDirectory() as td:
            reports=Path(td)
            mock=r"""
proc current_design {} {return input_physopt}
proc get_property {args} {
    set p [lindex $args end-1]
    switch -- $p {
        NAME {return input_physopt}
        PART {return XCK26-SFVC784-2LV-C}
        REF_NAME {return m08_m085_staged_admission_integrated_v6_bd}
        PACKAGE_PIN {return A12}
        IOSTANDARD {return LVCMOS33}
        PERIOD {return 10.0}
    }
    error "unknown property $p"
}
proc get_cells {args} {return [list [lindex $args end]]}
proc get_ports {args} {return [list [lindex $args end]]}
proc get_clocks {args} {return [list [lindex $args end]]}
"""
            source=reports/"test.tcl"
            source.write_text("set reports {"+str(reports)+"}\n"+mock+guard+"\nputs GUARD_PASS\n")
            out=subprocess.run(["tclsh",str(source)],capture_output=True,text=True)
            self.assertEqual(out.returncode,0,out.stdout+out.stderr)
            self.assertIn("GUARD_PASS",out.stdout)
            self.assertIn("runtime_design_name=input_physopt",(reports/"24_checkpoint_identity.txt").read_text())
            (reports/"24_checkpoint_identity.txt").unlink()
            source.write_text(source.read_text().replace("XCK26-SFVC784-2LV-C","wrong_device"))
            out=subprocess.run(["tclsh",str(source)],capture_output=True,text=True)
            self.assertNotEqual(out.returncode,0)
            self.assertIn("conflicting device part",out.stderr)
