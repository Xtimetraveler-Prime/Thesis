"""Real C execution and fail-closed benchmark transcript parsing."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_overhead as b

def fixture():
    return "\n".join(["MODEL 32 11816 2 1690 2453 26980 1"]+
        [f"PAIR 32 {i} {i%2} 1000 {1000+i%2-1} 1100 1200 2 1690 2453 785"
         for i in range(b.PAIRS)]+[f"CAL 32 {i} 10" for i in range(b.CAL)]+
        ["M08_OPTION_B_OVERHEAD_MODEL_PASS hidden=32 pairs=128"])

class OverheadTests(unittest.TestCase):
    def test_actual(self):
        result=b.run()
        self.assertEqual(set(result["geometries"]),{"32","1000"})
        self.assertFalse(result["actual_KV260_timing"])
        for v in result["geometries"].values():
            self.assertEqual(v["paired_service_delta_ns"]["n"],128)
            self.assertEqual(v["model_extra_service_ns"],11816)
            self.assertTrue(v["model_deadline_negative_fail_closed"])
            self.assertEqual(v["by_order"]["baseline_first"]["n"],64)
            self.assertEqual(v["by_order"]["profile_first"]["n"],64)

    def test_transcript(self):
        raw=fixture();r=b.parse(raw,32)
        self.assertEqual(r["paired_service_delta_ns"]["median"],-.5)
        for bad in (raw.replace("MODEL 32 11816","MODEL 32 11815"),
                    raw.replace("PAIR 32 1 1","PAIR 32 1 0"),
                    raw.replace(" 2 1690 2453 785"," 2 1689 2453 785"),
                    raw.replace("CAL 32 0 10","CAL 32 0 -1"),
                    raw.rsplit("\n",1)[0]):
            with self.assertRaises(ValueError):
                b.parse(bad,32)

if __name__=="__main__":
    unittest.main()
