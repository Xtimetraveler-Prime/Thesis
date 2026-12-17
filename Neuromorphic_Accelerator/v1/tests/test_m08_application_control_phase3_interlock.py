"""Standalone actual RTL study; no physical or CDC claim."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
REAL=shutil.which("iverilog") and shutil.which("vvp")


class LocalInterlockTests(unittest.TestCase):
    @unittest.skipUnless(REAL,"Icarus real RTL required")
    def test_fault_priority_debt_and_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"sim"
            subprocess.run(["iverilog","-g2012","-s","tb_m08_phase3_local_interlock",
                "-o",str(exe),str(RTL/"m08_phase3_local_interlock.v"),
                str(RTL/"tb_m08_phase3_local_interlock.sv")],check=True,timeout=30)
            r=subprocess.run(["vvp",str(exe)],capture_output=True,text=True,check=True,timeout=30)
            self.assertIn("M08_PHASE3_LOCAL_INTERLOCK_PASS fault_cases=44 invisible_pulse=1",r.stdout)

if __name__=="__main__":unittest.main()
