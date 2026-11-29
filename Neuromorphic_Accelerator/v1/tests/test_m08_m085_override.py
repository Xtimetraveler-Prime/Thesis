"""Semantic comparison with real dtc/fdtoverlay and reservation log parser."""
import importlib.util
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(n):
    spec=importlib.util.spec_from_file_location(n,ROOT/"scripts"/(n+".py"))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
diff=load("m08_m085_override_diff")
probe=load("m08_m085_reserved_boot_probe")
class OverrideTests(unittest.TestCase):
    def test_boot_log_range_and_ambiguity(self):
        log="[ 0.0] OF: reserved mem: 0x0000000070000000..0x000000007000ffff (64 KiB) nomap non-reusable m085-ddr-pool"
        r=probe.decode(log,"70000000-7000ffff : reserved\n")
        self.assertEqual(r["physical_base"],0x70000000)
        self.assertFalse(r["physical_dma_allowed"])
        for bad in ("",log.replace("70000000","7ff00000").replace("7000ffff","7ff0ffff"),
                    log+"\n"+log.replace("70000000","60000000").replace("7000ffff","6000ffff")):
            with self.assertRaises(ValueError):probe.decode(bad,"")
    @unittest.skipUnless(all(shutil.which(x) for x in ("dtc","fdtoverlay","fdtput")),"real DT tools needed")
    def test_only_expected_node_allowed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"a.dts").write_text('/dts-v1/; / { #address-cells=<2>; #size-cells=<2>; model="KV260"; reserved-memory { #address-cells=<2>; #size-cells=<2>; ranges; pmu@7ff00000 {reg=<0 0x7ff00000 0 0x100000>; no-map;}; }; test: test {status="okay";}; };')
            a=p/"a.dtb"; b=p/"b.dtb"; o=p/"o.dtbo"
            subprocess.run(["dtc","-@","-I","dts","-O","dtb","-o",str(a),str(p/"a.dts")],check=True)
            subprocess.run(["dtc","-@","-I","dts","-O","dtb","-o",str(o),str(ROOT/"kernel/m08_m085_boot_pool_candidate.dts")],check=True)
            subprocess.run(["fdtoverlay","-i",str(a),"-o",str(b),str(o)],check=True)
            self.assertEqual(diff.compare(a,b,False)["pool_bytes"],65536)
            with self.assertRaises(ValueError):diff.compare(a,b)
            subprocess.run(["fdtput","-t","s",str(b),"/test","status","disabled"],check=True)
            with self.assertRaises(ValueError):diff.compare(a,b,False)
    def test_runner_syntax_and_readonly(self):
        s=ROOT/"scripts/run_m08_m085_override_candidate_pc.sh"
        subprocess.run(["bash","-n",str(s)],check=True)
        self.assertNotIn("ssh ",s.read_text())
        self.assertNotIn("sudo ",s.read_text())
