"""Real offline merge and mutation rejection; source-only kernel probe guard."""
import sys
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_static_pool_review as review
class StaticPoolTests(unittest.TestCase):
    @unittest.skipUnless(all(shutil.which(x) for x in ("dtc","fdtoverlay","fdtput")),"real DT tools required")
    def test_static_pool_and_exact_device(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/"stock.dts").write_text('/dts-v1/; / { model="ZynqMP KV260 revB"; #address-cells=<2>; #size-cells=<2>; memory@0 {reg=<0 0 0 0x80000000 8 0 0 0x80000000>;}; reserved-memory {#address-cells=<2>; #size-cells=<2>; ranges; pmu@7ff00000 {reg=<0 0x7ff00000 0 0x100000>;no-map;};}; axi: axi {#address-cells=<2>; #size-cells=<2>; ranges; iommu@fd800000 {reg=<0 0xfd800000 0 0x20000>; status="disabled";};};};')
            a=p/"a.dtb"; b=p/"b.dtb"; o=p/"o.dtbo"
            subprocess.run(["dtc","-@","-I","dts","-O","dtb","-o",str(a),str(p/"stock.dts")],check=True)
            subprocess.run(["dtc","-@","-I","dts","-O","dtb","-o",str(o),str(ROOT/"kernel/m08_m085_static_pool_candidate.dts")],check=True)
            subprocess.run(["fdtoverlay","-i",str(a),"-o",str(b),str(o)],check=True)
            self.assertEqual(review.compare(a,b,False)["physical_base"],0x7fef0000)
            self.assertFalse(review.live(b)["physical_dma_allowed"])
            subprocess.run(["fdtput","-t","s",str(b),review.DEV,"compatible","generic-uio"],check=True)
            with self.assertRaises(ValueError):review.compare(a,b,False)
    def test_probe_never_exposes_dma_handle(self):
        s=(ROOT/"kernel/m08_m085_pool_check.c").read_text()
        for x in ("dev->dma_mem","dma_alloc_coherent","m085_pool_bus_valid","dma_free_coherent","of_reserved_mem_device_release","platform_driver_probe","M085_POOL_CHECK_PASS_CPU_ONLY_NEVER_EXPOSED_TO_PL"):
            self.assertIn(x,s)
        for x in ("writel(","readl(","ioremap(","remap_pfn_range","MODULE_DEVICE_TABLE("):
            self.assertNotIn(x,s)
        for rel in ("scripts/run_m08_m085_static_pool_pc.sh","scripts/m08_m085_static_pool_board.sh","kernel/compile_m08_m085_pool_check_board.sh"):
            subprocess.run(["bash","-n",str(ROOT/rel)],check=True)
        board=(ROOT/"scripts/m08_m085_static_pool_board.sh").read_text()
        for x in ("--stage-owner-confirmed-sd-recovery","--observe","dynamic-override.backup.dtb","cmp","m085-ddr-pool@7fef0000"):
            self.assertIn(x,board)
        for x in ("insmod ","rmmod ","sudo reboot","program_hw_devices"):
            self.assertNotIn(x,board)

    def test_reserved_iomem_merged_and_split(self):
        for good in (
            "00000000-7feeffff : System RAM\n7fef0000-7fffffff : reserved\n",
            "7fef0000-7fefffff : reserved\n7ff00000-7fffffff : reserved\n",
            "7fef0000-7fffffff : reserved\n  7fef0000-7fefffff : reserved\n",
        ):
            self.assertEqual(review.reservation_iomem(good)["physical_base"],0x7fef0000)
        for bad in ("00000000-00000000 : System RAM\n",
                    "7fef0000-7fefffff : reserved\n",
                    "7fef0000-7ffffffe : reserved\n",
                    "7fee0000-7fffffff : reserved\n",
                    "7fef0000-7fffffff : reserved\n00000000-7fefffff : System RAM\n",
                    "7fef0000-7fffffff : reserved\n  7fef0000-7fef000f : another device\n",
                    "7fef0000-7feffffe : reserved\n7ff00000-7fffffff : reserved\n"):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                review.reservation_iomem(bad)
