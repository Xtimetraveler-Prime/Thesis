"""CPU-only v2 receipt gates. Synthetic log tests are not hardware evidence."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import m08_m085_pool_check_v2_compile_review as build
import m08_m085_pool_check_v2_prior as prior
import m08_m085_pool_check_v2_run_review as run

class PoolV2Tests(unittest.TestCase):
    def test_source_pins_and_runner_syntax(self):
        for name, digest in build.SOURCE_BLOBS.items():
            self.assertEqual(build.git_blob((ROOT / "kernel" / name).read_bytes()), digest)
        for f in ("kernel/compile_m08_m085_pool_check_v2_board.sh",
                  "scripts/run_m08_m085_pool_check_v2_retrieve_pc.sh",
                  "scripts/run_m08_m085_pool_check_v2_board.sh"):
            subprocess.run(["bash", "-n", str(ROOT / f)], check=True)
        s = (ROOT / "kernel/m08_m085_pool_check_v2.c").read_text()
        for term in ("dma_set_mask(dev, DMA_BIT_MASK(32))",
                     "dma_set_coherent_mask(dev, DMA_BIT_MASK(32))",
                     "sole_consumer(dev->of_node, pool)",
                     "m085_pool_bus_valid(EXPECTED_BUS, (u64)handle",
                     "if (stage(dev, \"attachment\", ret)) goto release;"):
            self.assertIn(term, s)
        self.assertNotIn("DMA_BIT_MASK(31)", s)
        for term in ("ioremap(", "writel(", "readl(", "MODULE_DEVICE_TABLE("):
            self.assertNotIn(term, s)
        runner = (ROOT / "scripts/run_m08_m085_pool_check_v2_board.sh").read_text()
        for gate in ("--owner-confirmed-cpu-only-v2", "PC_HASH", "--observe",
                     "m08_m085_pool_check_v2_prior.py", "mkdir \"$HOME/.m085_pool_v2_attempt_"):
            self.assertLess(runner.index(gate), runner.index("sudo insmod"))
        self.assertEqual(runner.count("sudo insmod"), 1)
        self.assertNotIn("rmmod -f", runner)
        self.assertNotIn("sudo reboot", runner)

    def test_log_stage_contract_and_mutations(self):
        before = "[0.0] boot\n"
        prefix = "[10.0] m08-m085-pool-check-v2 a4000000.m085: M085_POOL_V2 "
        stages = "begin identity resource device_guard pool_identity translation stream_mask32 coherent_mask32 mask_readback attach attachment allocate handle pattern clear free_never_exposed release restore_stream restore_coherent end".split()
        log = before
        for name in stages:
            if name == "handle":
                log += prefix + "observed_dma_handle=0x000000007fef0000 physical_base=0x7fef0000 bytes=65536\n"
            if name == "end":
                log += prefix + "PASS_CPU_ONLY_NEVER_EXPOSED_TO_PL words=16384\n"
            log += prefix + f"stage={name} rc=0\n"
        log += "[10.1] M085_POOL_V2 registration_rc=0\n"
        self.assertEqual(run.parse(before, log), 0x7fef0000)
        for bad in (log.replace("stream_mask32 rc=0", "stream_mask32 rc=-5"),
                    log.replace("coherent_mask32 rc=0", "coherent_mask32 rc=-5"),
                    log.replace(prefix + "stage=attachment rc=0\n", ""),
                    log.replace("device_guard rc=0", "device_guard rc=-22"),
                    log.replace("a4000000.m085", "other.m085"),
                    log.replace("007fef0000", "007fee0000"),
                    log.replace("bytes=65536", "bytes=1792"),
                    log.replace("pattern rc=0", "pattern rc=-5"),
                    log.replace("release rc=0", "release rc=-5"),
                    log.replace("registration_rc=0", "registration_rc=-19"),
                    log + "WARNING: kernel fault\n",
                    log + log, before, log.replace("boot", "wrapped")):
            with self.subTest(bad=bad[-160:]), self.assertRaises(ValueError):
                run.parse(before, bad)

    def test_original_failure_gate_fixture_and_mutations(self):
        # Only this synthetic fixture replaces the expected original digests.
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            before = "[0.0] boot\n"
            after = before + "[10.0] m08-m085-pool-check: probe of a4000000.m085 failed with error -5\n"
            files = {"m08_m085_pool_check.ko": b"test-only fake binary",
                     "03_dmesg_before.txt": before.encode(),
                     "13_dmesg_after_unload.txt": after.encode(),
                     "07_load_exit.txt": b"insmod_exit_status=1\n",
                     "12_unload_exit.txt": b"rmmod_not_attempted=1\n",
                     "15_final_state.txt": ("module_present=0\ndriver_bound=0\nboot_id=" + prior.BOOT + "\n").encode()}
            files.update({f"fixture{i}.txt": b"synthetic" for i in range(16)})
            for name, data in files.items():
                (d / name).write_bytes(data)
            ledger = "".join(hashlib.sha256(data).hexdigest() + "  ./" + name + "\n" for name, data in sorted(files.items()))
            (d / "99_evidence_sha256.txt").write_text(ledger)
            h = hashlib.sha256(ledger.encode()).hexdigest()
            with self.assertRaises(ValueError):
                prior.review_prior(d, after)  # Real pins reject synthetic evidence.
            with patch.object(prior, "V1_LEDGER", h), patch.object(prior, "V1_MODULE", hashlib.sha256(files["m08_m085_pool_check.ko"]).hexdigest()):
                self.assertEqual(prior.review_prior(d, after + "[11.0] harmless\n"), h)
                for bad in (before, after + "M085_POOL_V2 stage=begin rc=0\n",
                            after + "m08_m085_pool_check: unexpected retry\n",
                            after.replace("error -5", "error -22")):
                    with self.subTest(bad=bad), self.assertRaises(ValueError):
                        prior.review_prior(d, bad)
                (d / "fixture0.txt").write_text("tampered")
                with self.assertRaises(ValueError):
                    prior.review_prior(d, after)

    def test_v1_or_missing_receipt_cannot_be_v2(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            with self.assertRaises(ValueError):
                build.ledger(d)
            (d / "99_evidence_sha256.txt").write_text("0" * 64 + "  ./m08_m085_pool_check.ko\n")
            with self.assertRaises(ValueError):
                build.ledger(d)

    @unittest.skipUnless(shutil.which("cc"), "real host C compiler required")
    def test_exact_pool_guard_real_c(self):
        c = """#include <assert.h>
#include "m08_m085_reserved_pool_contract.h"
int main(void) {
    assert(m085_pool_bus_valid(0x7fef0000,0x7fef0000,65536,1));
    assert(!m085_pool_bus_valid(0x7fef0000,0x7fee0000,65536,1));
    assert(!m085_pool_bus_valid(0x7fef0000,0x7fef0000,1792,1));
    assert(!m085_pool_bus_valid(0x7fef0000,0x7fef0000,65536,0));
    assert(!m085_pool_bus_valid(0x80000000,0x80000000,65536,1));
    assert(!m085_pool_bus_valid(0x7fef0100,0x7fef0100,65536,1));
    assert(m085_mmio_resource_valid(0xa4000000,0x1000));
    assert(!m085_mmio_resource_valid(0xa4001000,0x1000));
    return 0;
}"""
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            src = d / "guard.c"
            src.write_text(c)
            exe = d / "guard"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-I", str(ROOT / "kernel"), str(src), "-o", str(exe)], check=True)
            subprocess.run([str(exe)], check=True)
