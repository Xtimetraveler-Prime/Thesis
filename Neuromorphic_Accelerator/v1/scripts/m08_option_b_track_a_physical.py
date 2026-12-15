#!/usr/bin/env python3
"""Exact Option B Track A correctness-only cold launcher; reviewed one-shot release.

Offline verification does not touch the UART, JTAG, persistent attempt guard or
board. The independently reviewed trained AXI replay pin is mandatory.
"""
import argparse
import contextlib
import io
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time

PACK_SHA="3ae27376c296bfb1f5e890aa381eac83cd79af421a77e18cae6aaff89a1ba186"
PACK_BYTES=27835097
PACK_REV="475733e1218fd8fcf192aabb9636f21fea00b1bd"
RUNNER_SHA="16ccf5a0206f0b4a6f0ec4bf98001593ff21d77bf509f0d88bd89cd43977f8fd"
MANIFEST_SHA="67af7357a282abc665f0d52f45f3ba17fbb2302a6d11b24e537c031502cf8ca8"
ORIGINAL_RUNNER_SHA="9462a820097b7f0d29295925c4a3bf0844014456174b2797a75d30f508280cf7"
SMOKE_SHA="8c64a26c1699a2ea7dfef401a9ad1c34cc40056d88e543ea0ea541f714bea272"
PIXELS_SHA="5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3"
XSDB_PATH="/home/dna/Vivado/2025.2/Vivado/bin/xsdb"
ATTEMPT="m08_option_b_track_a_attempt_"+PACK_SHA+".json"
PREFIX="m08_option_b_track_a_physical_"
ARCHIVE="original_option_b_track_a_physical.tar.gz"
OFFLINE="M08_OPTION_B_TRACK_A_COLD_GATE_OFFLINE_ONLY"
SUCCESS="M08_OPTION_B_TRACK_A_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"
SELF="scripts/m08_option_b_track_a_physical.py"
TEST="tests/test_m08_option_b_track_a_physical.py"
DDR_BYTES=5477004
STAGE=struct.pack("<34I",0x5738304d,1,0x08000000,0,16,0,*([0]*28))
HOST_BACKSTOP_SECONDS=360
UART_LIMIT=512*1024
# Do not replace this with an operator-supplied value. Only a reviewed commit
# pinning the original trained report may open the cold execution path.
TRAINED_REPLAY_SHA="f6a9dd9d443866f9ef3160982c6114b5d966698a82cdfc937ee9e16b22600dbe"
TRAINED_REPLAY_BYTES=1269
# Parent 062f12b: 17/17 CI and owner-local guard/terminal qualification PASS.
# Exact release-head CI required before the supervised one-shot invocation.
RELEASE_REVIEWED=True


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def replay_report(raw):
    """Check the actual three-frame replay report's schema and traffic scope."""
    r=json.loads(raw)
    if (set(r)!={"status","ordinal","pixels_sha256","tracks","physical_authorized","accepted_exchanges_per_live"}
        or r["status"]!="M08_OPTION_B_AXI_FRAME_REPLAY_ONLY_KEEP_96"
        or type(r["ordinal"]) is not int or r["ordinal"]!=0
        or r["pixels_sha256"]!=PIXELS_SHA or r["physical_authorized"] is not False
        or type(r["accepted_exchanges_per_live"]) is not int or r["accepted_exchanges_per_live"]!=96
        or set(r["tracks"])!={"32","1000"}):
        raise ValueError("trained replay scope")
    for h,rows in r["tracks"].items():
        if type(rows) is not list or len(rows)!=3:raise ValueError("trained replay frame extent")
        for i,row in enumerate(rows,1):
            if (set(row)!={"frame","logical","backing","beats","cycles","backing_bytes"}
                or any(type(v) is not int for v in row.values()) or row["frame"]!=i
                or row["logical"]!=row["beats"] or row["backing_bytes"]!=16*row["beats"]
                or not 0<=row["backing"]<=row["logical"] or row["cycles"]<=0):
                raise ValueError("trained replay metric identity")
            if i==3:
                if any(row[k] for k in ("logical","backing","beats","backing_bytes")):
                    raise ValueError("empty frame traffic")
            elif not row["backing"]:
                raise ValueError("missing active frame reads")
        if any(rows[0][k]!=rows[1][k] for k in ("logical","backing","beats","backing_bytes")):
            raise ValueError("trace-dependent traffic")
        if h=="32" and (rows[0]["logical"],rows[0]["backing"],rows[0]["backing_bytes"])!=(2625,1413,42000):
            raise ValueError("Track A independent expected traffic")
        if h=="1000" and (rows[0]["logical"],rows[0]["backing"],rows[0]["backing_bytes"])!=(77845,6559,1245520):
            raise ValueError("Track B independently reviewed traffic")
    return r


