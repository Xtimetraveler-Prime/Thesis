"""Packed-live physical gate regression; target operations mocked."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_packed_live_physical as p
from test_m08_application_track_a_population_native import structural


class PackedLivePhysicalTests(unittest.TestCase):
    def test_wrong_package_before_baseline_or_target(self):
        with patch.object(p.q,"records") as records,patch.object(p.host,"launch_terminal") as launch:
            with self.assertRaisesRegex(ValueError,"accepted packed-live native package"):
                p.validate(b"bad","rev",b"bad",b"bad")
            records.assert_not_called();launch.assert_not_called()

    def test_distinct_guard_and_baseline_retention(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            old=base/p.baseline_physical.ATTEMPT
            old.write_bytes(b"consumed baseline")
            raw=p.reserve(base,base/"run","rev")
            self.assertFalse(json.loads(raw)["hardware_trace"])
            self.assertEqual(json.loads(raw)["pack_sha256"],p.PACK_SHA)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"again","rev")
            self.assertEqual(old.read_bytes(),b"consumed baseline")
            self.assertNotEqual(p.ATTEMPT,p.baseline_physical.ATTEMPT)
            self.assertNotEqual(p.ATTEMPT,p.live.ATTEMPT)
            self.assertEqual(json.loads(raw)["normal_abi"],65537)

    def test_prior_guard_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            control={"attempt.json":b"live","original_consumed_attempt.json":b"old"}
            with patch.object(p.packed,"physical_control",return_value=control),patch.object(p.live,"prior_guard",return_value=b"old") as guard,patch.object(p,"BASELINE_GUARD_SHA",p.q.sha(b"live")):
                with self.assertRaises(FileNotFoundError):p.prior_guard(base,b"baseline",b"trace-on")
                guard.assert_called_once_with(base,b"trace-on")
                old=base/p.live.ATTEMPT;old.write_bytes(b"live")
                self.assertEqual(p.prior_guard(base,b"baseline",b"trace-on"),b"live")
                old.write_bytes(b"bad")
                with self.assertRaises(ValueError):p.prior_guard(base,b"baseline",b"trace-on")

    def test_frozen_workload_identical(self):
        header=b"#define APP_TRACE 0U\n"
        old={"m08_application_workload.h":header,"workload.json":b'{"trace":false}'}
        with patch.object(p.candidate.ex,"HEADER_SHA",p.q.sha(header)):
            p.check_workload(dict(old),old)
            for k in old:
                with self.assertRaises(ValueError):p.check_workload(dict(old,**{k:b"bad"}),old)

    def test_capture_and_warning_checks(self):
        self.assertEqual(p.capture(structural().encode()),bytes(86016))
        self.assertEqual(p.scheduling_evidence(structural().encode())["warning_count"],0)
        with self.assertRaises(ValueError):p.capture((structural()+"Kernel panic\n").encode())

    def test_no_target_before_quiet_gate(self):
        from contextlib import contextmanager
        @contextmanager
        def uart(path):yield 123
        with tempfile.TemporaryDirectory() as tmp:
            session=Path(tmp)
            with patch.object(p.shutil,"which",return_value=p.physical.XSDB_PATH),patch.object(p.Path,"resolve",lambda self,**kw:self),patch.object(p.host,"exclusive_uart",uart),patch.object(p,"recovery_quiet_preflight",side_effect=RuntimeError("not quiet")),patch.object(p.host,"launch_terminal") as launch:
                self.assertEqual(p.run_host(session,Path("/dev/ttyUSB1"),lambda:self.fail("consumed before quiet")),1)
                launch.assert_not_called()
                self.assertFalse(json.loads((session/"host_session_result.json").read_bytes())["xsdb_started"])


if __name__=="__main__":unittest.main()
