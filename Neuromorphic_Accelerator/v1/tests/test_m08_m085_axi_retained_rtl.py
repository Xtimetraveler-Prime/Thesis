"""Real Icarus simulation of the separately named retained transport/observer.

The PS-facing cut is synthetic; there is no physical drain or DMA release.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RTL = ROOT / "rtl/m08"
ENGINE = RTL / "m08_m085_axi128_retained_page_engine.v"
OBSERVER = RTL / "m08_m085_axi_retained_observer.v"


@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),
                     "real Icarus required, no mock result")
class RetainedAXIRTLTests(unittest.TestCase):
    def run_cases(self, top, cases, marker, override=()):
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "retained.vvp"
            comp = subprocess.run(
                ["iverilog", "-g2012", "-s", top, *override, "-o", str(exe),
                 str(ENGINE), str(OBSERVER), str(RTL / (top + ".sv"))],
                capture_output=True, text=True, timeout=45)
            self.assertEqual(comp.returncode, 0, comp.stdout + comp.stderr)
            self.assertEqual(comp.stderr.strip(), "")
            for case in cases:
                with self.subTest(case=case):
                    sim = subprocess.run(["vvp", str(exe), f"+CASE={case}"],
                                         capture_output=True, text=True, timeout=15)
                    self.assertEqual(sim.returncode, 0, sim.stdout + sim.stderr)
                    self.assertEqual(sim.stderr.strip(), "")
                    self.assertEqual(sim.stdout.count(f"{marker} case={case}\n"), 1,
                                     sim.stdout)

    def test_actual_retained_transport_normal_and_adversarial(self):
        self.run_cases("tb_m08_m085_axi_retained_page",
                       [i for i in range(18) if i != 15],
                       "M085_RETAINED_PAGE_RTL_PASS")

    def test_default_disabled_transport(self):
        self.run_cases("tb_m08_m085_axi_retained_page", [15],
                       "M085_RETAINED_PAGE_RTL_PASS",
                       ["-Ptb_m08_m085_axi_retained_page.ENABLE=0"])

    def test_two_cut_observer_normal_and_adversarial(self):
        self.run_cases("tb_m08_m085_axi_retained_observer", range(8),
                       "M085_RETAINED_OBSERVER_RTL_PASS")


class RetainedSourceBoundaryTests(unittest.TestCase):
    def test_new_source_not_connected_to_owner_native_bd(self):
        engine = ENGINE.read_text()
        self.assertIn("parameter integer ENABLE_SOURCE_TRANSPORT = 0", engine)
        self.assertIn("if (!retention_resetn)", engine)
        self.assertIn("assign busy=state!=IDLE", engine)
        for p in ("m08_m085_axi128_page_candidate.v",
                  "m08_m085_axil_managed_neural_candidate.v"):
            self.assertNotIn("m08_m085_axi128_retained_page_engine",
                             (RTL / p).read_text())
        bd = (ROOT / "scripts/m08_m085_pspl_quarantine_bd.tcl").read_text()
        self.assertNotIn("m08_m085_axi_retained_observer", bd)
        self.assertNotIn("m08_m085_axi128_retained_page_engine", bd)


if __name__ == "__main__":
    unittest.main()
