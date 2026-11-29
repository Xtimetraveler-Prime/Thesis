"""Real host C boundary tests and synthetic DT parsing; no live hardware."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_platform_map_review as review

class PlatformPoolTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"real C compiler required")
    def test_pool_and_resource_bounds(self):
        src=r'''
#include <assert.h>
#include "m08_m085_reserved_pool_contract.h"
int main(void) {
    assert(m085_pool_bus_valid(0x10000,0x10000,65536,1));
    assert(m085_pool_bus_valid(0x7fff0000,0x7fff0000,65536,1));
    assert(!m085_pool_bus_valid(0x80000000,0x80000000,65536,1));
    assert(!m085_pool_bus_valid(0x10100,0x10100,65536,1));
    assert(!m085_pool_bus_valid(0x10000,0x20000,65536,1));
    assert(!m085_pool_bus_valid(0x10000,0x10000,4096,1));
    assert(!m085_pool_bus_valid(0x10000,0x10000,65536,0));
    assert(!m085_pool_bus_valid(0xffffffffffff0000ULL,0xffffffffffff0000ULL,65536,1));
    assert(m085_mmio_resource_valid(0xa4000000,4096));
    assert(!m085_mmio_resource_valid(0xa4001000,4096));
    assert(!m085_mmio_resource_valid(0xa4000000,8192));
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"test.c"
            f.write_text(src)
            exe=Path(d)/"test"
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-I",str(ROOT/"kernel"),str(f),"-o",str(exe)],check=True)
            subprocess.run([str(exe)],check=True)

    def test_dt_big_endian_and_missing_cells(self):
        nodes={"/":{"#address-cells":"00000002","#size-cells":"00000002"},
               "/memory@0":{"reg":"00000000000000000000000080000000"},
               "/reserved-memory":{"#address-cells":"00000002","#size-cells":"00000002","ranges":""},
               "/reserved-memory/pool@10000":{"reg":"00000000000100000000000000010000","no-map":""}}
        self.assertEqual(review.decode_reg(nodes,"/memory@0"),[[0,0x80000000]])
        self.assertEqual(review.decode_reg(nodes,"/reserved-memory/pool@10000"),[[65536,65536]])
        data={"schema":"m085-platform-observation-v1","model":"KV260","architecture":"aarch64",
              "scope":"READ_ONLY_NO_MMIO_NO_DMA_NO_PLATFORM_RELEASE","kernel_release":"6.8",
              "page_size":4096,"dt_nodes":nodes,"iomem":{"text":"00000000-00000000 : System RAM"},
              "headers":{},"iommu_groups":[],"platform_devices":[]}
        result=review.summarize(data)
        self.assertFalse(result["iomem_addresses_visible"])
        self.assertIsNone(result["proposed_pool_address"])
        self.assertFalse(result["physical_dma_allowed"])
        del nodes["/"]["#size-cells"]
        self.assertTrue(review.summarize(data)["dt_decode_issues"])

    def test_build_only_driver_and_readonly_capture(self):
        driver=(ROOT/"kernel/m08_m085_v12_pool_preflight.c").read_text()
        for token in ("m085_mmio_resource_valid","DMA_BIT_MASK(31)","of_reserved_mem_device_init_by_idx",
                      "device_iommu_mapped","m085_pool_bus_valid","0x00010002U"):
            self.assertIn(token,driver)
        for token in ("writel(","iowrite","module_param","remap_pfn_range"):
            self.assertNotIn(token,driver)
        probe=(ROOT/"scripts/m08_m085_platform_map_probe.py").read_text()
        for token in ("write_bytes(","write_text(","/dev/mem","subprocess."):
            self.assertNotIn(token,probe)
        subprocess.run(["bash","-n",str(ROOT/"scripts/run_m08_m085_platform_map_pc.sh")],check=True)
