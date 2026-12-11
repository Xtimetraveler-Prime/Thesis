"""Receipt tooling rejects missing outputs and non-original input bytes."""
import sys
import tempfile
import unittest
import subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_pool_check_compile_review as review
class PoolCheckReceiptTests(unittest.TestCase):
    def test_real_source_pins(self):
        for name,h in review.SOURCE_BLOBS.items():
            self.assertEqual(review.git_blob((ROOT/"kernel"/name).read_bytes()),h)
    def test_wrong_directory_and_missing_ledger_entries(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            with self.assertRaises(ValueError):review.ledger(p)
            (p/"99_evidence_sha256.txt").write_text("0"*64+"  ./unknown\n")
            with self.assertRaises(ValueError):review.ledger(p)
    def test_retrieval_runner_syntax_and_scope(self):
        s=ROOT/"scripts/run_m08_m085_pool_check_retrieve_pc.sh"
        subprocess.run(["bash","-n",str(s)],check=True)
        self.assertNotIn("insmod ",s.read_text())
        self.assertIn("m085_pool_check_compile_",s.read_text())

    def test_fresh_exact_device_handle_and_no_kernel_fault(self):
        import m08_m085_pool_check_run_review as run
        before="[0.0] boot\n"
        log=before+"[10.0] m08-m085-pool-check a4000000.m085: M085_POOL_CHECK observed_dma_handle=0x000000007fef0000 physical_base=0x7fef0000 bytes=65536\n[10.1] m08-m085-pool-check a4000000.m085: M085_POOL_CHECK_PASS_CPU_ONLY_NEVER_EXPOSED_TO_PL\n"
        self.assertEqual(run.parse(before,log),0x7fef0000)
        for bad in (before,log.replace("000000007fef0000","000000007fee0000"),
                    log.replace("a4000000.m085","another"),log+"WARNING: kernel fault\n",
                    log+log,log.replace("[0.0] boot","[0.0] other")):
            with self.subTest(bad=bad),self.assertRaises(ValueError):run.parse(before,bad)
    def test_execution_is_explicit_and_bounded(self):
        s=ROOT/"scripts/run_m08_m085_pool_check_board.sh"
        subprocess.run(["bash","-n",str(s)],check=True)
        body=s.read_text()
        for x in ("--owner-confirmed-cpu-only","46865bd2-87e5-4bee-b228-2bc961225d2e","m08_m085_pool_check_compile_review.py","--observe","sudo insmod","sudo rmmod","M085_POOL_CHECK_RUN_DIR"):
            self.assertIn(x,body)
        for x in ("sudo reboot","/dev/mem","program_hw_devices","rmmod -f"):
            self.assertNotIn(x,body)
