"""PC-only regression of OOC route source and receipt preparation, not Vivado."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/"scripts"
sys.path.insert(0,str(SCRIPTS))
import m08_m085_retained_ooc_route_review as review


class OOCEnabledRouteTests(unittest.TestCase):
    def test_source_scope(self):
        t=(SCRIPTS/"m08_m085_retained_ooc_route.tcl").read_text()
        self.assertIn("read_checkpoint $input",t)
        self.assertIn("link_design -mode out_of_context",t)
        self.assertIn("place_design",t)
        self.assertIn("route_design",t)
        self.assertIn("all_registers -clock $clk",t)
        self.assertIn("hierarchy_receipt",t)
        self.assertNotIn("synth_design",t)
        for cmd in ("write_bitstream","open_hw_manager","program_hw_devices","write_hw_platform"):
            self.assertNotIn(cmd,t)
        self.assertEqual(subprocess.run(["bash","-n",str(SCRIPTS/"run_m08_m085_retained_ooc_route_pc.sh")]).returncode,0)

    def test_prepare_rejects_stale_without_touching_originals(self):
        with tempfile.TemporaryDirectory() as d,patch.object(review.Path,"home",return_value=Path(d)):
            run=review.parent()/"m08_m085_retained_route_test"
            run.mkdir(parents=True)
            (run/"stale").write_text("x")
            with patch.object(review,"originals") as orig:
                with self.assertRaisesRegex(ValueError,"must start empty"):
                    review.prepare(run)
                orig.assert_not_called()

    def test_prepare_copies_only_verified_input(self):
        with tempfile.TemporaryDirectory() as d,patch.object(review.Path,"home",return_value=Path(d)):
            a,b=review.parent()/review.OOC,review.parent()/review.IMG
            for stage,src in (("ooc",a),("image",b)):
                (src/"reports").mkdir(parents=True)
                for name in review.COPY_REPORTS[stage]:
                    (src/"reports"/name).write_text(name)
                (src/"99_evidence_sha256.txt").write_text("fixture only")
            (a/review.ORIGINAL).write_bytes(b"synthetic dcp")
            before=review.native.digest(a/review.ORIGINAL)
            run=review.parent()/"m08_m085_retained_route_test"
            run.mkdir()
            with patch.object(review,"originals",return_value=(a,b,{},{})):
                self.assertEqual(review.prepare(run),before)
            self.assertEqual(review.native.digest(run/review.INPUT),before)
            self.assertEqual(review.native.digest(a/review.ORIGINAL),before)
            self.assertTrue((run/"input/prior_reports/image/30_route_drc.rpt").is_file())
            self.assertEqual(set(p.name for p in run.iterdir()),{"input"})

    @unittest.skipUnless(shutil.which("tclsh"),"real Tcl required")
    def test_tcl_guard_rejects_unverified_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            run=Path(d)/"Thesis_Evidence/M08/m08_m085_retained_route_test"
            (run/"input").mkdir(parents=True)
            (run/review.INPUT).write_text("bad")
            code="proc version {args} {return 2025.2}\nset argv [list {"+str(run)+"} "+"0"*64+"]\nsource {"+str(SCRIPTS/"m08_m085_retained_ooc_route.tcl")+"}\n"
            p=subprocess.run(["tclsh"],input=code,text=True,capture_output=True,env=dict(os.environ,HOME=d))
            self.assertIn("input DCP absent or differs",p.stderr)
            self.assertFalse((run/"reports").exists())


if __name__=="__main__":
    unittest.main()
