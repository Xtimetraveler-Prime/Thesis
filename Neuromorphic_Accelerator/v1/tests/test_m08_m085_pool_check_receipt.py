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
