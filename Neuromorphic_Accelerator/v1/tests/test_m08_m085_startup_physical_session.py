import os
from pathlib import Path
import pty
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_startup_physical_session as host

class PhysicalSessionTests(unittest.TestCase):
    def test_exact_patch_and_unchanged_release(self):
        src=("proc m085_run {} {\n"+host.OLD_WAIT+"\n"
             "    mwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n}\n").encode()
        with self.assertRaises(ValueError):host.patch_runner(src)
        with patch.object(host,"RUNNER_SHA",host.sha(src)):
            out=host.patch_runner(src).decode()
            self.assertIn("m085_wait_stage $s $uart $launch 60000",out)
            self.assertEqual(out.count("mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"),1)
            self.assertIn("STAGE_TIMEOUT pointer=",out)
            self.assertNotIn(host.OLD_WAIT,out)
            with self.assertRaises(ValueError):host.patch_runner(src+b" ")

    @unittest.skipUnless(sys.platform.startswith("linux") and shutil.which("fuser"),"Linux fuser/PTY required")
    def test_real_pty_refuses_existing_reader_then_captures_raw(self):
        master,slave=pty.openpty()
        path=Path(os.ttyname(slave))
        try:
            with self.assertRaisesRegex(RuntimeError,"ownership mismatch"):
                with host.exclusive_uart(path):self.fail("existing reader accepted")
            os.close(slave);slave=None
            with tempfile.TemporaryFile() as log, host.exclusive_uart(path) as fd:
                self.assertEqual(host.users(path),{os.getpid()})
                # Root can bypass TIOCEXCL; don't assert kernel denial as root.
                if os.geteuid()!=0:
                    with self.assertRaises(OSError):os.open(path,os.O_RDWR|os.O_NOCTTY)
                os.write(master,b"raw\r\n\x00")
                self.assertEqual(host.capture(fd,log,1),6)
                log.seek(0);self.assertEqual(log.read(),b"raw\r\n\x00")
            self.assertEqual(host.users(path),set())
        finally:
            if slave is not None:os.close(slave)
            os.close(master)

    @unittest.skipUnless(sys.platform.startswith("linux") and shutil.which("fuser"),"Linux fuser/PTY required")
    def test_unexpected_uart_preserved_no_prelaunch_success(self):
        master,slave=pty.openpty()
        path=Path(os.ttyname(slave));os.close(slave)
        try:
            with tempfile.TemporaryFile() as log, host.exclusive_uart(path) as fd:
                os.write(master,b"unexpected")
                with self.assertRaisesRegex(RuntimeError,"prelaunch UART bytes"):
                    host.quiet_preflight(fd,log,.1)
                log.seek(0);self.assertEqual(log.read(),b"unexpected")
        finally:os.close(master)

    @unittest.skipUnless(shutil.which("tclsh"),"tclsh required")
    def test_real_tcl_independent_staging_gates(self):
        for pointer,marker,expected in (
            ("0xfffe9e00","M085 JTAG STAGING ONLY",True),
            ("0xfffe9e00","",False),
            ("0","M085 JTAG STAGING ONLY",False),
            ("0","",False),
            ("0xfffe9e00","M085 JTAG STAGING ONLY M085 JTAG STAGING ONLY",False),
        ):
            with self.subTest(pointer=pointer,marker=marker),tempfile.TemporaryDirectory() as tmp:
                script=f"""
source {{{host.STAGE}}}
proc m085_log {{s}} {{puts $s}}
proc m085_word {{addr}} {{return {pointer}}}
proc m085_words {{addr count}} {{return [lrepeat $count 0]}}
proc m085_uart {{path}} {{return {{{marker}}}}}
proc m085_stage {{path}} {{puts EXACT_STAGE_GATE}}
set rc [catch {{m085_wait_stage {{{tmp}}} unused [clock milliseconds] 25}} why]
puts "RESULT=$rc $why"
"""
                r=subprocess.run(["tclsh"],input=script,text=True,capture_output=True,check=True)
                self.assertEqual("RESULT=0" in r.stdout,expected,r.stdout+r.stderr)
                self.assertEqual("EXACT_STAGE_GATE" in r.stdout,expected)
                self.assertEqual((Path(tmp)/"stage_observed.bin").exists(),pointer=="0xfffe9e00")
                if not expected:self.assertIn("no release",r.stdout)
                if pointer=="0xfffe9e00":self.assertEqual((Path(tmp)/"stage_observed.bin").stat().st_size,136)
