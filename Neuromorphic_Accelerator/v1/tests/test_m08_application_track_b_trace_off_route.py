"""Distinct trace-off route admission, synthetic refusals only; no Vivado."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_track_b_trace_off_route as r


class TraceOffRouteTests(unittest.TestCase):
    def test_wrong_archive_never_reaches_review_or_vendor(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"out";out.mkdir()
            source=Path(tmp)/"fake.tar.gz";source.write_bytes(b"wrong original")
            with patch.object(r.q,"current_revision",return_value=r.LINUX_REV), \
                 patch.object(r.review,"review_archive") as review, patch.object(r,"run") as vendor:
                self.assertEqual(r.route(out,source),1)
                review.assert_not_called()
                vendor.assert_not_called()
            result=json.loads((out/"receipt/result.json").read_text())
            self.assertEqual(result["status"],"INCOMPLETE")
            for key in ("physical_release","physical_authorized","native_acceptance",
                        "arm_authorized","board_access","bitstream_created","route_observed"):
                self.assertIs(result[key],False)
            self.assertTrue((out/r.ARCHIVE).is_file())

    def test_review_pins_and_scope(self):
        # Mock only digest checking for synthetic payloads; production exact archive SHA is not relaxed.
        d=dict.fromkeys(r.PINS,b"synthetic")
        d["owner_revision.txt"]=(r.LINUX_REV+"\n").encode()
        d.update({str(i):b"x" for i in range(110-len(d))})
        observed=dict(status=r.review.REVIEW,owner_revision=r.LINUX_REV,archive_sha256=r.LINUX_SHA,
            ledger_files=110,profile="trace_off",frames=3,trace=False,
            actual_image_and_bl33_replayed=True,native_route_authorized=False,native_acceptance=False,
            physical_authorized=False,board_access=False,boot_layout=r.BOOT,
            symbol_bytes=dict(app_input_weights=3136000,app_output_weights=40000,
                              app_records=32320,app_pixels=2352,capture=252),
            workload=dict(trace=False,frames=3,first=0,header_sha256=r.l.n.HEADER_SHA,
                          selected_pixels_sha256=r.l.n.SELECTED_SHA))
        with patch.object(r.q,"exact") as exact:
            r.verify_observed(d,observed)
            self.assertEqual(exact.call_count,len(r.PINS))
            for key,value in (("frames",1),("trace",True),("profile","trace_on"),
                              ("physical_authorized",True),("native_route_authorized",True),
                              ("actual_image_and_bl33_replayed",False),("owner_revision","0"*40),
                              ("boot_layout",dict(r.BOOT,image_size=8978432)),
                              ("symbol_bytes",dict(observed["symbol_bytes"],capture=315204)),
                              ("workload",dict(observed["workload"],first=1))):
                with self.subTest(key=key),self.assertRaises(ValueError):
                    r.verify_observed(d,dict(observed,**{key:value}))
            with self.assertRaises(ValueError):
                r.verify_observed(dict(d,extra=b"x"),observed)

    def test_exact_trace_off_route_tcl(self):
        script=r.l.route_tcl(False)
        self.assertEqual(r.sha(script),r.PINS[r.SCRIPT])
        self.assertIn(b"profile=NPS1_TRACK_B_1000_8_LIVE",script)
        self.assertIn(b"geometry=1000,8,0",script)
        self.assertNotIn(b"write_bitstream",script)
        self.assertNotIn(b"write_hw_platform",script)
        self.assertNotEqual(r.sha(r.l.route_tcl(True)),r.PINS[r.SCRIPT])

    def test_native_route_report_never_confuses_profiles_or_timing(self):
        row=dict(status="OFFLINE_NPS1_APPLICATION_ROUTE_ONLY",profile="NPS1_TRACK_B_1000_8_LIVE",
            geometry="1000,8,0",window_bytes="97536",pool_base="0x7fe00000",
            physical_release="NO",bitstream="NOT_CREATED",fan_request="ACTIVE_LOW_CONSTANT_ZERO",
            authority="DOCUMENTED_APU_MID_HYPOTHESIS_NOT_PHYSICAL_ATTESTATION",pl0_period_ns="10.0",
            register_setup_slack_ns="0.3",register_hold_slack_ns="0.04",register_timing_nonnegative="1",
            global_setup_slack_ns="-0.1",global_hold_slack_ns="0.01",global_timing_nonnegative="0")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"result.txt"
            def emit(d):p.write_text("".join(k+"="+v+"\n" for k,v in d.items()))
            emit(row)
            self.assertEqual(r.parse_route(p),row) # Negative timing remains diagnostic, not acceptance.
            for k,v in (("profile","NPS1_TRACK_B_1000_8_TRACE"),("geometry","1000,8,1"),
                        ("window_bytes","4608"),("bitstream","CREATED"),("physical_release","YES"),
                        ("global_timing_nonnegative","1"),("pl0_period_ns","nan"),
                        ("register_setup_slack_ns","inf")):
                emit(dict(row,**{k:v}))
                with self.subTest(key=k),self.assertRaises(ValueError):r.parse_route(p)
            emit(row);p.write_text(p.read_text()+"geometry=1000,8,0\n")
            with self.assertRaises(ValueError):r.parse_route(p)


if __name__=="__main__":unittest.main()
