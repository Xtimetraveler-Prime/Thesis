"""Phase 2C expanded transient study and immutable Phase 2B evidence inputs."""
from pathlib import Path
import re
import hashlib
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_phase2 as p

class Phase2CTransientTests(unittest.TestCase):
    def compile_run(self,src,tmp,defines=()):
        exe=tmp/(src+".out")
        proc=subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
            *defines,"-I",str(tmp),"-I",str(ROOT/"firmware/tfa2025_2"),
            "-I",str(ROOT/"firmware/boot"),str(ROOT/"tests"/src),"-o",str(exe)],
            capture_output=True,text=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        proc=subprocess.run([str(exe)],capture_output=True,text=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        print(proc.stdout,end="")
        return proc.stdout

    def test_actual_provider_differential(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp)
            src="m08_application_control_phase2c_transient_test.c"
            a=self.compile_run(src,t,("-DEXPECT_CHECKS=96",))
            (t/"m08_application_provider.h").write_bytes(p.provider((ROOT/p.PROVIDER).read_bytes()))
            b=self.compile_run(src,t,("-DEXPECT_CHECKS=49","-DM08_PHASE2_TEST_ONLY=1"))
            self.assertIn("checks=96 actions=48 sticky=48 injected=384 transient_detected=1",a)
            self.assertIn("checks=49 actions=48 sticky=48 injected=196 transient_detected=0",b)
            self.assertIn("M08_PHASE2C_TRANSIENT_C omitted_slots=47 detected=47",a)
            self.assertIn("M08_PHASE2C_TRANSIENT_C omitted_slots=47 detected=0",b)
            self.assertEqual(re.search(r"TRACE ([0-9a-f]+)",a)[1],
                             re.search(r"TRACE ([0-9a-f]+)",b)[1])

    def test_accepted_phase2_test_blobs_unchanged(self):
        # These historical tests are part of the accepted native and physical
        # package input ledgers. Extend coverage in a separate file instead.
        expected = {
            "m08_application_control_phase2_test.c": "7168194444bf15b9fb7de835f26ed2966ab7beef",
            "test_m08_application_control_phase2.py": "d604b23807f74661827bb3b2575f34e4baf7bfc8",
        }
        for name, sha in expected.items():
            data = (ROOT/"tests"/name).read_bytes()
            self.assertEqual(hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest(),
                             sha, name)


if __name__=="__main__":unittest.main()
