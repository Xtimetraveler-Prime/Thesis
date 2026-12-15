"""Four-frame physical launcher regression; all target operations mocked."""
from contextlib import contextmanager
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_batch_physical as p
from test_m08_application_track_a_batch import fixture,synthetic_capture,gate_result


class BatchPhysicalTests(unittest.TestCase):
    def test_wrong_package(self):
        with patch.object(p.q,"records") as records,patch.object(p.host,"launch_terminal") as launch:
            with self.assertRaisesRegex(ValueError,"accepted four-frame native package"):
                p.validate(b"bad","rev")
            records.assert_not_called();launch.assert_not_called()

    def test_exact_capture_and_faults(self):
        _,_,_,model=fixture()
        raw=synthetic_capture(model);uart=gate_result(raw)
        self.assertEqual(p.capture(uart.encode()),raw)
        self.assertEqual(p.batch.compare_capture(raw,model)["trace_fields"],13104)
        for bad in (uart.replace("frames=4","frames=1"),
            uart.replace("seq=297","seq=95"),uart.replace("0"*128,"0"*126,1),
            uart.replace("M08_APPLICATION_CAPTURE_END","M08_APPLICATION_CAPTURE_END\nM08_APPLICATION_CAPTURE_END"),
            uart+"NPS1 op=2 rc=0 state=4 seq=400\n",uart+"Kernel panic\n"):
            with self.subTest(bad=bad[:90]),self.assertRaises(ValueError):p.capture(bad.encode())

    def test_distinct_atomic_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            for n in (p.physical.ATTEMPT,p.physical.RECOVERY_ATTEMPT,p.physical.NUL_ATTEMPT):
                (base/n).write_bytes(n.encode())
            first=p.reserve(base,base/"run","rev")
            self.assertEqual(json.loads(first)["frames"],4)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"repeat","rev")
            for n in (p.physical.ATTEMPT,p.physical.RECOVERY_ATTEMPT,p.physical.NUL_ATTEMPT):
                self.assertEqual((base/n).read_bytes(),n.encode())

    def test_uart_refusal_before_reservation_and_launch(self):
        @contextmanager
        def uart(path):
            yield 123
        with tempfile.TemporaryDirectory() as tmp:
            session=Path(tmp)
            def refuse(fd,log):
                log.write(b"boot")
                raise RuntimeError("not quiet")
            with patch.object(p.shutil,"which",return_value=p.physical.XSDB_PATH), \
                 patch.object(p.Path,"resolve",lambda self,**kw:self), \
                 patch.object(p.host,"exclusive_uart",uart), \
                 patch.object(p.physical,"nul_quiet_preflight",side_effect=refuse), \
                 patch.object(p.host,"launch_terminal") as launch:
                def reserve():self.fail("attempt consumed before quiet check")
                self.assertEqual(p.run_host(session,Path("/dev/ttyUSB1"),reserve),1)
                launch.assert_not_called()
                self.assertEqual((session/"prelaunch_uart.bin").read_bytes(),b"boot")
                self.assertEqual((session/"uart.log").read_bytes(),b"")
                result=json.loads((session/"host_session_result.json").read_bytes())
                self.assertFalse(result["xsdb_started"])
                self.assertEqual(result["pack_sha256"],p.PACK_SHA)
                self.assertEqual(result["debugger_staging_bytes"],p.DDR_BYTES)


if __name__=="__main__":unittest.main()
