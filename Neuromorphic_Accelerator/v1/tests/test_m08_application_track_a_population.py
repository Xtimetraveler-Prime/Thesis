"""No-board full1024 population, timestamp and compact capture tests."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_population as p
from test_m08_application_track_a_batch import fixture


class PopulationTests(unittest.TestCase):
    def test_wrong_physical_original_refused(self):
        with patch.object(p.q,"records") as records:
            with self.assertRaisesRegex(ValueError,"accepted four-frame physical original"):
                p.accepted(b"wrong","rev")
            records.assert_not_called()

    def test_exact_population_header_and_prefix(self):
        hdr,record,pool,model=fixture()
        old=hdr.replace(b"APP_FRAMES 1U",b"APP_FRAMES 4U").replace(
            p.batch.prep.array("app_pixels","na_u8",pool[:784]).encode(),
            p.batch.prep.array("app_pixels","na_u8",pool[:3136]).encode())
        w=json.loads(record);w.update(frames=4,header_sha256=p.q.sha(old),selected_pixels_sha256=p.q.sha(pool[:3136]))
        with patch.object(p.batch.prep,"POOL_SHA",p.q.sha(pool)), \
             patch.multiple(p.native,HEADER_SHA=p.q.sha(old),PIXELS_SHA=p.q.sha(pool[:3136])), \
             patch.object(p.physical,"model",return_value=model):
            full,meta=p.full_header(old,json.dumps(w).encode(),pool)
            self.assertEqual(meta["frames"],1024)
            self.assertTrue(meta["trace"])
            self.assertFalse(meta["capture_trace"])
            self.assertEqual(meta["capture_bytes"],86016)
            self.assertEqual(p.pixels_from(full),pool)
            self.assertEqual(full,old.replace(b"APP_FRAMES 4U",b"APP_FRAMES 1024U").replace(
                p.batch.prep.array("app_pixels","na_u8",pool[:3136]).encode(),
                p.batch.prep.array("app_pixels","na_u8",pool).encode()))
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp);p.q.write(path,"m08_application_workload.h",full)
                p.q.put_json(path,"workload.json",meta)
                self.assertEqual(p.validated_workload(path)[0],full)
            with self.assertRaises(ValueError):p.full_header(old,json.dumps(w).encode(),pool[:-1])
            with self.assertRaises(ValueError):p.full_header(old+b"x",json.dumps(w).encode(),pool)

    def test_timing_overlay_preserves_owner_and_brackets(self):
        raw=(p.q.ROOT/"kernel/m08_application_static_owner.c").read_bytes()
        s=p.timed_owner(raw).decode()
        self.assertIn("static_assert(APP_TRACE==1 && APP_FRAMES==1024U);",s)
        self.assertIn("#define APP_FRAME_BYTES 84U",s)
        self.assertIn("na_put(p+64,0);",s)
        self.assertNotIn("trace_rows",s)
        a=s.index("u64 begin_ns=ktime_get_raw_ns()")
        b=s.index("deadline=ktime_add_ms",a)
        c=s.index("na_run(&session",b)
        d=s.index("!r.valid || !app_live()",c)
        e=s.index("app_capture(i,&r);",d)
        f=s.index("end_ns=ktime_get_raw_ns()",e)
        g=s.index("na_put(timing",f)
        self.assertEqual([a,b,c,d,e,f,g],sorted({a,b,c,d,e,f,g}))
        self.assertIn("if(rc){app_quarantine(NULL);memset(capture,0,sizeof(capture));}",s)
        self.assertIn("rc=sysfs_create_bin_file",s)
        self.assertIn("if(((u8 *)pool_cpu)[i]!=0xa5)goto done;",s)
        self.assertIn("app_smc(APP_ARM,pool_bus,APP_BYTES)",s)
        self.assertIn("APP_HIDDEN,APP_LANES,APP_TRACE",s)
        with self.assertRaises(ValueError):p.timed_owner(raw.replace(b"app_capture(i,&r);",b"changed();"))

    def test_full_readout_and_clock_review(self):
        counts=(0,25,0,0,0,0,0,0,0,0)
        raw=b"".join(struct.pack("<17IQQ",i+1,1,*counts,*p.batch.pilot.COUNTERS,0,
                      1000+20*i,1010+20*i) for i in range(1024))
        model=([],[],bytes(1024*784))
        with patch.object(p.batch.pilot,"reference",return_value=(counts,1,())) as oracle:
            checked=p.review_capture(raw,model)
            self.assertEqual(oracle.call_count,1024)
            self.assertEqual(checked["median_service_ns"],10)
            self.assertEqual(checked["p95_service_ns"],10)
            self.assertEqual(checked["sum_service_ns"],10240)
            self.assertEqual(checked["population_span_ns"],20470)
            self.assertEqual(checked["commands"],27648)
            self.assertFalse(checked["physical_acceptance"])
            self.assertTrue(checked["hardware_trace"])
            for offset in (0,4,8,48,64,84):
                bad=bytearray(raw);bad[offset]^=1
                with self.subTest(offset=offset),self.assertRaises(ValueError):
                    p.review_capture(bad,model)
            for start,end in ((1000,1000),(1010,1009),(1009,1030)):
                bad=bytearray(raw);struct.pack_into("<QQ",bad,84+68,start,end)
                with self.assertRaises(ValueError):p.review_capture(bad,model)
            with self.assertRaises(ValueError):p.review_capture(raw[:-1],model)


if __name__=="__main__":unittest.main()
