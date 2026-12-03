import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
import m08_m085_protected_dtb_review as d

@unittest.skipUnless(all(shutil.which(x) for x in ("dtc","fdtput")),"native FDT tools required")
class ProtectedDtbTests(unittest.TestCase):
    def test_actual_edit_and_overlap_rejection(self):
        source="""/dts-v1/;
/ { #address-cells=<2>; #size-cells=<2>;
    memory@0 { device_type="memory"; reg=<0 0 0 0x80000000>; };
    reserved-memory { #address-cells=<2>; #size-cells=<2>; ranges;
        m085-bl31@0 { reg=<0 0 0 0x200000>; no-map; };
        m085-ddr-pool@7fef0000 { reg=<0 0x7fef0000 0 0x10000>; no-map; compatible="shared-dma-pool"; };
    };
    axi { m085@a4000000 { status="disabled"; }; };
    cpus { cpu@1 { status="disabled"; }; cpu@2 { status="disabled"; }; cpu@3 { status="disabled"; }; };
    firmware { zynqmp-firmware { status="disabled"; }; };
    pwm-fan { compatible="pwm-fan"; status="okay"; };
};"""
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td); src=p/"in.dts"; raw=p/"in.dtb"; new=p/"new.dtb"
            src.write_text(source)
            subprocess.run(["dtc","-I","dts","-O","dtb","-o",str(raw),str(src)],check=True,capture_output=True)
            d.edit(raw.read_bytes(),new)
            nodes,res,cpu=d.parse(new.read_bytes())
            self.assertEqual(d.regs(nodes[d.GUARD]),[(0x7fe00000,0x7fef0000)])
            self.assertEqual(d.regs(nodes[d.POOL]),[(0x7fef0000,0x7ff00000)])
            self.assertEqual(nodes[d.FAN]["status"],b"disabled\0")
            with self.assertRaises(ValueError):d.expected_tree(new.read_bytes())
            src.write_text(source.replace("m085-bl31@0 { reg=<0 0 0 0x200000>","m085-bl31@7fe00000 { reg=<0 0x7fe00000 0 0x1000>"))
            subprocess.run(["dtc","-I","dts","-O","dtb","-o",str(raw),str(src)],check=True,capture_output=True)
            with self.assertRaisesRegex(ValueError,"overlaps"):d.expected_tree(raw.read_bytes())
