"""Actual secure/normal HPM route, retained AXI mover, resident scheduler."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from test_m08_application_bulk_transport import config_fixture, fmt, vectors

ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"


class ApplicationHPMTests(unittest.TestCase):
    def run_rtl(self, hidden, lanes, trace, frames, negative=False, enable=True):
        self.assertTrue(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
        layout=fmt.Layout(hidden,lanes,trace)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);vf=d/"vectors.hex";cf=d/"config.hex";exe=d/"sim"
            vf.write_text("\n".join(vectors(hidden,frames))+"\n")
            cf.write_text("\n".join(f"{int.from_bytes(p,'little'):0512x}" for p in config_fixture(layout))+"\n")
            top="tb_m08_application_hpm_control"
            cmd=["iverilog","-g2012","-s",top,"-o",str(exe)]
            for key,val in (("HIDDEN",hidden),("LANES",lanes),("TRACE",int(trace)),("FRAMES",frames),
                            ("NEGATIVE",int(negative)),("ENABLE",int(enable))):
                cmd+=["-P",f"{top}.{key}={val}"]
            cmd.extend(str(RTL/n) for n in ("m08_m085_normal_control_bridge.v","m08_application_secure_authority.v",
                "m08_m085_axi_retained_observer.v","m08_m085_axi128_retained_page_engine.v",
                "m08_application_resident_scheduler.v","m08_application_bulk_transport.v",
                "m08_application_control.v","m08_application_hpm_control.v","tb_m08_application_hpm_control.sv"))
            result=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            result=subprocess.run(["vvp",str(exe),f"+vectors={vf}",f"+config={cf}"],
                                  capture_output=True,text=True,timeout=90)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            if not enable:
                self.assertIn("M08_APPLICATION_HPM_DISABLED_PASS",result.stdout)
            else:
                g=layout.groups
                reads=frames*(sum((layout.rows(i)+6)//7 for i in range(g))+g+26*2*g)
                writes=frames*27*g
                self.assertIn(f"M08_APPLICATION_HPM_PARITY_PASS hidden={hidden} lanes={lanes} trace={int(trace)} "
                    f"frames={frames} ticks={frames*26} updates={frames*26*(hidden+10)} commands={frames*27} "
                    f"reads={reads} writes={writes} bytes={256*(reads+writes)}",result.stdout)
                if negative:
                    self.assertIn("M08_APPLICATION_HPM_NEGATIVE_PASS cases=15",result.stdout)
            print(result.stdout)

    def test_track_a_hpm_and_faults(self):
        self.run_rtl(32,8,True,2,negative=True)

    def test_track_b_hpm_compact(self):
        self.run_rtl(1000,16,False,1)

    def test_disabled(self):
        self.run_rtl(32,8,True,1,enable=False)
