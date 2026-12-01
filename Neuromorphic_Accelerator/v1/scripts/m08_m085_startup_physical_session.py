#!/usr/bin/env python3
"""One cold, supervised diagnostic using exact accepted artifacts.
Owns the UART and XSDB subprocess; no background cat, no retries, no ARM.
The operator remains responsible for cooling and disconnecting board power.
"""
import argparse
import errno
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import pty
import select
import shutil
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import termios
import time
import tty

PACK_SHA="5cd3c6cf92b5fbf66ef908f26ad4f5fdc70e06387d606a1fbb23a73a206328c2"
RUNNER_SHA="254fd3330ab842f0dfc575348471e1eb9ec5db2548298a760125087c91b2b304"
MANIFEST_SHA="c05a43cba3c6aa60bc15e94f85fd404c52f395e32a61bb00c0044ac1f2be2c61"
RUNNER="m085_physical_csr_probe.tcl"
STAGE=Path(__file__).with_name("m08_m085_startup_stage_wait.tcl")
OLD_WAIT="""    set ready 0
    while {[clock milliseconds]-$launch < 60000} {
        if {![catch {m085_word 0xffd80048} ptr] && $ptr == 0xfffe9e00 &&
            [string first {M085 JTAG STAGING ONLY} [m085_uart $uart]] >= 0} {
            m085_stage [file join $s stage_before.bin]
            set ready 1; break
        }
        after 250
    }
    if {!$ready} {error "FSBL staging marker/record absent; no release"}"""

def sha(data):
    return hashlib.sha256(data).hexdigest()

def patch_runner(raw):
    if sha(raw)!=RUNNER_SHA:raise ValueError("not the accepted original physical runner")
    source=raw.decode("ascii")
    anchor="proc m085_run {} {"
    if source.count(anchor)!=1 or source.count(OLD_WAIT)!=1:
        raise ValueError("original stage gate anchors changed")
    return source.replace(anchor,STAGE.read_text()+"\n"+anchor,1).replace(
        OLD_WAIT,"    m085_wait_stage $s $uart $launch 60000",1).encode("ascii")

def prepare(bundle,session):
    archive=bundle.parent/"original_startup_probe_pack.tar.gz"
    if sha(archive.read_bytes())!=PACK_SHA:raise ValueError("not the accepted startup pack archive")
    raw=(bundle/RUNNER).read_bytes()
    manifest=(bundle/"manifest.json").read_bytes()
    if sha(manifest)!=MANIFEST_SHA:raise ValueError("not the accepted startup manifest")
    patched=patch_runner(raw)
    for name,data in (("original_"+RUNNER,raw),(RUNNER,patched),("manifest.json",manifest)):
        with (session/name).open("xb") as f:f.write(data)
    return {"pack_sha256":PACK_SHA,"original_runner_sha256":RUNNER_SHA,
            "runner_sha256":sha(patched),"manifest_sha256":MANIFEST_SHA,
            "stage_source_sha256":sha(STAGE.read_bytes())}

def users(path):
    # fuser exit 1 + no output is the normal unused-device result.
    # Do not use --: psmisc versions differ in its handling.
    r=subprocess.run(["fuser",str(path)],capture_output=True,text=True,timeout=5)
    if r.returncode==1 and not r.stdout.strip() and not r.stderr.strip():return set()
    if r.returncode!=0 or not r.stdout.strip():raise RuntimeError("fuser failed: "+r.stderr.strip())
    if any(not p.isdecimal() for p in r.stdout.split()):raise RuntimeError("unexpected fuser output")
    return {int(p) for p in r.stdout.split()}

def require_users(path,expected):
    found=users(path)
    if found!=expected:
        raise RuntimeError(f"UART process ownership mismatch: expected {sorted(expected)}, observed {sorted(found)}")

@contextmanager
def exclusive_uart(path):
    path=path.resolve(strict=True)
    if not stat.S_ISCHR(path.stat().st_mode):raise ValueError("UART must be a character device")
    require_users(path,set())
    fd=os.open(path,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK|os.O_CLOEXEC)
    locked=False
    try:
        fcntl.ioctl(fd,termios.TIOCEXCL)
        locked=True
        # TIOCEXCL does not evict existing readers: check again after locking.
        require_users(path,{os.getpid()})
        tty.setraw(fd,termios.TCSANOW)  # do not flush/discard pending bytes
        attrs=termios.tcgetattr(fd)
        attrs[2]&=~(termios.PARENB|termios.CSTOPB|termios.CSIZE|termios.CRTSCTS)
        attrs[2]|=termios.CS8|termios.CREAD|termios.CLOCAL
        attrs[4]=attrs[5]=termios.B115200
        termios.tcsetattr(fd,termios.TCSANOW,attrs)
        yield fd
    finally:
        try:
            if locked:fcntl.ioctl(fd,termios.TIOCNXCL)
        finally:os.close(fd)

