"""Offline tests of recovery safety; no mock native timing claims."""
import json
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_v6_lowmem_resume as m

class LowmemResumeTests(unittest.TestCase):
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
        ck.write_bytes(b"synthetic test checkpoint")
        pin={"04_stdout.txt":m.digest(log)}
        return original,ck,pin

    def test_prepare_copy_and_failed_receipt_without_native_execution(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td);orig,ck,pin=self.fixture(base)
            run=base/"new";run.mkdir()
            with patch.object(m,"PINS",pin),patch.object(m,"INPUT_SIZE",ck.stat().st_size):
                before=m.digest(ck)
                c=m.prepare(orig,run,2)
                self.assertEqual(c["input_checkpoint_sha256"],before)
                self.assertEqual(c["parallel_vivado_jobs"],1)
                self.assertFalse(c["original_ledger_present"])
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
            with patch.object(m,"PINS",pin),patch.object(m,"INPUT_SIZE",ck.stat().st_size):
                self.assertEqual(m.verify_original(orig),ck)
                ck.write_bytes(b"x")
                with self.assertRaisesRegex(ValueError,"checkpoint size"):
                    m.verify_original(orig)
                (orig/"04_stdout.txt").write_text("changed")
                with self.assertRaisesRegex(ValueError,"original receipt changed"):
                    m.verify_original(orig)
