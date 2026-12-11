"""Trace-off native source integration; actual top RTL, synthetic route reports, no vendor."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_m08_application_native_route as original

sys.path.insert(0,str(original.ROOT/"scripts"))
import m08_application_track_a_trace_off_native as n


class NativeTraceOffTests(unittest.TestCase):
    def compile(self,tmp,enable):
        tb=Path(tmp)/"tb.sv";tb.write_text(original.fixture())
        top=Path(tmp)/Path(n.profile.TOP).name
        top.write_bytes(n.profile.live_top((n.ROOT/n.profile.TOP).read_bytes()))
        exe=Path(tmp)/"sim"
        cmd=["iverilog","-g2012","-s","tb_nps1_native_route","-P",
             f"tb_nps1_native_route.ENABLE={enable}","-P","tb_nps1_native_route.TRACE=0","-o",str(exe),
             *[str(top if s==n.profile.TOP else n.ROOT/s) for s in n.route.SOURCES],str(tb)]
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        return exe

    def test_real_native_top_live_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            io=original.RTLBackend(self.compile(tmp,1))
            try:
                net=original.network(32)
                rt=original.host.Runtime(io,net,original.fmt.Layout(32,8,False))
                for pixels in (bytes((i*29)%256 for i in range(784)),bytes(784)):
                    result=rt.run(pixels,capture=True)
                    original.compare(result,net,pixels,False)
                    self.assertEqual(result.completed_commands,27)
                    self.assertEqual(result.axi_bytes,125696)
                io.finish()
            finally:io.close()
        print("M08_TRACK_A_TRACE_OFF_NATIVE_TOP_RTL_PASS")

    def test_native_top_faults(self):
        with tempfile.TemporaryDirectory() as tmp:
            io=original.RTLBackend(self.compile(tmp,1))
            try:
                runtime=original.host.Runtime(io,original.network(32),original.fmt.Layout(32,8,False))
                io.ok("X")
                with self.assertRaises((original.host.SessionError,RuntimeError)):
                    runtime.run(bytes(784))
                self.assertTrue(runtime.failed and io.terminal)
                self.assertEqual(io.launches,1)
            finally:io.close()
        with tempfile.TemporaryDirectory() as tmp:
            r=subprocess.run(["vvp",str(self.compile(tmp,0))],capture_output=True,text=True,timeout=20)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertIn("M08_APPLICATION_NATIVE_ROUTE_DENY_PASS",r.stdout)

    def test_route_source_and_report(self):
        raw=(n.ROOT/n.route.SCRIPT).read_bytes()
        derived=n.route_tcl(raw)
        self.assertEqual(derived.replace(b"profile=NPS1_TRACK_A_32_8_LIVE",b"profile=NPS1_TRACK_A_32_8_TRACE")
                         .replace(b"geometry=32,8,0",b"geometry=32,8,1"),raw)
        for x in (b"write_bitstream",b"write_hw_platform",b"open_hw_manager"):
            self.assertNotIn(x,derived)
        with self.assertRaises(ValueError):n.route_tcl(raw+b"\n")
        report=b"""status=OFFLINE_NPS1_APPLICATION_ROUTE_ONLY
profile=NPS1_TRACK_A_32_8_LIVE
geometry=32,8,0
window_bytes=4608
pool_base=0x7fe00000
physical_release=NO
bitstream=NOT_CREATED
fan_request=ACTIVE_LOW_CONSTANT_ZERO
register_timing_nonnegative=1
global_timing_nonnegative=1
pl0_period_ns=10.000
register_setup_slack_ns=1.1
register_hold_slack_ns=0.01
global_setup_slack_ns=1.1
global_hold_slack_ns=0.01
"""
        self.assertEqual(n.parse_route(report)["geometry"],"32,8,0")
        for a,b in ((b"32,8,0",b"32,8,1"),(b"10.000",b"9.0"),(b"0.01",b"-0.01"),
                    (b"0.01",b"nan"),(b"physical_release=NO",b"physical_release=YES")):
            with self.subTest(a=a),self.assertRaises(ValueError):n.parse_route(report.replace(a,b))
        with self.assertRaises(ValueError):n.parse_route(report+b"geometry=32,8,0\n")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/"receipt").mkdir();(p/"bad.bit").write_bytes(b"x")
            with self.assertRaises(ValueError):n.route_evidence(p,p/"receipt")

    def test_linux_overlay_only_two_files_and_archive_refusal(self):
        raw=(n.ROOT/n.profile.OWNER).read_bytes()
        old=n.recovery.scheduled_owner(n.profile.population.timed_owner(raw))
        new=n.profile.live_owner(raw)
        d={"effective/"+n.OWNER:old,"effective/"+n.HEADER_PATH:b"#define APP_TRACE 1U\n",
           "effective/review/unchanged":b"unchanged"}
        files={n.profile.OWNER:new,n.HEADER:b"#define APP_TRACE 0U\n"}
        overlay=n.linux_overlay(d,files)
        self.assertEqual(overlay,{n.OWNER:new,n.HEADER_PATH:files[n.HEADER],"review/unchanged":b"unchanged"})
        for key in files:
            bad=dict(files);bad[key]+=b"\n"
            with self.assertRaises(ValueError):n.linux_overlay(d,bad)
        with patch.object(n.q,"records") as records:
            with self.assertRaises(ValueError):n.baseline(b"wrong")
            records.assert_not_called()


if __name__=="__main__":
    unittest.main()
