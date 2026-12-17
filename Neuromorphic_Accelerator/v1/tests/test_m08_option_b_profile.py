"""PC-only source/profile regression. No native build or board access."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]

class OptionBProfileTests(unittest.TestCase):
    def test_projection(self):
        runtime=(ROOT/"kernel/m08_option_b_runtime.h").read_text()
        candidate=(ROOT/"kernel/m08_option_b_profile.h").read_text()
        base=runtime[runtime.index("static inline int nb_run("):runtime.rindex("#endif")].strip()
        derived=candidate[candidate.index("static inline int nbp_run("):candidate.index("static inline int nbp_finish(")].strip()
        derived=derived.replace("nbp_run(struct nb_profile *p,struct nb_session *s,", "nb_run(struct nb_session *s,")
        for op in ("live","expect","write","wait","read"):
            derived=derived.replace("nbp_"+op+"(p,s,", "nb_"+op+"(s,").replace("nbp_"+op+"(p,s)", "nb_"+op+"(s)")
        derived=derived.replace("nbp_encode(p,pixels,", "nb_encode(pixels,")
        self.assertEqual(base,derived)

    def test_actual_c(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"profile"
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                "-I",str(ROOT/"kernel"),str(ROOT/"tests/m08_option_b_profile_runtime_test.c"),"-o",str(exe)],check=True,timeout=30)
            r=subprocess.run([str(exe)],capture_output=True,text=True,check=True,timeout=30)
            self.assertIn("M08_OPTION_B_PROFILE_RUNTIME_PASS geometries=2 frames=16 negatives=8",r.stdout)
            print(r.stdout,end="")

if __name__=="__main__":
    unittest.main()
