"""Real host-compiled portable EL3 policy, synthetic platform callbacks only."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
CC=shutil.which("cc")

class FirmwareServiceTests(unittest.TestCase):
    @unittest.skipUnless(CC,"host C compiler required")
    def test_service_state_and_faults(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"fw"
            comp=subprocess.run([CC,"-std=c11","-Wall","-Wextra","-Werror",
                                 "-pedantic","-O2","-I",str(ROOT/"firmware"),
                                 str(ROOT/"tests/m08_m085_fw_service_test.c"),
                                 "-o",str(exe)],capture_output=True,text=True,timeout=30)
            self.assertEqual(comp.returncode,0,comp.stdout+comp.stderr)
            self.assertEqual(comp.stderr,"")
            result=subprocess.run([str(exe)],capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(result.stderr,"")
            self.assertIn("M085_FW_SERVICE_PASS cases=274",result.stdout)

    def test_no_deployable_firmware_or_address_proxy(self):
        s=(ROOT/"firmware/m08_m085_fw_service.h").read_text()
        for tok in ("M085_FW_CAP 0x40U","M085_FW_INITIAL 0x4bU",
                    "M085_FW_REVOKED_STATUS 0x42U","M085_FW_LIVE_PREGRANT 0x6bU",
                    "M085_FW_LIVE_GRANTED 0x73U","s->ops->command(s->ctx,1)",
                    "s->ops->command(s->ctx,2)","s->published|=",
                    "s->generation|=","caller_ok!=1","s->ops!=ops || s->ctx!=ctx"):
            self.assertIn(tok,s)
        for tok in ("mmio_write_32(", "mmio_read_32(", "SMC_RET", "custom_smc_handler(",
                    "arm_smccc_smc(", "unlock)("):
            self.assertNotIn(tok,s)
        self.assertIn("publication_seen<=1;",(ROOT/"rtl/m08/m08_m085_normal_control_bridge.v").read_text())
        self.assertIn(".EXPOSURE_STATUS(1)",(ROOT/"rtl/m08/m08_m085_hpm_control_candidate.v").read_text())
        self.assertIn("EXPOSURE_STATUS=0",(ROOT/"rtl/m08/m08_m085_secure_authority.v").read_text())
