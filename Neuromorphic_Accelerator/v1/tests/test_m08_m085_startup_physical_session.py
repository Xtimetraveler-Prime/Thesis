import os
from pathlib import Path
import pty
import shutil
import subprocess
import sys
import time
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_startup_physical_session as host

class PhysicalSessionTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux controlling PTY required")
    def test_detached_failure_reproduced_and_controlling_pty_preserves_exit(self):
        code=("import os,sys; fd=os.open('/dev/tty',os.O_RDWR); "
              "assert all(os.isatty(n) for n in (0,1,2)); os.close(fd); "
              "print('CONTROLLING_TTY_OK',flush=True); sys.exit(7)")
        command=[sys.executable,"-c",code]
        old=subprocess.run(command,start_new_session=True,capture_output=True)
        self.assertNotEqual(old.returncode,7)
        self.assertIn(b"/dev/tty",old.stderr)
        with tempfile.TemporaryFile() as log:
            proc,master=host.launch_terminal(command,dict(os.environ))
            try:
                deadline=time.monotonic()+5
                while proc.poll() is None and time.monotonic()<deadline:
                    host.drain_terminal(master,log,.05)
                self.assertEqual(proc.wait(timeout=1),7)
                host.finish_terminal(master,log)
                log.seek(0);self.assertIn(b"CONTROLLING_TTY_OK",log.read())
            finally:
                host.stop_child(proc)
                os.close(master)

    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux controlling PTY required")
    def test_offline_smoke_uses_same_terminal_and_no_board_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            shim=Path(tmp)/"xsdb"
            shim.write_text("#!"+sys.executable+"\\nimport os,sys,pathlib\\n"
                "fd=os.open('/dev/tty',os.O_RDWR);os.close(fd)\\n"
                "s=pathlib.Path(sys.argv[1]).read_text()\\n"
                "assert s.splitlines()==['puts \\"M085_XSDB_TERMINAL_SMOKE_PASS\\"','flush stdout','exit 0']\\n"
                "print('M085_XSDB_TERMINAL_SMOKE_PASS')\\n")
            shim.chmod(0o700)
            with patch.object(host.shutil,"which",return_value=str(shim)):
                self.assertEqual(host.check_xsdb(),0)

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
