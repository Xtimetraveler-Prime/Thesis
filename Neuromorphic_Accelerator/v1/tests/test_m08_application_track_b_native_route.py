"""Receipt and native route report gates: no vendor run."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_track_b_native_route as r


class TrackBRouteTests(unittest.TestCase):
    def test_exact_archive_rejection(self):
        with self.assertRaises(ValueError):r.verify_linux(b"not the exact owner archive",r.LINUX_REV)

    def test_disabled_receipt_gate(self):
        row=dict(status=r.l.PASS,profile="trace_on",linux_built=True,route_prepared=True)
        for name in ("physical_authorized","board_access","vivado_run","owner_enabled",
                     "firmware_binding","bitstream_created","dt_enabled","console_route_final","bl31_built"):
            row[name]=False
        r.check_result(row)
        for k,v in row.items():
            with self.assertRaises(ValueError):r.check_result(dict(row,**{k:not v}))
        with self.assertRaises(ValueError):r.check_result(dict(row,error="failure"))

    def test_exact_scaled_stage_manifest(self):
        manifest=r.staged_manifest()
        self.assertEqual(manifest["original_admission_header_sha256"],r.l.n.HEADER_SHA)
        for name,(trace,frames) in r.l.PROFILES.items():
            profile=manifest["profiles"][name]
            top="rtl/m08/"+r.l.n.top_name(trace)+".v"
            self.assertEqual(profile["files"][top],r.l.OWNER_REPORTED[name][0])
            self.assertEqual(profile["files"][r.l.n.OWNER],r.l.OWNER_REPORTED[name][1])
        self.assertFalse(manifest["physical_authorized"])
        with self.assertRaises(ValueError):r.exact_json(dict(manifest,physical_authorized=0),manifest,"type")

    def test_route_status_and_timing(self):
        row=dict(status="OFFLINE_NPS1_APPLICATION_ROUTE_ONLY",profile="NPS1_TRACK_B_1000_8_TRACE",
            geometry="1000,8,1",window_bytes="97536",pool_base="0x7fe00000",
            physical_release="NO",bitstream="NOT_CREATED",fan_request="ACTIVE_LOW_CONSTANT_ZERO",
            authority="DOCUMENTED_APU_MID_HYPOTHESIS_NOT_PHYSICAL_ATTESTATION",pl0_period_ns="10.0",
            register_setup_slack_ns="0.3",register_hold_slack_ns="0.04",register_timing_nonnegative="1",
            global_setup_slack_ns="-0.1",global_hold_slack_ns="0.01",global_timing_nonnegative="0")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"result.txt"
            def emit(d):p.write_text("".join(k+"="+v+"\n" for k,v in d.items()))
            emit(row);self.assertEqual(r.parse_route(p),row)
            for k,v in (("geometry","32,8,1"),("window_bytes","4608"),("bitstream","CREATED"),
                        ("physical_release","YES"),("global_timing_nonnegative","1"),
                        ("pl0_period_ns","nan"),("register_setup_slack_ns","inf")):
                emit(dict(row,**{k:v}))
                with self.assertRaises(ValueError):r.parse_route(p)
            emit(row);p.write_text(p.read_text()+"geometry=1000,8,1\n")
            with self.assertRaises(ValueError):r.parse_route(p)


if __name__=="__main__":unittest.main()
