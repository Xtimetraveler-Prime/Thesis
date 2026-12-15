"""Trace-off physical gate regression; target operations mocked."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_trace_off_physical as p
from test_m08_application_track_a_population_native import structural


class TraceOffPhysicalTests(unittest.TestCase):
    def test_wrong_package_before_baseline_or_target(self):
        with patch.object(p.q,"records") as records,patch.object(p.host,"launch_terminal") as launch:
            with self.assertRaisesRegex(ValueError,"accepted trace-off native package"):
                p.validate(b"bad","rev",b"bad")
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

    def test_prior_guard_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            with patch.object(p.q,"records",return_value={}),patch.object(p.q,"exact",side_effect=lambda b,*a:b),patch.object(p.baseline_physical,"prior_guard") as guard:
                with self.assertRaises(FileNotFoundError):p.prior_guard(base,b"baseline")
                guard.assert_called_once()
                old=base/p.baseline_physical.ATTEMPT;old.write_bytes(b"old")
                self.assertEqual(p.prior_guard(base,b"baseline"),b"old")

    def test_frozen_workload_inverse(self):
        old={"m08_application_workload.h":b"#define APP_TRACE 1U\n","workload.json":b'{"trace":true,"profile":"old","header_sha256":"old"}'}
        header=b"#define APP_TRACE 0U\n"
        meta={"trace":False,"hardware_trace":False,"profile":p.candidate.ex.n.profile.PROFILE,
              "header_sha256":p.q.sha(header)}
        d={"m08_application_workload.h":header,"workload.json":json.dumps(meta).encode()}
        with patch.object(p.candidate.ex,"HEADER_SHA",p.q.sha(header)):
            p.check_workload(d,old)
            d["workload.json"]=json.dumps(dict(meta,trace=True)).encode()
            with self.assertRaises(ValueError):p.check_workload(d,old)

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
