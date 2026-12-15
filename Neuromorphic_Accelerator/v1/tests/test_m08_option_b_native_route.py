"""Actual native top elaboration and route-only source boundary."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_native_route as route


class NativeRouteTests(unittest.TestCase):
    def test_native_route_source(self):
        src=(ROOT/route.SCRIPT).read_text()
        self.assertIn("route_design",src)
        self.assertNotIn("write_bitstream",src)
        self.assertNotIn("write_hw_platform",src)
        self.assertIn("m08_option_b_native_pspl_top",src)
        for name in route.INPUTS:self.assertTrue((ROOT/name).is_file(),name)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"result"
            p.write_text("status=OFFLINE_NBO1_OPTION_B_ROUTE_ONLY\nprofile=NBO1_32_16_TRACE\n"
                "geometry=32,16,1\nwindow_bytes=1048576\npool_base=0x7fe00000\n"
                "physical_release=NO\nbitstream=NOT_CREATED\nfan_request=ACTIVE_LOW_CONSTANT_ZERO\n")
            self.assertEqual(route.parse_route(p,32)["geometry"],"32,16,1")
            with self.assertRaises(ValueError):route.parse_route(p,1000)

    @unittest.skipUnless(shutil.which("iverilog"),"real Icarus required")
    def test_actual_top_elaboration(self):
        with tempfile.TemporaryDirectory() as tmp:
            for hidden in (32,1000):
                c=subprocess.run(["iverilog","-g2012","-s","m08_option_b_native_pspl_top",
                    "-Pm08_option_b_native_pspl_top.ENABLE_APPLICATION=1",
                    f"-Pm08_option_b_native_pspl_top.HIDDEN={hidden}",
                    "-o",str(Path(tmp)/"sim"),*(str(ROOT/n) for n in route.SOURCES)],
                    capture_output=True,text=True,timeout=60)
                self.assertEqual(c.returncode,0,c.stdout+c.stderr)
                print("M08_OPTION_B_NATIVE_TOP_ELABORATED",hidden)


if __name__=="__main__":unittest.main()
