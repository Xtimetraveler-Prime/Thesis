"""Boot candidate and compile-only scope; native board build is separate."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import os
ROOT=Path(__file__).resolve().parents[1]
K=ROOT/"kernel"
S=ROOT/"scripts"

class BootPoolTests(unittest.TestCase):
    def test_boot_range_and_no_device(self):
        d=(K/"m08_m085_boot_pool_candidate.dts").read_text()
        self.assertIn("alloc-ranges = <0x0 0x01000000 0x0 0x7ef00000>",d)
        self.assertEqual(0x01000000+0x7ef00000,0x7ff00000)
        self.assertIn("size = <0x0 0x10000>",d)
        self.assertIn("alignment = <0x0 0x10000>",d)
        self.assertIn("no-map;",d)
        self.assertNotIn("reg =",d)
        self.assertNotIn("memory-region =",d)
        self.assertNotIn("a4000000",d.lower())
    def test_compiled_artifact_cannot_register(self):
        d=(K/"m08_m085_v12_pool_preflight.c").read_text()
        self.assertIn("m085_v12_driver __used",d)
        self.assertIn("module_init(m085_build_only_init)",d)
        self.assertIn("return -EPERM;",d)
        self.assertNotIn("module_platform_driver(",d)
        self.assertNotIn("platform_driver_register(",d)
        self.assertIn("obj-m += m08_m085_v12_pool_preflight.o",(K/"Kbuild").read_text())
        for script in (K/"compile_m08_m085_v12_pc_or_board.sh",S/"run_m08_m085_boot_pool_offline_pc.sh"):
            subprocess.run(["bash","-n",str(script)],check=True)
    @unittest.skipUnless(all(shutil.which(t) for t in ("dtc","fdtget","fdtoverlay")),"real device-tree tools needed")
    def test_real_offline_overlay_and_wrong_map(self):
        base = """/dts-v1/;
/ { compatible = "xlnx,zynqmp-sk-kv260"; #address-cells = <2>; #size-cells = <2>;
memory@0 { device_type = "memory"; reg = <0 0 0 0x80000000 8 0 0 0x80000000>; };
reserved-memory { #address-cells = <2>; #size-cells = <2>; ranges;
pmu@7ff00000 { reg = <0 0x7ff00000 0 0x100000>; no-map; }; }; };
"""
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/"Thesis_Evidence/M08").mkdir(parents=True)
            f=p/"base.dts"; b=p/"base.dtb"
            f.write_text(base)
            subprocess.run(["dtc","-I","dts","-O","dtb","-o",str(b),str(f)],check=True)
            original=b.read_bytes()
            cmd=["bash",str(S/"run_m08_m085_boot_pool_offline_pc.sh"),str(b)]
            result=subprocess.run(cmd,env=dict(os.environ,HOME=tmp),capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn("NOT_DEPLOYED",result.stdout)
            self.assertEqual(b.read_bytes(),original)
            f.write_text(base.replace("0x7ff00000 0 0x100000","0x7fe00000 0 0x100000"))
            subprocess.run(["dtc","-I","dts","-O","dtb","-o",str(b),str(f)],check=True)
            result=subprocess.run(cmd,env=dict(os.environ,HOME=tmp),capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
