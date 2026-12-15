"""Packed-live native admission and profile-aware capture review (no vendor/board)."""
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_packed_live_native as n


class PackedNativeTests(unittest.TestCase):
    def test_physical_archive_refusal(self):
        with patch.object(n.q,"records") as records:
            with self.assertRaisesRegex(ValueError,"accepted trace-off physical original"):
                n.physical_control(b"wrong")
            records.assert_not_called()

    def test_route_delta_and_report(self):
        raw=(n.ROOT/n.route.SCRIPT).read_bytes()
        new=n.route_tcl(raw)
        self.assertEqual(new.replace(n.PROFILE.encode(),n.old.ROUTE_PROFILE.encode()),n.old.route_tcl(raw))
        for s in (b"write_bitstream",b"write_hw_platform",b"open_hw_manager"):
            self.assertNotIn(s,new)
        report=b"""status=OFFLINE_NPS1_APPLICATION_ROUTE_ONLY
profile=NPS1_TRACK_A_32_8_PACKED_LIVE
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
        self.assertEqual(n.parse_route(report)["profile"],n.PROFILE)
        for a,b in ((b"32,8,0",b"32,8,1"),(b"10.000",b"9.0"),(b"0.01",b"-0.1"),(b"PACKED_LIVE",b"LIVE")):
            with self.assertRaises(ValueError):n.parse_route(report.replace(a,b))
        with self.assertRaises(ValueError):n.route_tcl(raw+b"\n")

    def test_only_runtime_changes(self):
        original=(n.ROOT/n.opt.RUNTIME).read_bytes()
        owner=(n.ROOT/n.old.profile.OWNER).read_bytes()
        live=n.old.profile.live_owner(owner)
        h=b"exact header"
        d={"effective/"+n.RUNTIME_PATH:original,"effective/"+n.OWNER:live,
           "effective/"+n.HEADER_PATH:h,"effective/review/other":b"unchanged"}
        files={n.opt.RUNTIME:n.opt.derive(n.opt.RUNTIME,original)}
        with patch.object(n.q,"git_bytes",side_effect=lambda rev,path:{n.opt.RUNTIME:original,n.old.profile.OWNER:owner}[path]),patch.object(n.exported,"HEADER_SHA",n.q.sha(h)):
            actual=n.linux_overlay(d,files)
            self.assertEqual({key for key,v in actual.items() if d["effective/"+key]!=v},{n.RUNTIME_PATH})
            with self.assertRaises(ValueError):n.linux_overlay(d,{n.opt.RUNTIME:b"wrong"})
            with self.assertRaises(ValueError):n.linux_overlay(dict(d,**{"effective/"+n.OWNER:b"wrong"}),files)

    def test_packed_capture_counters_and_trace_metadata(self):
        counts=(0,25,0,0,0,0,0,0,0,0)
        raw=b"".join(struct.pack("<17IQQ",i+1,1,*counts,27,194,27,56576,0,
                     1000+20*i,1010+20*i) for i in range(1024))
        model=([],[],bytes(1024*784))
        with patch.object(n.batch.pilot,"reference",return_value=(counts,1,())) as oracle:
            r=n.review_capture(raw,model)
            self.assertEqual(oracle.call_count,1024)
            self.assertEqual(r["median_service_ns"],10)
            self.assertEqual(r["population_span_ns"],20470)
            self.assertEqual(r["reported_axi_bytes"],57933824)
            self.assertEqual(r["reported_read_bursts"],198656)
            self.assertEqual(r["reported_write_bursts"],27648)
            self.assertEqual(r["capture_sha256"],n.q.sha(raw))
            self.assertFalse(r["hardware_trace"]);self.assertFalse(r["physical_acceptance"])
            for offset in (0,4,8,48,52,56,60,64,84):
                bad=bytearray(raw);bad[offset]^=1
                with self.assertRaises(ValueError):n.review_capture(bad,model)
            bad=bytearray(raw);struct.pack_into("<I",bad,60,125696)
            with self.assertRaises(ValueError):n.review_capture(bad,model)
            bad=bytearray(raw);struct.pack_into("<QQ",bad,84+68,1009,1030)
            with self.assertRaises(ValueError):n.review_capture(bad,model)


if __name__=="__main__":
    unittest.main()