def capture(fd,log,timeout):
    if not select.select([fd],[],[],timeout)[0]:return 0
    try:data=os.read(fd,65536)
    except BlockingIOError:return 0
    if not data:raise RuntimeError("UART disconnected or EOF")
    log.write(data)
    log.flush()
    return len(data)

def quiet_preflight(fd,log,seconds=2):
    deadline=time.monotonic()+seconds
    total=0
    while time.monotonic()<deadline:
        total+=capture(fd,log,max(0,min(.1,deadline-time.monotonic())))
    if total:raise RuntimeError("Unexpected prelaunch UART bytes; retained without truncation; no XSDB launch")

def stop_child(proc):
    if proc is None or proc.poll() is not None:return
    try:os.killpg(proc.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        proc.wait()

# XSDB's rlwrap needs a controlling terminal even for a Tcl batch file.
# Give the isolated child session its own PTY; the UART fd is never passed.
# No Python preexec_fn: the tiny exec helper runs after Popen's setsid.
TTY_EXEC = """import fcntl, os, sys, termios
fcntl.ioctl(0, termios.TIOCSCTTY, 0)
os.execv(sys.argv[1], sys.argv[1:])
"""

def terminal_size():
    # A new Linux PTY has zero rows/columns until explicitly configured.
    # Inherit a usable host terminal size, or use a deterministic fallback
    # when invoked through a redirected stream or noninteractive shell.
    for fd in (0,1,2):
        try:
            rows,cols,_,_=struct.unpack("HHHH",fcntl.ioctl(fd,termios.TIOCGWINSZ,bytes(8)))
        except OSError:
            continue
        if rows>0 and cols>0:return rows,cols
    return 24,80

def launch_terminal(command,env):
    master,slave=pty.openpty()
    try:
        rows,cols=terminal_size()
        fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack("HHHH",rows,cols,0,0))
        observed=struct.unpack("HHHH",fcntl.ioctl(slave,termios.TIOCGWINSZ,bytes(8)))
        if observed[:2]!=(rows,cols) or not rows or not cols:
            raise RuntimeError("cannot establish nonzero XSDB terminal dimensions")
        os.set_blocking(master,False)
        proc=subprocess.Popen([sys.executable,"-c",TTY_EXEC,*command],
            stdin=slave,stdout=slave,stderr=slave,env=env,
            start_new_session=True,close_fds=True)
    except BaseException:
        os.close(master)
        raise
    finally:os.close(slave)
    return proc,master

def drain_terminal(master,log,timeout=0):
    if not select.select([master],[],[],timeout)[0]:return True
    try:data=os.read(master,65536)
    except BlockingIOError:return True
    except OSError as exc:
        if exc.errno==errno.EIO:return False  # Linux PTY slave closed
        raise
    if not data:return False
    log.write(data);log.flush()
    return True

def finish_terminal(master,log):
    # Drain buffered output on process exit; don't wait indefinitely for
    # a vendor descendant that kept the PTY open.
    deadline=time.monotonic()+.5
    while time.monotonic()<deadline:
        if not drain_terminal(master,log,.05):break

SMOKE_MARKER="M085_XSDB_TERMINAL_SMOKE_PASS"

