"""Source and real portable C evidence; no native or physical work."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_phase3_eligibility as p


class EligibilityTests(unittest.TestCase):
    def test_source_pins_and_all_slots(self):
        r=p.report()
        self.assertEqual(len(r["logical_slots"]),96)
        for i,a in enumerate(p.study.prior.ACTIONS):
            pre,post=r["logical_slots"][2*i:2*i+2]
            self.assertEqual((pre["action"],post["action"]),(a.name,a.name))
            self.assertEqual((pre["side"],post["side"]),("before","after"))
            self.assertEqual((pre["actions_completed_at_failure"],post["actions_completed_at_failure"]),(i,i+1))
        self.assertTrue(all(x["retained"] and not x["removed"] for x in r["logical_slots"]))
        self.assertEqual(r["logical_single_omission"],dict(baseline_denies=4128,single_omission_admits=4128))
        self.assertEqual(r["removed_observations_authorized"],0)
        self.assertFalse(r["phase3f_native_measurement_justified"])
        self.assertFalse(r["native_or_physical_authorized"])

    def test_actual_c_every_single_omission_both_tracks(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"eligibility"
            r=subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                "-I",str(ROOT/"firmware/tfa2025_2"),"-I",str(ROOT/"firmware/boot"),
                str(ROOT/"tests/m08_application_control_phase3_eligibility_test.c"),"-o",str(exe)],
                capture_output=True,text=True,timeout=30)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            r=subprocess.run([str(exe)],capture_output=True,text=True,timeout=30)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertEqual(r.stdout,"M08_PHASE3_SINGLE_OMISSION_C_PASS healthy=2 detected=192 missed=192 slots=96 tracks=2\n")
            print(r.stdout,end="")


if __name__=="__main__":unittest.main()
