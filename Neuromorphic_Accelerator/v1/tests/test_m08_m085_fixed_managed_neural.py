"""Real retained MMIO-neural path, independent numerical oracle and interruptions.
Synthetic DDR and trust only; never physical DMA or release.
"""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
sys.path.insert(0,str(ROOT/"scripts"))
import m08_paged_m06_lif_fixture as fixture

SOURCES=tuple(RTL/name for name in (
    "m08_host_staged_page_bank.sv",
    "m08_paged_m06_lif_engine.v",
    "m08_m085_ddr_page_admission.v",
    "m08_m085_axi128_bounded_page_engine.v",
    "m08_m085_axi_retained_observer.v",
    "m08_m085_fixed_axi_page_candidate.v",
    "m08_m085_fixed_axi_bank_bridge.v",
    "m08_m085_fixed_axi_neural_shell.v",
    "m08_m085_kernel_dma_lease_fence.v",
    "m08_m085_trusted_control_abi.v",
    "m08_m085_work_command_sequencer.v",
    "m08_m085_retained_axil_control.v",
    "m08_m085_fixed_managed_neural_candidate.v",
    "tb_m08_m085_fixed_managed_neural.sv",
))
PASS="M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS"


class FixedManagedNeuralTests(unittest.TestCase):
    def test_source_quarantine_and_unchanged_oracle_path(self):
        top=(RTL/"m08_m085_fixed_managed_neural_candidate.v").read_text()
        candidate=(RTL/"m08_m085_fixed_axi_page_candidate.v").read_text()
        shell=(RTL/"m08_m085_fixed_axi_neural_shell.v").read_text()
        self.assertIn("parameter integer ENABLE_RETAINED_SOURCE=0",top)
        self.assertIn("initial_only_ack",top)
        self.assertIn("active_generation==0 && !reset_seen",top)
        self.assertIn("reg transport_idle, bank_clean_idle;",top)
        self.assertIn("transport_idle<=transport_idle_now",top)
        bridge=(RTL/"m08_m085_fixed_axi_bank_bridge.v").read_text()
        self.assertNotIn("expected_save",bridge)
        self.assertIn("VERIFY_COMPARE",bridge)
        self.assertIn("state<=ADMIT",bridge)
        self.assertIn(".interconnect_drain_ack(initial_only_ack)",top)
        self.assertIn("m08_m085_axi_retained_observer source_observer",top)
        self.assertIn("m08_m085_ddr_page_admission",candidate)
        self.assertIn("m08_m085_axi128_bounded_page_engine",candidate)
        self.assertIn("m08_paged_m06_lif_engine neural_engine",shell)
        self.assertNotIn("input wire request,",top)
        self.assertNotIn("input wire dispatch_req,",top)
        bd=(ROOT/"scripts/m08_m085_pspl_quarantine_bd.tcl").read_text()
        self.assertNotIn("m08_m085_fixed_managed_neural_candidate",bd)

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),
                         "real Icarus required, no mock result")
    def test_new_retained_neural_path_and_interruptions(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            exe=path/"retained_managed.vvp"
            _,net,events,_,_,_,_=fixture.source()
            self.assertEqual(len(events),17)
            self.assertEqual(len(net.synapses),5)
            golden=path/"independent_m02_m03_512_check_only.hex"
            edge=path/"original_m6eg_5_edges.hex"
            fixture.write_hex(golden,fixture.golden_words())
            fixture.write_hex(edge,fixture.edge_words())
            plus=[f"+golden={golden}",f"+edge={edge}"]
            for slot in range(6):
                words=fixture.neural_words(slot)
                self.assertTrue(fixture.audit_page(words,slot,0))
                file=path/f"original_m6nf_slot_{slot}.hex"
                fixture.write_hex(file,words)
                plus.append(f"+page{slot}={file}")
            for enabled,cases in ((1,(0,20,21,22,23,24,25,27,28,29)),(0,(26,))):
                comp=subprocess.run(
                    ["iverilog","-g2012","-s","tb_m08_m085_fixed_managed_neural",
                     f"-Ptb_m08_m085_fixed_managed_neural.ENABLE={enabled}",
                     "-o",str(exe),*[str(p) for p in SOURCES]],
                    capture_output=True,text=True,timeout=90)
                self.assertEqual(comp.returncode,0,comp.stdout+comp.stderr)
                self.assertEqual(comp.stderr.strip(),"","Icarus warnings not accepted")
                for case in cases:
                    with self.subTest(case=case):
                        sim=subprocess.run(["vvp",str(exe),f"+CASE={case}",*plus],
                            capture_output=True,text=True,timeout=120)
                        self.assertEqual(sim.returncode,0,sim.stdout+sim.stderr)
                        self.assertEqual(sim.stderr.strip(),"")
                        if case==0:
                            for marker in (PASS,
                                "M08_5_REAL_LIF_AXI_BANK_M02_M03_512_PARITY_24_DISPATCHES_5_EDGES_PASS",
                                "M08_5_M6EG_SEVENTH_SLOT_FIVE_EDGE_BOOTSTRAP_PASS"):
                                self.assertEqual(sim.stdout.count(marker),1,sim.stdout)
                            self.assertEqual(sim.stdout.count("M08_5_AXIDDR_REAL_SIGNED16_PAGE_PASS tick="),24)
                            self.assertEqual(sim.stdout.count("M08_5_AXIDDR_TICK_BARRIER_PASS tick="),4)
                        elif case==29:
                            self.assertIn("M085_FIXED_WRONG_LEASE_CONTAINED",sim.stdout)
                        elif case==28:
                            self.assertIn("M085_TIMING_CORRUPT_READBACK_REJECTED",sim.stdout)
                        elif case==26:
                            self.assertIn("M085_RETAINED_MANAGED_DISABLED_PASS",sim.stdout)
                        else:
                            self.assertIn(f"M085_RETAINED_MANAGED_INTERRUPTION_PASS case={case}",sim.stdout)


if __name__=="__main__":
    unittest.main()
