"""Compile original and study; test actual C callbacks and exact read trace."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_control_phase2 as p

class Phase2ControlTests(unittest.TestCase):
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
            src="m08_application_control_phase2_test.c"
            a=self.compile_run(src,t,("-DEXPECT_CHECKS=96",))
            (t/"m08_application_provider.h").write_bytes(p.provider((ROOT/p.PROVIDER).read_bytes()))
            b=self.compile_run(src,t,("-DEXPECT_CHECKS=49","-DM08_PHASE2_TEST_ONLY=1"))
            self.assertIn("checks=96 actions=48 sticky=48 injected=384 transient_detected=1",a)
            self.assertIn("checks=49 actions=48 sticky=48 injected=196 transient_detected=0",b)
            self.assertIn("M08_PHASE2C_TRANSIENT_C omitted_slots=47 detected=47",a)
            self.assertIn("M08_PHASE2C_TRANSIENT_C omitted_slots=47 detected=0",b)
            self.assertEqual(re.search(r"TRACE ([0-9a-f]+)",a)[1],
                             re.search(r"TRACE ([0-9a-f]+)",b)[1])

    def test_pmu_read_equivalence(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);(t/"final_record.inc").write_bytes(p.pmu_record())
            self.assertIn("M08_PHASE2_PMU_RECORD_PASS reads=35 mismatch_positions=35",
                self.compile_run("m08_application_control_phase2_pmu_test.c",t))

    def test_exact_source_and_pmu_adapter(self):
        raw=(ROOT/p.PROVIDER).read_bytes()
        out=p.provider(raw)
        self.assertIn(b"#error",out)
        self.assertEqual(out.count(b"s->state!=NPS_ARMED && !nps_lifetime(s)"),3)
        self.assertIn(b"!nps_read(s,M085_PROBE_STATUS,&v) || !nps_lifetime(s)",out)
        with self.assertRaises(ValueError):p.provider(raw+b"\n")
        patch=(ROOT/p.PMU_PATCH).read_bytes()
        a=p.pmu_adapter(patch)
        self.assertIn(b"M085Test3FinalRecordFast()",a)
        self.assertIn(b"m085_t3_request(&M085Test3Lifetime,1U,M085Test3Ready()",a)
        self.assertIn(b"m085_t3_observe(&M085Test3Lifetime,M085_T3_EVENT,event)",a)
        self.assertIn(b"XPfw_IpiWriteResponse",a)
        self.assertEqual(p.pmu_record().count(b"XPfw_Read32("),35)
        with self.assertRaises(ValueError):p.pmu_adapter(patch+b"\n")

    def test_unaccepted_original_and_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"fake";f.write_bytes(b"bad")
            with self.assertRaises(ValueError):p.candidate(f)
        m=p.model()
        self.assertEqual(m["study_population_exchanges"],5469184)
        self.assertFalse(m["measured_speedup"])
        self.assertGreater(m["modeled_speedup"],1.8)
        self.assertLess(m["modeled_speedup"],2.0)

if __name__=="__main__":unittest.main()
