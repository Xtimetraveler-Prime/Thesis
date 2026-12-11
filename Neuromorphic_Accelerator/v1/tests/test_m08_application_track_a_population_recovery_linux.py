"""Offline recovery: precise scheduling delta, timeout budget, refusal tests."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_a_population_recovery_linux as r
from test_m08_application_track_a_population_native import structural


class PopulationRecoveryTests(unittest.TestCase):
    def test_exact_owner_delta_outside_timing(self):
        old=r.population.timed_owner((r.q.ROOT/"kernel/m08_application_static_owner.c").read_bytes())
        new=r.scheduled_owner(old)
        self.assertEqual(r.q.sha(old),r.OLD_OWNER_SHA)
        self.assertEqual(r.q.sha(new),r.NEW_OWNER_SHA)
        self.assertEqual(new.replace(b"#include <linux/sched.h>\n",b"").replace(
            b"        /* Yield only between completed frames, outside service timing. */\n        cond_resched();\n",b""),old)
        self.assertEqual(new.count(b"cond_resched();"),1)
        self.assertLess(new.index(b"end_ns=ktime_get_raw_ns()"),new.index(b"cond_resched();"))
        self.assertLess(new.index(b"na_put(timing+12"),new.index(b"cond_resched();"))
        self.assertLess(new.index(b"cond_resched();"),new.index(b"    dma_rmb();\n    for(i=APP_WINDOW"))
        with self.assertRaises(ValueError):r.scheduled_owner(old+b"\n")

    def test_recovery_uart_gate(self):
        gate=r.recovery_gate()
        self.assertEqual(gate.replace("+480000","+300000"),r.prior_native.gate())
        self.assertGreater(r.HOST_BACKSTOP_SECONDS,240+r.OBSERVATION_MS/1000)
        self.assertIn("[file size $uart]>262144",gate)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp);tcl=path/"gate.tcl";uart=path/"uart"
            tcl.write_text(gate+r'''
set f [open [lindex $argv 0] r]
set text [read $f]
close $f
if {[catch {nps1_accept $text} reason]} {puts stderr $reason; exit 1}
puts PASS
''')
            full=structural()
            for text,rc in ((full,0),(full.split("M08_APPLICATION_CAPTURE_END")[0],1),
                            (full.replace("frames=1024","frames=501"),1)):
                uart.write_text(text)
                result=subprocess.run(["tclsh",str(tcl),str(uart)],capture_output=True,timeout=5)
                self.assertEqual(result.returncode,rc)

    def test_wrong_failure_refused_before_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"wrong";path.write_bytes(b"wrong")
            with patch.object(r,"find_archive",return_value=path),patch.object(r.q,"records") as records:
                with self.assertRaisesRegex(ValueError,"original full1024 timeout"):
                    r.failure_evidence(Path(tmp),"rev")
                records.assert_not_called()
        with patch.object(r.prior,"clock_evidence") as clock:
            with self.assertRaisesRegex(ValueError,"original partial UART"):
                r.failure_prefix(b"bad")
            clock.assert_not_called()


if __name__=="__main__":unittest.main()
