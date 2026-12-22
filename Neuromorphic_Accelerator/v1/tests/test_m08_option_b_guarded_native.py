"""Guarded route source closure and actual enabled native wrapper elaboration."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_guarded_native as n

class GuardedNativeTests(unittest.TestCase):
    def test_sources(self):
        for h in (32,1000):
            rtl,tcl,linux=n.sources(h)
            self.assertEqual(len(rtl),18)
            self.assertFalse(any(x.startswith("tb_") for x in rtl))
            self.assertIn("m08_option_b_pl_profile.v",rtl)
            self.assertIn(b"m08_option_b_pl_profile} {",tcl)
            self.assertNotIn(b"write_bitstream",tcl)
            self.assertNotIn(b"write_hw_platform",tcl)
            self.assertIn(b"abi=0x00020000",tcl)
            self.assertIn(b"option_b_profile_capture_v2",linux["m08_option_b_console_init.c"])
            self.assertIn(b"M08_OPTION_B_GUARDED_CAPTURE_BEGIN",linux["m08_option_b_console_init.c"])
            self.assertIn(b"APP_HIDDEN=="+str(h).encode()+b" && APP_TRACE==0",
                          linux["m08_option_b_guarded_owner.c"])
        with self.assertRaises(ValueError):
            n.sources(16)

    def test_route_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"result"
            good=("status=OFFLINE_NBO1_OPTION_B_GUARDED_ROUTE_ONLY\n"
                  "profile=NBO1_32_16_TRACE_GUARDED\ngeometry=32,16,1\nwindow_bytes=1048576\n"
                  "pool_base=0x7fe00000\nphysical_release=NO\nbitstream=NOT_CREATED\n"
                  "fan_request=ACTIVE_LOW_CONSTANT_ZERO\nabi=0x00020000\n")
            p.write_text(good)
            self.assertEqual(n.parse_route(p,32)["abi"],"0x00020000")
            for bad in (good.replace("0x00020000","0x00010000"),
                        good.replace("physical_release=NO","physical_release=YES"),
                        good+"abi=0x00020000\n"):
                p.write_text(bad)
                with self.assertRaises(ValueError):n.parse_route(p,32)
            p.write_text(good)
            with self.assertRaises(ValueError):n.parse_route(p,1000)

    @unittest.skipUnless(shutil.which("iverilog"),"real Icarus required")
    def test_enabled_native_elaboration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for h in (32,1000):
                rtl,_,_=n.sources(h)
                for name,raw in rtl.items():(root/name).write_bytes(raw)
                subprocess.run(["iverilog","-g2012","-s","m08_option_b_native_pspl_top",
                    "-Pm08_option_b_native_pspl_top.ENABLE_APPLICATION=1",
                    "-Pm08_option_b_native_pspl_top.TRACE=1",
                    f"-Pm08_option_b_native_pspl_top.HIDDEN={h}",
                    "-o",str(root/"sim"),*(str(root/x) for x in rtl)],check=True,timeout=60)
                print("M08_OPTION_B_GUARDED_NATIVE_TOP_ELABORATED",h)

if __name__=="__main__":unittest.main()
