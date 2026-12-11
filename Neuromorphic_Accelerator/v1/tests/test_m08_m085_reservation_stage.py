"""Source guards and log decoding; no reboot or hardware in CI."""
import sys
import subprocess
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_reserved_boot_probe as probe
class ReservationStageTests(unittest.TestCase):
    def test_v68_pool_creation_named_init(self):
        log="[0.01] Reserved memory: created DMA memory pool at 0x0000000060000000, size 0 MiB\n[0.01] OF: reserved mem: initialized node m085-ddr-pool, compatible id shared-dma-pool"
        self.assertEqual(probe.decode(log,"")["physical_base"],0x60000000)
        with self.assertRaises(ValueError):probe.decode(log.replace("m085-ddr-pool","other"),"")
        with self.assertRaises(ValueError):probe.decode(log+"\nfailed m085-ddr-pool","")
    def test_staging_source_guards(self):
        s=ROOT/"scripts/m08_m085_stage_reserved_boot.sh"
        subprocess.run(["bash","-n",str(s)],check=True)
        for token in ("--owner-confirmed-sd-recovery","/dev/mmcblk1p1 vfat","mv -nT","Existing override: STOP",probe.OVERRIDE_SHA):
            self.assertIn(token,s.read_text())
        self.assertNotIn("sudo reboot",s.read_text())
