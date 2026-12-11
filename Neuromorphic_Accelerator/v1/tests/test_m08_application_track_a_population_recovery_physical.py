"""Full1024 physical launcher regression; all target operations mocked."""
from contextlib import contextmanager
import json
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_population_recovery_physical as p
from test_m08_application_track_a_population_native import structural


class RecoveryPhysicalTests(unittest.TestCase):
    def test_wrong_package(self):
        with patch.object(p.q,"records") as records,patch.object(p.host,"launch_terminal") as launch:
            with self.assertRaisesRegex(ValueError,"accepted scheduled recovery native package"):
                p.validate(b"bad","rev")
            records.assert_not_called();launch.assert_not_called()

    def test_exact_capture_and_faults(self):
        uart=structural()
        self.assertEqual(p.capture(uart.encode()),bytes(86016))
        for bad in (uart.replace("frames=1024","frames=4"),
            uart.replace("seq=297","seq=95"),uart.replace("0"*128,"0"*126,1),
            uart.replace("M08_APPLICATION_CAPTURE_END","M08_APPLICATION_CAPTURE_END\nM08_APPLICATION_CAPTURE_END"),
            uart+"NPS1 op=2 rc=0 state=4 seq=400\n",uart+"Kernel panic\n",
            uart+"x"*p.native.previous.UART_LIMIT):
            with self.subTest(bad=bad[:90]),self.assertRaises(ValueError):p.capture(bad.encode())

    def test_clock_evidence(self):
        boot="arch_timer: cp15 timer(s) running at 99.99MHz (phys).\nclocksource: Switched to clocksource arch_sys_counter\n"
        text=boot+structural()
        self.assertEqual(p.clock_evidence(text.encode())["clocksource"],"arch_sys_counter")
        for bad in (structural(),text.replace("99.99","50.00"),text.replace("arch_sys_counter","jiffies"),
                    text+"clocksource: Switched to clocksource jiffies\n",structural()+boot):
            with self.assertRaises(ValueError):p.clock_evidence(bad.encode())

    def test_new_dt_physical_readbacks(self):
        with tempfile.TemporaryDirectory() as tmp:
            session=Path(tmp);directory=session/"ddr_readbacks";directory.mkdir()
            for n in ("before","observed","after"):
                (session/("stage_"+n+".bin")).write_bytes(p.physical.STAGE)
            dt=bytes(46309)+b"\x04"
            values={"linux.dtb":dt+b"\0\0","linux_Image.bin":b"image"}
            m={"payloads":[{"name":n,"address":4*i} for i,n in enumerate(values)]}
            for n,v in values.items():(directory/n).write_bytes(v)
            with patch.object(p.native.previous,"DT_SHA",p.q.sha(dt)):
                self.assertTrue(p.check_staged(session,values,m))
                (directory/"linux.dtb").write_bytes(dt+b"\0\x01")
                with self.assertRaises(ValueError):p.check_staged(session,values,m)
                (directory/"linux.dtb").write_bytes(values["linux.dtb"])
                (session/"stage_after.bin").write_bytes(b"bad")
                with self.assertRaises(ValueError):p.check_staged(session,values,m)

    def test_stall_evidence(self):
        self.assertEqual(p.scheduling_evidence(structural().encode())["warning_count"],0)
        for warning in ("rcu: INFO: rcu_sched detected stalls on CPUs/tasks:",
                        "rcu: rcu_sched kthread starved for 5252 jiffies",
                        "watchdog: BUG: soft lockup", "NMI watchdog: hard lockup"):
            with self.subTest(warning=warning):
                self.assertEqual(p.scheduling_evidence((warning+"\n"+structural()).encode())["warning_count"],1)

    def test_prior_guard_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            with self.assertRaises(FileNotFoundError):p.prior_guard(base,{})
            guard=b"original guard"
            (base/p.prior.ATTEMPT).write_bytes(guard)
            with patch.object(p.recovery,"FAILURE_GUARD_SHA",p.q.sha(guard)), \
                 patch.object(p.q,"records",return_value={"attempt.json":guard}):
                self.assertEqual(p.prior_guard(base,{"accepted_original_population_timeout.tar.gz":b"archive"}),guard)
            with self.assertRaises(ValueError):p.prior_guard(base,{})

    def test_distinct_atomic_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            for n in (p.physical.ATTEMPT,p.physical.RECOVERY_ATTEMPT,p.physical.NUL_ATTEMPT,p.prior.ATTEMPT,p.native.previous.prior_physical.ATTEMPT):
                (base/n).write_bytes(n.encode())
            first=p.reserve(base,base/"run","rev")
            self.assertEqual(json.loads(first)["frames"],1024)
            with self.assertRaises(FileExistsError):p.reserve(base,base/"repeat","rev")
            for n in (p.physical.ATTEMPT,p.physical.RECOVERY_ATTEMPT,p.physical.NUL_ATTEMPT,p.prior.ATTEMPT,p.native.previous.prior_physical.ATTEMPT):
                self.assertEqual((base/n).read_bytes(),n.encode())

    def test_bounded_initial_nul_and_second_quiet_window(self):
        # Drive the actual bounded-window loop with a deterministic clock.
        # Every byte is retained even on refusal.
        cases=(([],b"",0),([b"\0"],b"",1),([b"\0\0"],b"",2),
               ([b"\0",b"\0"],b"",2),([b"\0\0\0"],b"",None),
               ([b"\0",b"\0",b"\0"],b"",None),([b"\0A"],b"",None),
               ([b"boot"],b"",None),([b"\0\0"],b"\0",None),([],b"boot",None))
        for first,second,expected in cases:
            with self.subTest(first=first,second=second):
                clock=[0.0];pending=list(first);late=[second]
                log=io.BytesIO()
                def capture(fd,stream,timeout):
                    data=(pending.pop(0) if pending else b"") if clock[0]<2 else (late.pop(0) if late else b"")
                    clock[0]+=timeout
                    stream.write(data)
                    return len(data)
                with patch.object(p.time,"monotonic",side_effect=lambda:clock[0]), \
                     patch.object(p.host,"capture",side_effect=capture):
                    if expected is None:
                        with self.assertRaises(RuntimeError):p.recovery_quiet_preflight(123,log)
                    else:
                        self.assertEqual(p.recovery_quiet_preflight(123,log),expected)
                        self.assertGreaterEqual(clock[0],4)
                self.assertEqual(log.getvalue(),b"".join(first)+(second if not late else b""))

    def test_uart_disconnect_refuses(self):
        with patch.object(p.host,"capture",side_effect=RuntimeError("UART disconnected or EOF")):
            with self.assertRaisesRegex(RuntimeError,"UART disconnected"):
                p.recovery_quiet_preflight(123,io.BytesIO())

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
                 patch.object(p,"recovery_quiet_preflight",side_effect=refuse), \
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