def check_xsdb():
    xsdb=shutil.which("xsdb")
    if not xsdb:raise RuntimeError("source Vivado 2025.2 settings first")
    proc=None;master=None
    try:
        with tempfile.TemporaryDirectory(prefix="m085_xsdb_smoke_") as tmp:
            script=Path(tmp)/"terminal_smoke.tcl"
            # Absolutely no connect, target, programming or register commands.
            script.write_text('puts "'+SMOKE_MARKER+'"\nflush stdout\nexit 0\n')
            with tempfile.TemporaryFile() as log:
                proc,master=launch_terminal([xsdb,str(script)],dict(os.environ))
                deadline=time.monotonic()+30
                while proc.poll() is None:
                    if time.monotonic()>=deadline:raise RuntimeError("XSDB offline terminal smoke timed out")
                    drain_terminal(master,log,.1)
                finish_terminal(master,log)
                log.seek(0);data=log.read()
                print(data.decode(errors="replace"),end="",flush=True)
                if proc.returncode!=0 or data.count(SMOKE_MARKER.encode())!=1:
                    raise RuntimeError("XSDB offline terminal smoke failed")
        print("Offline XSDB terminal smoke PASS; no board connection attempted.",flush=True)
        return 0
    finally:
        stop_child(proc)
        if master is not None:os.close(master)

def run(bundle,session,uart,*,prepare_session=None,execution_bundle=None):
    # Default is the historical exact startup profile. Only a separate
    # explicitly bound profile may supply its own preparation and staging.
    if prepare_session is None:prepare_session=prepare
    if execution_bundle is None:execution_bundle=bundle
    result={"status":"INCOMPLETE_OR_FAILED","xsdb_started":False,
            "xsdb_exit_code":None,"arm_enabled":False,"physical_release":False}
    proc=None;master=None
    try:
        result.update(prepare_session(bundle,session))
        xsdb=shutil.which("xsdb")
        if not xsdb:raise RuntimeError("source Vivado 2025.2 settings first")
        with exclusive_uart(uart) as fd, (session/"uart.log").open("xb") as serial, (session/"xsdb.log").open("xb") as host:
            result["uart_device"]=str(uart.resolve())
            result["capture_pid"]=os.getpid()
            result["exclusive_uart"]=True
            quiet_preflight(fd,serial)
            # The capture fd is close-on-exec; no other process inherits it.
            require_users(uart.resolve(),{os.getpid()})
            env=dict(os.environ,BUNDLE=str(execution_bundle),SESSION=str(session))
            print("Launching XSDB once. Monitor xsdb.log and uart.log in another terminal.",flush=True)
            proc,master=launch_terminal([xsdb,str(session/RUNNER)],env)
            result["xsdb_started"]=True
            result["xsdb_terminal"]="dedicated_controlling_pty"
            terminal_open=True
            while proc.poll() is None:
                capture(fd,serial,.05)
                if terminal_open:terminal_open=drain_terminal(master,host,0)
            result["xsdb_exit_code"]=proc.returncode
            finish_terminal(master,host)
            deadline=time.monotonic()+.3
            while time.monotonic()<deadline:
                capture(fd,serial,max(0,min(.1,deadline-time.monotonic())))
            if proc.returncode!=0:raise RuntimeError("XSDB failed; see original log; power off")
            result["status"]="HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED"
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        stop_child(proc)
        if master is not None:os.close(master)
        if proc is not None:
            result["xsdb_exit_code"]=proc.returncode
            (session/"xsdb_exit_code.txt").write_text(str(proc.returncode)+"\n")
        if (session/"uart.log").is_file():result["uart_bytes"]=(session/"uart.log").stat().st_size
        (session/"host_session_result.json").write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps(result,indent=2),flush=True)
        print("Power off the KV260. Preserve this session; do not retry while powered.",flush=True)
    return 0 if result["status"]=="HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED" else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check-xsdb",action="store_true",help="offline vendor-wrapper smoke; no board access")
    for name in ("bundle","out","uart"):ap.add_argument("--"+name,type=Path)
    a=ap.parse_args()
    if a.check_xsdb:
        if any((a.bundle,a.out,a.uart)):ap.error("--check-xsdb is standalone")
        try:return check_xsdb()
        except (Exception,KeyboardInterrupt) as exc:
            print("Offline XSDB terminal smoke FAILED:",exc,file=sys.stderr)
            return 1
    if not all((a.bundle,a.out,a.uart)):ap.error("--bundle, --out, --uart required")
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    bundle=a.bundle.resolve(strict=True);session=a.out.resolve(strict=True)
    if (bundle.parent.parent!=base or bundle.name!="receipt" or
        session.parent!=base or not session.name.startswith("m08_m085_physical_startup_probe_") or
        not session.is_dir() or any(session.iterdir())):
        ap.error("use exact accepted bundle and fresh mktemp session under evidence root")
    print("Session:",session,flush=True)
    return run(bundle,session,a.uart)

if __name__=="__main__":raise SystemExit(main())
