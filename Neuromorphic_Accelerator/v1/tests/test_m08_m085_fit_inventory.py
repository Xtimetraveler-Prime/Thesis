"""Real mkimage/dumpimage fixture: not actual board boot evidence."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts/m08_m085_fit_inventory.py"
class FitInventoryTests(unittest.TestCase):
    def test_capture_is_readonly(self):
        s=(ROOT/"scripts/run_m08_m085_fit_inventory_pc.sh").read_text()
        self.assertIn('sha256sum image.fit boot.scr.uimg',s)
        self.assertIn('cmp "$D/03_remote_before.txt" "$D/04_remote_after.txt"',s)
        self.assertNotIn("flash-kernel",s)
        self.assertNotIn("sudo",s)
        subprocess.run(["bash","-n",str(ROOT/"scripts/run_m08_m085_fit_inventory_pc.sh")],check=True)
    @unittest.skipUnless(all(shutil.which(x) for x in ("mkimage","dumpimage","dtc","fdtget")),"real U-Boot and DT tools required")
    def test_real_fit_extraction_and_crc_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"a.dts").write_text('/dts-v1/; / { model="KV260 test"; compatible="xlnx,kv260"; };')
            subprocess.run(["dtc","-I","dts","-O","dtb","-o","a.dtb","a.dts"],cwd=p,check=True)
            (p/"kernel.bin").write_bytes(b"fixture only")
            (p/"image.its").write_text('''/dts-v1/;
/ { description = "fixture"; #address-cells = <1>;
images {
kernel-1 { description="fixture kernel"; data=/incbin/("kernel.bin"); type="kernel"; arch="arm64"; os="linux"; compression="none"; load=<0>; entry=<0>; hash-1 { algo="sha256"; }; };
fdt-1 { description="fixture DT"; data=/incbin/("a.dtb"); type="flat_dt"; arch="arm64"; compression="none"; hash-1 { algo="sha256"; }; };
};
configurations { default="conf-1"; conf-1 { description="fixture"; kernel="kernel-1"; fdt="fdt-1"; }; }; };
''')
            (p/"boot.txt").write_text("bootm ${loadaddr}#conf-1\n")
            subprocess.run(["mkimage","-f","image.its","image.fit"],cwd=p,check=True,capture_output=True)
            subprocess.run(["mkimage","-A","arm64","-T","script","-C","none","-d","boot.txt","boot.scr.uimg"],cwd=p,check=True,capture_output=True)
            out=p/"out";out.mkdir()
            cmd=[sys.executable,str(SCRIPT),"--fit",str(p/"image.fit"),"--boot-script",str(p/"boot.scr.uimg"),"--output",str(out)]
            r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            j=json.loads((out/"inventory.json").read_text())
            self.assertEqual(j["fit"]["configurations"]["conf-1"]["fdt"],"fdt-1")
            self.assertTrue(j["fit"]["images"]["fdt-1"]["hash_checks"][0]["verified"])
            self.assertEqual((out/"fit"/"001_fdt-1.dtb").read_bytes(),(p/"a.dtb").read_bytes())
            self.assertIsNone(j["selected_dtb"])
            self.assertFalse(j["boot_deployment_authorized"])
            b=bytearray((p/"boot.scr.uimg").read_bytes());b[72]^=1
            (p/"boot.scr.uimg").write_bytes(b)
            out=p/"bad";out.mkdir()
            cmd[-1]=str(out)
            r=subprocess.run(cmd,capture_output=True,text=True)
            self.assertNotEqual(r.returncode,0)
            self.assertIn("CRC mismatch",r.stderr)
