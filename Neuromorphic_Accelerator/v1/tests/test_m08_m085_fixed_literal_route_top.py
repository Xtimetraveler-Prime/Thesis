"""Real retained MMIO-neural path, independent numerical oracle and interruptions.
Synthetic DDR and trust only; never physical DMA or release.
"""
from pathlib import Path
import re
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
    "m08_m085_fixed_pspl_route_top.v",
))
PASS="M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS"


class FixedLiteralRouteTopTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),
                         "real Icarus required, no mock result")
    def test_new_retained_neural_path_and_interruptions(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            exe=path/"retained_managed.vvp"
            tb=path/"tb_wrapped.sv"
            tb.write_text((RTL/"tb_m08_m085_fixed_managed_neural.sv").read_text()
                .replace("m08_m085_fixed_managed_neural_candidate #(\n        .GUARD_WAIT_CYCLES(4096),.AXI_STALL_CYCLES(48),\n        .HOST_WAIT_CYCLES(16),.ENABLE_RETAINED_SOURCE(ENABLE),.POOL_BUS_BASE(64'h7fef0000)\n    ) dut(", "m08_m085_fixed_pspl_route_top dut(")
                .replace("dut.lease_active","dut.accel.lease_active")
                .replace("dut.neural.","dut.accel.neural."))
            self.assertIn("m08_m085_fixed_pspl_route_top dut(",tb.read_text())
            self.assertNotIn("m08_m085_fixed_managed_neural_candidate #(",tb.read_text())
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
            for enabled,cases in ((1,(0,29)),):
                comp=subprocess.run(
                    ["iverilog","-g2012","-s","tb_m08_m085_fixed_managed_neural",
                     f"-Ptb_m08_m085_fixed_managed_neural.ENABLE={enabled}",
                     "-o",str(exe),*[str(p) for p in SOURCES],str(tb)],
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
