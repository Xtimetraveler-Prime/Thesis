"""Actual portable C owner runtime and provider, not native TF-A/Linux."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]


class OptionBHostProviderTests(unittest.TestCase):
    def test_real_c_sources(self):
        cc=shutil.which("cc")
        self.assertTrue(cc,"real C compiler required")
        for name,inc,marker in (
            ("m08_option_b_provider_test.c","firmware/tfa2025_2","M08_OPTION_B_PROVIDER_PASS layouts=3 negatives="),
            ("m08_option_b_runtime_test.c","kernel","M08_OPTION_B_HOST_RUNTIME_PASS geometries=2 negatives=4"),
        ):
            with self.subTest(name=name),tempfile.TemporaryDirectory() as tmp:
                exe=Path(tmp)/"test"
                c=subprocess.run([cc,"-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                    "-I",str(ROOT/inc),str(ROOT/"tests"/name),"-o",str(exe)],
                    capture_output=True,text=True,timeout=30)
                self.assertEqual(c.returncode,0,c.stdout+c.stderr)
                x=subprocess.run([str(exe)],capture_output=True,text=True,timeout=20)
                self.assertEqual(x.returncode,0,x.stdout+x.stderr)
                self.assertIn(marker,x.stdout)
                print(x.stdout,end="")

    def test_health_sequence_unchanged(self):
        fw=ROOT/"firmware/tfa2025_2"
        old=(fw/"m08_application_provider.h").read_text()
        new=(fw/"m08_option_b_provider.h").read_text().replace("nbo_","nps_").replace("NBO_","NPS_")
        def health(s):return s[s.index("static inline int nps_health"):s.index("static inline int nps_owner")]
        self.assertEqual(health(old),health(new))
        self.assertIn("0xc2002002",new)
        self.assertIn("0x314f424e",new)
        self.assertIn("0x4e424f01",new)


if __name__=="__main__":unittest.main()