def reviewed_replay(raw):
    if (raw is None or len(raw)!=TRAINED_REPLAY_BYTES
            or TRAINED_REPLAY_SHA is None or sha(raw)!=TRAINED_REPLAY_SHA):
        raise ValueError("exact independently accepted trained replay required")
    return replay_report(raw)


def require_release(raw):
    if not RELEASE_REVIEWED:
        raise ValueError("physical release LOCKED: owner-local guard/terminal and CI qualification required")
    return reviewed_replay(raw)


def validate(raw,rev):
    import m08_option_b_track_a_native_pack as pack
    q=pack.q
    d=q.records(q.exact(raw,PACK_SHA,"accepted NBO1 offline pack",PACK_BYTES))
    if len(d)!=143 or d["owner_revision.txt"].decode().strip()!=PACK_REV:
        raise ValueError("pack revision/ledger")
    if {k[7:] for k in d if k.startswith("inputs/")}!=set(pack.INPUTS):
        raise ValueError("pack source set")
    for name in pack.INPUTS:
        v=d["inputs/"+name]
        if v!=q.git_bytes(PACK_REV,name) or v!=q.git_bytes(rev,name) or v!=(q.ROOT/name).read_bytes():
            raise ValueError("pack source drift "+name)
    for name in (SELF,TEST):
        if (q.ROOT/name).read_bytes()!=q.git_bytes(rev,name):
            raise ValueError("uncommitted cold launcher "+name)
    r=json.loads(d["result.json"])
    if r!=dict(status=pack.PASS,physical_release=False,physical_authorized=False,board_access=False,
        boot_authorized=False,arm_authorized=False,attempt_reserved=False,xsdb_smoke_pass=True,
        native_replayed=True,loader_derived=True,trained_replay_verified=False,runner_sha256=RUNNER_SHA,
        debugger_staging_bytes=DDR_BYTES,xsdb_path=XSDB_PATH,manifest_sha256=MANIFEST_SHA):
        raise ValueError("offline pack result")
    q.exact(d["xsdb_smoke.log"],SMOKE_SHA,"actual offline XSDB smoke",104)
    original=q.exact(d["original_"+q.RUNNER],ORIGINAL_RUNNER_SHA,"accepted Test4 loader")
    runner=q.exact(d[q.RUNNER],RUNNER_SHA,"derived NBO1 loader")
    m=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"offline manifest"))
    # Replay exact nested native source and inventory; no new build.
    values,inv=pack.accepted_review(d["accepted_original_capture_review.tar.gz"],rev)
    aligned=pack.aligned_values(values,inv)
    # Recover the exact old manifest rows from the pinned historical Tcl table.
    block=original.decode("ascii").split("    set files {\n",1)[1].split("\n    }",1)[0]
    old={}
    for line in block.splitlines():
        name,size,digest=line.split()
        old[name]=dict(name=name,bytes=int(size),sha256=digest)
    for name,addr in re.findall(r"(?m)^\s+(\S+\.bin|\S+\.dtb|\S+\.cpio) (0x[0-9a-f]{8})$",original.decode("ascii")):
        if name in old:old[name]["address"]=int(addr,16)
    if set(old)!=set(pack.NAMES):raise ValueError("historical loader rows")
    derived,rows=pack.derive(original,old,aligned)
    if derived!=runner or rows!=m["payloads"]:raise ValueError("loader transformation replay")
    prefix=runner.split(b"if {[catch {m085_run} reason options]} {")
    if (len(prefix)!=2 or d["definitions_only.tcl"]!=prefix[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n'
        or d["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or d["tcl_syntax_stderr.txt"]):
        raise ValueError("Tcl proof")
    bundle={q.BIT:aligned["nbo1_option_b.bit"]}
    bundle.update({"payloads/"+name:aligned[key] for name,key in pack.NAMES.items()})
    if bundle!={k[len("candidate_bundle/"):]:v for k,v in d.items() if k.startswith("candidate_bundle/")}:
        raise ValueError("candidate bundle allowlist")
    if d["bound_linux.dtb"]!=values["application_candidate.dtb"]:
        raise ValueError("bound DT mismatch")
    reference=q.records(d["accepted_original_capture_review.tar.gz"])["host_only_expected_capture.bin"]
    q.exact(reference,pack.cap.CAPTURE_SHA,"host-only oracle",26276)
    return d,m,runner,bundle,reference


def prior_guards(base,rev):
    # Reuse the accepted final Option A guard chain; retain all thirteen.
    import m08_application_track_b_selected_trace_physical as selected
    from m08_m085_boot_integration_review import find_archive
    q=selected.q
    retained=selected.guards(base,rev)
    raw=find_archive(base,selected.ARCHIVE,"c419a8999414ce10fd90c6103ca4b9cb72cf7e57ab20410b55f8527fc2a00095").read_bytes()
    d=q.records(q.exact(raw,"c419a8999414ce10fd90c6103ca4b9cb72cf7e57ab20410b55f8527fc2a00095","final accepted Option A physical",168553260))
    if len(retained)!=12 or len(d)!=203 or any(d.get(k)!=v for k,v in retained.items()):
        raise ValueError("twelve historical guards changed")
    path=base/selected.ATTEMPT
    if path.is_symlink():raise ValueError("historical guard symlink")
    guard=q.exact(path.read_bytes(),"98c5778d70059b2582fedf298b6e604804d081f25238f187ef4e2ef2f3f15b2c","thirteenth consumed guard")
    if guard!=d["attempt.json"]:raise ValueError("thirteenth guard/archive mismatch")
    return dict(retained,consumed_track_b_selected_trace_attempt_json=guard)


def require_unused_attempt(base):
    path=base/ATTEMPT
    if path.exists() or path.is_symlink():
        raise ValueError("attempt already consumed")


def fresh_xsdb_smoke():
    """Use the existing dedicated PTY smoke, with no connect/target commands."""
    import m08_m085_startup_physical_session as host
    xsdb=shutil.which("xsdb")
    if not xsdb or str(Path(xsdb).resolve())!=XSDB_PATH:
        raise ValueError("exact reviewed XSDB required")
    log=io.StringIO()
    with contextlib.redirect_stdout(log):
        rc=host.check_xsdb()
    raw=log.getvalue().encode()
    if rc!=0 or raw.count(host.SMOKE_MARKER.encode())!=1:
        raise ValueError("fresh offline XSDB terminal smoke")
    return raw


def offline_preflight(base,rev,replay):
    """Read-only owner qualification; no UART, reserve, launch or board access."""
    reviewed_replay(replay)
    require_unused_attempt(base)
    prior=prior_guards(base,rev)
    if len(prior)!=13:
        raise ValueError("thirteen historical guards required")
    smoke=fresh_xsdb_smoke()
    require_unused_attempt(base)
    return prior,smoke


def reserve(base,out,rev,replay):
    require_release(replay)
    record=dict(pack_sha256=PACK_SHA,runner_sha256=RUNNER_SHA,manifest_sha256=MANIFEST_SHA,
        trained_replay_sha256=sha(replay),owner_revision=rev,session=str(out),
        operator_approved_cold_nbo1=True,ordinal=0,frames=1,hardware_trace=True,exchanges_per_live=96)
    path=base/ATTEMPT
    with path.open("x") as f:
        json.dump(record,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    fd=os.open(base,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
    return path.read_bytes()


def check_staged(session,bundle,manifest):
    for name in ("before","observed","after"):
        if (session/("stage_"+name+".bin")).read_bytes()!=STAGE:raise ValueError("M08W staging "+name)
    directory=session/"ddr_readbacks"
    rows=[r for r in manifest["payloads"] if "address" in r]
    if len(rows)!=6 or {p.name for p in directory.iterdir()}!={r["name"] for r in rows}:
        raise ValueError("DDR readback set")
    for row in rows:
        name=row["name"];actual=(directory/name).read_bytes()
        if actual!=bundle["payloads/"+name]:raise ValueError("DDR readback "+name)
    return True


def uart_structure(raw,gate):
    if re.search(rb"(?i)rcu.*(?:stall|lockup)|soft lockup|hard LOCKUP",raw):
        raise ValueError("scheduling fault")
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"uart").write_bytes(raw)
        (p/"gate.tcl").write_text(gate+r'''
set f [open [lindex $argv 0] rb]
set text [read $f]
close $f
if {[catch {nbo1_accept $text} reason]} {puts stderr $reason; exit 1}
puts PASS
''')
        result=subprocess.run(["tclsh",str(p/"gate.tcl"),str(p/"uart")],capture_output=True,timeout=10)
    if result.returncode or result.stdout!=b"PASS\n" or result.stderr:
        raise ValueError("NBO1 UART structure: "+result.stderr.decode(errors="replace"))


def run_host(session,uart,before_launch):
    import m08_m085_startup_physical_session as host
    import m08_application_control_phase2d2_physical as previous
    import m08_m085_qualified_physical_session as q
    result=dict(status="INCOMPLETE_OR_FAILED",xsdb_started=False,xsdb_exit_code=None,
        physical_acceptance=False,allocation_release_authorized=False)
    proc=None;master=None
    try:
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=XSDB_PATH:raise ValueError("exact reviewed XSDB required")
        with host.exclusive_uart(uart) as fd, (session/"prelaunch_uart.bin").open("xb+") as pre, \
                (session/"uart.log").open("xb") as serial, (session/"xsdb.log").open("xb") as terminal:
            result.update(uart_device=str(uart.resolve()),capture_pid=os.getpid(),exclusive_uart=True)
            result["prelaunch_initial_nul_bytes"]=previous.recovery_quiet_preflight(fd,pre)
            result["prelaunch_quiet_pass"]=True
            host.require_users(uart.resolve(),{os.getpid()})
            before_launch()
            env=dict(os.environ,BUNDLE=str(session/"verified_bundle"),SESSION=str(session))
            proc,master=host.launch_terminal([xsdb,str(session/q.RUNNER)],env)
            result.update(xsdb_started=True,xsdb_terminal="dedicated_controlling_pty")
            terminal_open=True;deadline=time.monotonic()+HOST_BACKSTOP_SECONDS
            while proc.poll() is None:
                if time.monotonic()>=deadline:raise RuntimeError("host deadline; power off")
                host.capture(fd,serial,.05)
                if serial.tell()>UART_LIMIT:raise RuntimeError("UART extent; power off")
                if terminal_open:terminal_open=host.drain_terminal(master,terminal,0)
            result["xsdb_exit_code"]=proc.returncode
            host.finish_terminal(master,terminal)
            deadline=time.monotonic()+.3
            while time.monotonic()<deadline:
                host.capture(fd,serial,max(0,min(.1,deadline-time.monotonic())))
            if proc.returncode or serial.tell()>UART_LIMIT:raise RuntimeError("XSDB failure or UART extent; power off")
            result["status"]="HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED"
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        host.stop_child(proc)
        if master is not None:os.close(master)
        if proc is not None:
            result["xsdb_exit_code"]=proc.returncode
            q.write(session,"xsdb_exit_code.txt",(str(proc.returncode)+"\n").encode())
        for name,key in (("uart.log","uart_bytes"),("prelaunch_uart.bin","prelaunch_bytes")):
            if (session/name).is_file():result[key]=(session/name).stat().st_size
        q.put_json(session,"host_session_result.json",result)
        print("Power off the KV260. Preserve original evidence; no retry.",flush=True)
    return result["status"]=="HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED"


def execute(base,out,archive,replay,uart,prepared,rev):
    require_release(replay)
    import m08_option_b_track_a_native_pack as pack
    import m08_application_physical as physical
    q=pack.q
    d,m,runner,bundle,reference=prepared
    # Recheck the exact gate on the execution invocation before UART access.
    prior,smoke=offline_preflight(base,rev,replay)
    uart=physical.uart_preflight(uart)
    session=out/"receipt";session.mkdir()
    result=dict(status="INCOMPLETE_OR_FAILED",host_complete=False,physical_ddr_verified=False,
        arm_observed=None,attempt_reserved=False,physical_acceptance=False,allocation_release_authorized=False,
        timing_measured=False)
    try:
        for name in (*pack.INPUTS,SELF,TEST):q.write(session,"inputs/"+name,(q.ROOT/name).read_bytes())
        q.write(session,"owner_revision.txt",(rev+"\n").encode())
        q.write(session,"accepted_"+pack.ARCHIVE,archive.read_bytes())
        q.write(session,"accepted_trained_axi_replay.json",replay)
        q.write(session,"fresh_xsdb_smoke.log",smoke)
        for name,v in prior.items():q.write(session,name,v)
        q.write(session,"manifest.json",d["manifest.json"])
        q.write(session,q.RUNNER,runner);q.syntax_check(runner,session)
        for name,v in bundle.items():q.write(session,"verified_bundle/"+name,v)
        def before_launch():
            guard=reserve(base,out,rev,replay)
            result["attempt_reserved"]=True
            q.write(session,"attempt.json",guard)
        ok=run_host(session,uart,before_launch)
        if (session/"uart.log").is_file():
            raw=(session/"uart.log").read_bytes()
            if b"NBO1 op=3 rc=0 state=3 " in raw:result["arm_observed"]=True
        if not ok:raise ValueError("host incomplete; preserve evidence")
        result["host_complete"]=True
        check_staged(session,bundle,m);result["physical_ddr_verified"]=True
        uart_structure(raw,pack.GATE)
        observed=pack.cap.decode_uart(raw)
        q.write(session,"observed_capture.bin",observed)
        print("Capture complete. Power off now; host-only numerical review.",flush=True)
        checked=pack.cap.compare_capture(observed,reference)
        q.put_json(session,"capture_comparison.json",checked)
        result.update(status=SUCCESS,arm_observed=True,**{k:checked[k] for k in ("bytes","sha256","matched_rows","matched_fields")})
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"application_session_result.json",result)
        q.seal(out,ARCHIVE);print(json.dumps(result,indent=2));print(out/ARCHIVE)
        print("Power off the KV260; do not retry.",flush=True)
    return 0 if result["status"]==SUCCESS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only",action="store_true")
    mode.add_argument("--run-nbo1",action="store_true")
    p.add_argument("--pack",type=Path,required=True);p.add_argument("--replay",type=Path)
    p.add_argument("--out",type=Path);p.add_argument("--approve-cold-nbo1",action="store_true")
    p.add_argument("--uart",type=Path,default=Path("/dev/ttyUSB1"))
    a=p.parse_args()
    try:
        replay=None if a.replay is None else a.replay.read_bytes()
        reviewed_replay(replay)
        if a.run_nbo1:
            require_release(replay) # before any device or guard operation
            if not a.approve_cold_nbo1 or a.out is None:raise ValueError("explicit cold CLI approval and fresh output required")
        elif a.approve_cold_nbo1 or a.out is not None:raise ValueError("offline only")
        import m08_option_b_track_a_native_pack as pack
        q=pack.q
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=a.pack.resolve(strict=True)
        if a.pack.is_symlink() or archive.parent.parent!=base or archive.name!=pack.ARCHIVE:
            raise ValueError("exact owner original required")
        rev=q.current_revision();prepared=validate(archive.read_bytes(),rev)
        with tempfile.TemporaryDirectory() as tmp:q.syntax_check(prepared[2],Path(tmp))
        if a.verify_only:
            prior,smoke=offline_preflight(base,rev,replay)
            print(json.dumps(dict(status=OFFLINE,owner_revision=rev,pack_sha256=PACK_SHA,runner_sha256=RUNNER_SHA,
                manifest_sha256=MANIFEST_SHA,debugger_staging_bytes=DDR_BYTES,
                replay_schema_checked=True,trained_replay_sha256=sha(replay),pixels_sha256=PIXELS_SHA,
                historical_guards_verified=len(prior),xsdb_path=XSDB_PATH,xsdb_smoke_pass=True,
                xsdb_smoke_sha256=sha(smoke),xsdb_smoke_log=smoke.decode(),
                release_reviewed=RELEASE_REVIEWED,physical_authorized=False,board_access=False,
                attempt_reserved=False,attempt_already_consumed=False),indent=2))
            return 0
        out=a.out.resolve(strict=True)
        if a.out.is_symlink() or out.parent!=base or not out.name.startswith(PREFIX) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh physical output required")
        return execute(base,out,archive,replay,a.uart,prepared,rev)
    except (Exception,KeyboardInterrupt) as exc:
        print("NBO1 cold gate refused:",exc,file=sys.stderr);return 1


if __name__=="__main__":raise SystemExit(main())
