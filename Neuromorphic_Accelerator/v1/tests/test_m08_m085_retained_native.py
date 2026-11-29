"""Offline source and receipt tests, not native Vivado execution."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/"scripts"
RTL=ROOT/"rtl/m08"
spec=importlib.util.spec_from_file_location("review",SCRIPTS/"m08_m085_retained_native_review.py")
review=importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class RetainedNativeTests(unittest.TestCase):
    def test_separation_and_no_board_commands(self):
        bd=(SCRIPTS/"m08_m085_retained_quarantine_bd.tcl").read_text()
        ooc=(SCRIPTS/"m08_m085_retained_ooc_synth.tcl").read_text()
        wrapper=(RTL/"m08_m085_retained_quarantine_top.v").read_text()
        self.assertIn(".ENABLE_RETAINED_SOURCE(0)",wrapper)
        self.assertNotIn("parameter integer ENABLE_RETAINED_SOURCE",wrapper)
        self.assertEqual(wrapper.count("X_INTERFACE_INFO"),58)
        self.assertIn(".retention_resetn(resetn)",wrapper)
        self.assertIn("CONFIG.CONST_VAL {0}",bd)
        for p in ("csr_trusted","driver_bound_verified","control_route_verified","interconnect_drain_ack"):
            self.assertIn("accel/"+p,bd)
        self.assertIn("write_bitstream -file $bit",bd)
        self.assertIn("-generic ENABLE_RETAINED_SOURCE=1",ooc)
        self.assertNotIn("write_bitstream",ooc)
        for src in (bd,ooc,(SCRIPTS/"run_m08_m085_retained_native_pc.sh").read_text()):
            for forbidden in ("open_hw_manager","connect_hw_server","program_hw_devices",
                              "write_hw_platform","bootgen","/dev/mem"):
                self.assertNotIn(forbidden,src)
        self.assertNotIn("m08_m085_retained_quarantine_top",
                         (SCRIPTS/"m08_m085_pspl_quarantine_bd.tcl").read_text())
        self.assertEqual(subprocess.run(["bash","-n",str(SCRIPTS/"run_m08_m085_retained_native_pc.sh")]).returncode,0)

    @unittest.skipUnless(shutil.which("iverilog"),"real Icarus required")
    def test_wrapper_elaborates_with_all_real_sources(self):
        with tempfile.TemporaryDirectory() as d:
            files=[str(RTL/s) for s in review.SOURCES]
            files.append(str(RTL/"m08_m085_retained_quarantine_top.v"))
            p=subprocess.run(["iverilog","-g2012","-s","m08_m085_retained_quarantine_top",
                              "-o",str(Path(d)/"wrapper.vvp"),*files],
                             capture_output=True,text=True,timeout=45)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertEqual(p.stderr.strip(),"")

    @unittest.skipUnless(shutil.which("tclsh"),"real Tcl required")
    def test_native_tcl_rejects_stale_and_symlink_before_vivado_calls(self):
        with tempfile.TemporaryDirectory() as d:
            home=Path(d)
            base=home/"Thesis_Evidence/M08"
            base.mkdir(parents=True)
            for stage,builder in (("ooc","m08_m085_retained_ooc_synth.tcl"),
                                  ("image","m08_m085_retained_quarantine_bd.tcl")):
                run=base/("m08_m085_retained_"+stage+"_test")
                run.mkdir()
                (run/"04_stdout.txt").write_text("")
                (run/"stale").write_text("stale")
                env=dict(os.environ,HOME=str(home))
                code="proc version {args} {return 2025.2}\nset argv [list {"+str(run)+"}]\nsource {"+str(SCRIPTS/builder)+"}\n"
                p=subprocess.run(["tclsh"],input=code,capture_output=True,text=True,env=env)
                self.assertRegex(p.stderr,"nonfresh evidence|Evidence directory not fresh")
                (run/"stale").unlink()
                (run/"04_stdout.txt").unlink()
                (run/"04_stdout.txt").symlink_to("/dev/null")
                p=subprocess.run(["tclsh"],input=code,capture_output=True,text=True,env=env)
                self.assertRegex(p.stderr,"nonfresh evidence|Evidence directory not fresh")

    def synthetic(self, run, stage):
        run.mkdir(parents=True)
        def put(rel,data):
            p=run/rel
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data if isinstance(data,bytes) else data.encode())
        for s in review.SOURCES:
            put("source_snapshot/"+s,(RTL/s).read_bytes())
        for rel in review.COMMON:
            put(rel,"synthetic fixture\n")
        put("02_vivado_exit_status.txt","vivado_exit_status=0\n")
        put("06_context.txt","source_revision="+"a"*40+"\nscope="+stage+"\nphysical_programming_authorized=NO\n")
        builder="m08_m085_retained_"+("ooc_synth.tcl" if stage=="ooc" else "quarantine_bd.tcl")
        put("03_builder_source.tcl",(SCRIPTS/builder).read_bytes())
        put("07_runner_source.sh",(SCRIPTS/"run_m08_m085_retained_native_pc.sh").read_bytes())
        for rel in (review.OOC_REPORTS if stage=="ooc" else review.IMAGE_REPORTS):
            put("reports/"+rel,"synthetic fixture\n")
        meta="target_part=xck26-sfvc784-2LV-c\nvivado_version=2025.2\nphysical_programming_authorized=NO\nphysical_ddr_authorized=NO\n"
        if stage=="ooc":
            put("04_stdout.txt","M085_RETAINED_ENABLED_OOC_SYNTH_COMPLETE_NO_BITSTREAM\n")
            put("reports/30_native_result.txt",meta+"status=ENABLED_OOC_SYNTH_ONLY_NOT_IMPLEMENTED\nenable_retained_source=1_OOC_ONLY\n")
        else:
            put("source_snapshot/m08_m085_retained_quarantine_top.v",(RTL/"m08_m085_retained_quarantine_top.v").read_bytes())
            put("source_snapshot/m08_d3c_fabric_por.v",(ROOT/"rtl/m08_d3c_fabric_por.v").read_bytes())
            put(review.BIT,b"x"*100001)
            put("04_stdout.txt","M085_RETAINED_QUARANTINE_NATIVE_BITSTREAM_UNRELEASED_NO_BOARD\n")
            put("reports/40_native_result.txt",meta+"status=OFFLINE_BITSTREAM_CREATED_NEVER_DMA_READY\nenable_retained_source=FIXED_ZERO\nfour_trust_and_drain_inputs=HARDWIRED_ZERO\ndrc_errors=0\nworst_setup_slack_ns=0.5\nworst_hold_slack_ns=0.1\nbitstream_size_bytes=100001\n")
            put("reports/20_quarantined_bd_observation.txt","".join(p+"=HARDWIRED_ZERO\n" for p in (
                "csr_trusted","driver_bound_verified","control_route_verified","interconnect_drain_ack")))
        self.ledger(run)

    def ledger(self,run):
        rows=[review.digest(p)+"  ./"+str(p.relative_to(run)) for p in sorted(run.rglob("*"))
              if p.is_file() and p.name!="99_evidence_sha256.txt"]
        (run/"99_evidence_sha256.txt").write_text("\n".join(rows)+"\n")

    def test_receipt_positive_and_corruption(self):
        with tempfile.TemporaryDirectory() as d,patch.object(Path,"home",return_value=Path(d)):
            for stage in ("ooc","image"):
                run=Path(d)/"Thesis_Evidence/M08"/("m08_m085_retained_"+stage+"_fake")
                self.synthetic(run,stage)
                result=review.inspect(run)
                self.assertFalse(result["physical_dma_allowed"])
                self.assertFalse(result["physical_programming_authorized"])
                (run/"04_stdout.txt").write_text("tampered")
                with self.assertRaisesRegex(ValueError,"SHA mismatch"):
                    review.inspect(run)
                self.ledger(run)
                with self.assertRaisesRegex(ValueError,"invalid .* result"):
                    review.inspect(run)

    def test_image_negative_slack_even_if_rehashed(self):
        with tempfile.TemporaryDirectory() as d,patch.object(Path,"home",return_value=Path(d)):
            run=Path(d)/"Thesis_Evidence/M08/m08_m085_retained_image_fake"
            self.synthetic(run,"image")
            p=run/"reports/40_native_result.txt"
            p.write_text(p.read_text().replace("worst_setup_slack_ns=0.5","worst_setup_slack_ns=-0.01"))
            self.ledger(run)
            with self.assertRaisesRegex(ValueError,"invalid worst_setup"):
                review.inspect(run)


if __name__=="__main__":
    unittest.main()
