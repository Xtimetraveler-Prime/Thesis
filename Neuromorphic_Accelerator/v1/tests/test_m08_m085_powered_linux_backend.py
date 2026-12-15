"""Compile actual Linux backend against simulated APIs; not kernel evidence."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / "kernel"


class PoweredLinuxBackendTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"), "host C compiler required")
    def test_actual_backend_mock_api_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            headers = tmp / "linux"
            headers.mkdir()
            for name in ("device", "dma-mapping", "dma-direct", "dma-map-ops", "io",
                         "ioport", "of", "of_reserved_mem", "platform_device",
                         "pm_runtime", "ktime", "delay"):
                (headers / (name + ".h")).touch()
            exe = tmp / "backend"
            subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
                            "-I", str(tmp), "-I", str(KERNEL),
                            str(ROOT / "tests/m08_m085_powered_linux_backend_test.c"),
                            "-o", str(exe)], check=True, timeout=30)
            result = subprocess.run([str(exe)], check=True, capture_output=True,
                                    text=True, timeout=10)
            self.assertEqual(result.stdout.strip(), "M085_LINUX_BACKEND_MOCK_PASS cases=43")

    def test_build_only_no_activation_or_release_bypass(self):
        src = (KERNEL / "m08_m085_powered_build_only.c").read_text()
        backend = (KERNEL / "m08_m085_powered_linux_backend.h").read_text()
        for token in ("static DEFINE_MUTEX", "static struct m085_powered_commission",
                      "static int __used m085_compile_powered", "return -EPERM;",
                      "m085_powered_commission_once"):
            self.assertIn(token, src)
        for token in ("platform_driver_register", "module_platform_driver", "EXPORT_SYMBOL",
                      "MODULE_DEVICE_TABLE", "arm_smccc_smc", "devm_", "dma_mmap_coherent"):
            self.assertNotIn(token, src + backend)
        for token in ("get_device(d)", "request_mem_region(", "ioremap(",
                      "dma_set_mask(", "dma_set_coherent_mask(",
                      "of_reserved_mem_device_init_by_idx(", "dma_alloc_coherent(",
                      "b->session->owner.ever_exposed", "b->session->adapter.session.ever_shared",
                      "b->gate->revoke(", "dma_free_coherent(", "readl(", "writel("):
            self.assertIn(token, backend)
        self.assertEqual((KERNEL / "Kbuild.powered").read_text().strip(),
                         "obj-m += m08_m085_powered_build_only.o")

    def test_compile_runner_exact_scope(self):
        runner = KERNEL / "compile_m08_m085_powered_board.sh"
        subprocess.run(["bash", "-n", str(runner)], check=True, timeout=10)
        text = runner.read_text()
        for name in ("Kbuild.powered", "m08_m085_powered_build_only.c",
                     "m08_m085_powered_linux_backend.h", "m08_m085_powered_commission.h",
                     "m08_m085_powered_owner.h", "m08_m085_commission_adapter.h",
                     "m08_m085_commission_session.h", "m08_m085_inference_session.h",
                     "m08_m085_reserved_pool_contract.h", "m08_m085_dma_contract.h"):
            self.assertIn(name, text)
            self.assertTrue((KERNEL / name).is_file())
        for term in ("mktemp -d", "99_evidence_sha256.txt", "Module.symvers",
                     "make -j1", "modules >", "m085_compile_powered",
                     "M085_POWERED_KERNEL_BUILD_ONLY_COMPLETE_NO_LOAD"):
            self.assertIn(term, text)
        for term in ("insmod ", "modprobe ", "modules_install", "/dev/mem", "sudo ",
                     "reboot", "fpga_manager"):
            self.assertNotIn(term, text)
