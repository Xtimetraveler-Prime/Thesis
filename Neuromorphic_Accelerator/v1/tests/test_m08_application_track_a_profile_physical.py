"""Profile physical gate regression; no board, real target calls mocked."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import contextmanager

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_profile_physical as p


class ProfilePhysicalTests(unittest.TestCase):
    def test_wrong_package(self):
        with patch.object(p.q,"records") as records,patch.object(p.host,"launch_terminal") as launch:
            with self.assertRaisesRegex(ValueError,"accepted profile native package"):
                p.validate(b"bad","rev",None)
            records.assert_not_called();launch.assert_not_called()

    def test_guard_is_distinct_and_consumed_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            names=(p.live.ATTEMPT,p.baseline_physical.ATTEMPT,p.pn.packed.ATTEMPT)
            for n in names:(base/n).write_bytes(b"consumed")
            record=json.loads(p.reserve(base,base/"run","rev"))
            self.assertEqual(record["pack_sha256"],p.PACK_SHA)
            self.assertTrue(record["component_profile"])
            self.assertNotIn(p.ATTEMPT,names)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"again","rev")
            for n in names:self.assertEqual((base/n).read_bytes(),b"consumed")

    def test_prior_guard_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            actual={"original_consumed_attempt.json":b"trace-on","attempt.json":b"trace-off"}
            with patch.object(p.pn.control,"physical_control",return_value=actual), \
                 patch.object(p.live,"prior_guard",return_value=b"trace-on"), \
                 patch.object(p.q,"exact",side_effect=lambda raw,*a:raw):
                with self.assertRaises(FileNotFoundError):p.prior_guard(base,(b"old",b"control"))
                (base/p.live.ATTEMPT).write_bytes(b"trace-off")
                with self.assertRaises(FileNotFoundError):p.prior_guard(base,(b"old",b"control"))
                (base/p.pn.packed.ATTEMPT).write_bytes(b"packed")
                self.assertEqual(len(p.prior_guard(base,(b"old",b"control"))),3)
                (base/p.live.ATTEMPT).write_bytes(b"changed")
                with self.assertRaises(ValueError):p.prior_guard(base,(b"old",b"control"))

    def test_component_summary(self):
        ns={k:i+1 for i,k in enumerate(p.pn.profile.BUCKETS)}
        total=sum(ns.values())
        checked={"component_rows":[{"frame":i,"duration_ns":dict(ns)} for i in range(1,1025)],
                 "per_frame":[{"frame":i,"service_ns":total} for i in range(1,1025)],
                 "sum_service_ns":1024*total,"median_service_ns":total,"calibration":{"pairs":128}}
        s=p.component_summary(checked)
        self.assertAlmostEqual(sum(v["service_fraction"] for v in s["components"].values()),1)
        self.assertFalse(s["total_profiler_overhead_measured"])
        self.assertEqual(s["components"]["smc"]["median_ns"],4)
        checked["component_rows"][0]["duration_ns"]["smc"]+=1
        with self.assertRaises(ValueError):p.component_summary(checked)

    def test_quiet_failure_before_launch(self):
        @contextmanager
        def uart(path):yield 123
        with tempfile.TemporaryDirectory() as tmp:
            session=Path(tmp)
            with patch.object(p.shutil,"which",return_value=p.physical.XSDB_PATH), \
                 patch.object(p.Path,"resolve",lambda self,**kw:self), \
                 patch.object(p.host,"exclusive_uart",uart), \
                 patch.object(p,"recovery_quiet_preflight",side_effect=RuntimeError("not quiet")), \
                 patch.object(p.host,"launch_terminal") as launch:
                self.assertEqual(p.run_host(session,Path("/dev/ttyUSB1"),lambda:self.fail("reserved before quiet")),1)
                launch.assert_not_called()
                self.assertFalse(json.loads((session/"host_session_result.json").read_bytes())["xsdb_started"])

    def test_profile_uart_and_host_limits(self):
        self.assertIs(p.capture,p.pn.capture)
        self.assertEqual(p.pn.CAPTURE_BYTES,217088)
        self.assertEqual(p.pn.UART_LIMIT,524288)
        self.assertEqual(p.pn.HOST_BACKSTOP_SECONDS,960)
        self.assertEqual(p.pn.OBSERVATION_MS,600000)
        self.assertEqual(p.DDR_BYTES,6591108)
        with self.assertRaises(ValueError):p.capture(bytes(p.pn.UART_LIMIT+1))


if __name__=="__main__":unittest.main()
