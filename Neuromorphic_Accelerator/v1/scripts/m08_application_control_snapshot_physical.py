#!/usr/bin/env python3
"""Distinct exact diagnostic BL31 cold physical experiment, same workload/protection.
The reviewed native original is the package identity; derive only the pinned
loader and manifest, never rebuild accepted firmware or consume prior guards.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time

import m08_application_control_snapshot_native as candidate
import m08_application_control_snapshot as snap
import m08_application_track_a_profile_physical as prior
from m08_m085_boot_integration_review import find_archive

q=prior.q
pn=prior.pn
physical=prior.physical
host=prior.host
capture=prior.capture
clock_evidence=prior.clock_evidence
check_staged=prior.check_staged
scheduling_evidence=prior.scheduling_evidence
recovery_quiet_preflight=prior.recovery_quiet_preflight
PACK_SHA="a03dbf64d3eb739406c40e4d1a54466b43931c68919e0d184fa9beab236a3104"
PACK_BYTES=12760600
OWNER="1eb2fdb93bb1fe714c8ff9bdae33eedea1da30fc"
ELF_SHA="7a170a7ba15e7e7f89222fc10c687b04762ad4aa85f25bc3c797b4e3eb123cc9"
RUNNER_SHA="f83f544c6fddb7d00b186e71226e890ccb4867ed19818ab65c404dbc6c379256"
MANIFEST_SHA="ea9483255c8e32648ac4c43a02451ba509d6281d8cbe64c0c209339f02223556"
INVENTORY_SHA="5b73c1b640a916fed0526d32c18003e02845ca28426a6b272640ca1d176837c8"
DELTA_SHA="e7f08609554e147054cf8735038b992cc6e14d60a4dee855b3412cd8338ebc11"
DIAGNOSTIC_SHA="76437546f29b61d597cea8e1d267209f36ca769f84bbd8153105cd56353e6017"
DDR_BYTES=6595204
LOADS=((0x1000,61440,5,"ca4d76b2ebe3897a5c8c04cee44501f9c4b0b34c0b434f93c5737bbe52cce0ec"),
       (0x10000,126976,6,"c7ba02ef535065fa195c5d274cf22b00c3b23cfa7c62553fdee5fd35264e4fc0"))
ATTEMPT="m08_application_track_a_full1024_control_snapshot_attempt_"+PACK_SHA+".json"
ARCHIVE="original_control_snapshot_physical.tar.gz"
PREFIX="m08_control_snapshot_physical_"
SELF="scripts/m08_application_control_snapshot_physical.py"
TEST="tests/test_m08_application_control_snapshot_physical.py"
SUCCESS="NPS1_TRACK_A_FULL1024_CONTROL_SNAPSHOT_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"

def baseline_bytes(base):
    old=prior.baseline_bytes(base)
    phys=candidate.physical_receipt(find_archive(base,prior.ARCHIVE,candidate.PHYSICAL_SHA).read_bytes())
    path=find_archive(base,prior.candidate.ARCHIVE,prior.PACK_SHA)
    if path.read_bytes()!=phys["accepted_"+prior.candidate.ARCHIVE]:
        raise ValueError("prior package mismatch")
    return old,phys,path

def prior_guard(base,baseline):
    old,phys,_=baseline
    guards=prior.prior_guard(base,old)
    if any(phys[n]!=v for n,v in guards.items()):
        raise ValueError("prior consumed guard mismatch")
    g=q.exact((base/prior.ATTEMPT).read_bytes(),candidate.GUARD_SHA,"consumed profile guard")
    if g!=phys["attempt.json"]:raise ValueError("profile guard mismatch")
    return dict(guards,**{"consumed_profile_attempt.json":g})

def derive(old,manifest,segs):
    """Only two payload rows, one moved RW start, title and UART structure."""
    s=q.exact(old[q.RUNNER],prior.RUNNER_SHA,"accepted profile runner").decode("ascii")
    once=snap.source.once
    s=once(s,"# M08.5 distinct NPS1 Track A full1024 exclusive profile, XSDB 2025.2.",
           "# M08.5 distinct NPS1 Track A full1024 control snapshot, XSDB 2025.2.")
    if len(segs)!=2:raise ValueError("diagnostic LOAD count")
    rows=[]
    for row in manifest["payloads"]:
        r=dict(row)
        for i,(addr,v,flags) in enumerate(segs):
            if r["name"]=="bl31_load%d.bin"%i:
                a,n,f,digest=LOADS[i]
                if (addr,len(v),flags,q.sha(v))!=(a,n,f,digest):
                    raise ValueError("diagnostic LOAD identity")
                s=once(s,"%s %d %s"%(r["name"],r["bytes"],r["sha256"]),
                       "%s %d %s"%(r["name"],len(v),q.sha(v)))
                r.update(bytes=len(v),sha256=q.sha(v),address=addr)
        rows.append(r)
    s=once(s,"bl31_load1.bin 0x0000f000","bl31_load1.bin 0x00010000")
    a='    if {$count!=434176} {error "NPS1 capture byte count"}'
    s=once(s,a,a+'''
    if {[regexp -all {NPS1_CONTROL_} $text]!=4} {error "NPS1 control snapshot count"}
    set last $b
    foreach marker [list {NPS1_CONTROL_PROFILE v=1 } {NPS1_CONTROL_TICKS first } {NPS1_CONTROL_TICKS service } {NPS1_CONTROL_TICKS tail }] {
        set at [string first $marker $text]
        if {$at <= $last || $at != [string last $marker $text] || $at >= [string first {M08_APPLICATION_OWNER terminal} $text]} {error "NPS1 control snapshot order"}
        set last $at
    }''')
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows if "address" in r)
    if len(spans)!=6 or sum(z-a for a,z in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("staging extents")
    if spans[:2]!=[(0x1000,0x10000),(0x10000,0x2f000)]:
        raise ValueError("secure reserved BL31 span")
    runner=q.exact(s.encode("ascii"),RUNNER_SHA,"reviewed derived runner")
    m=dict(manifest,payloads=rows)
    m.update(profile="NPS1_TRACK_A_FULL1024_CONTROL_SNAPSHOT_OFFLINE_ONLY",
             owner_revision=OWNER,bl31_sha256=ELF_SHA,runner_sha256=RUNNER_SHA,
             original_runner_sha256=prior.RUNNER_SHA,debugger_staging_bytes=DDR_BYTES,
             control_snapshot_native_sha256=PACK_SHA,control_snapshot=True)
    encoded=q.exact((json.dumps(m,indent=2)+"\n").encode(),MANIFEST_SHA,"reviewed derived manifest")
    return runner,m,encoded

def validate(raw,rev,baseline):
    d=q.records(q.exact(raw,PACK_SHA,"accepted diagnostic BL31 original",PACK_BYTES))
    if len(d)!=214 or d["owner_revision.txt"].decode().strip()!=OWNER:
        raise ValueError("native diagnostic receipt identity")
    old_baseline,phys,path=baseline
    old_raw=path.read_bytes()
    if d["accepted_"+prior.candidate.ARCHIVE]!=old_raw or old_raw!=phys["accepted_"+prior.candidate.ARCHIVE]:
        raise ValueError("nested accepted profile package")
    old,m,values,reference=prior.validate(old_raw,rev,old_baseline)
    sources={n[7:]:v for n,v in d.items() if n.startswith("inputs/")}
    physical_sources={n[7:]:v for n,v in phys.items() if n.startswith("inputs/")}
    if len(sources)!=140 or len(physical_sources)!=130 or set(sources)!=set(physical_sources)|set(candidate.PHASE1_FILES)|set(candidate.NEW_FILES):
        raise ValueError("diagnostic source set")
    for n,v in sources.items():
        if v!=q.git_bytes(OWNER,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("diagnostic source drift "+n)
        if n in physical_sources and v!=physical_sources[n]:
            raise ValueError("physical source drift "+n)
    for n in (SELF,TEST):
        if (q.ROOT/n).read_bytes()!=q.git_bytes(rev,n):raise ValueError("uncommitted launcher "+n)
    for n in ("original_consumed_attempt.json","consumed_trace_off_attempt.json","consumed_packed_attempt.json"):
        if d[n]!=phys[n]:raise ValueError("archived consumed guard "+n)
    if d["consumed_profile_attempt.json"]!=phys["attempt.json"]:raise ValueError("archived profile guard")
    r=json.loads(d["result.json"])
    if (r["status"]!=candidate.PASS or r["binding_sha256"]!=prior.candidate.BINDING_SHA or r["bl31_sha256"]!=ELF_SHA or
        r["bl31_bytes"]!=666112 or r["linked_instruction_words"]!=10915 or r["changed_instruction_words"]!=9094 or
        r["bl31_built"] is not True or any(r.get(k) is not False for k in ("loader_created","board_access","physical_release",
         "boot_authorized","arm_authorized","linux_rebuilt","bitstream_created","pmu_rebuilt","fsbl_rebuilt"))):
        raise ValueError("native diagnostic terminal")
    for n in ("binding/binding.json","binding/m08_application_package.h","boot_layout.json"):
        if d[n]!=old[n]:raise ValueError("retained binding/layout "+n)
    if {n:v for n,v in d.items() if n.startswith("upstream/")}!={n:v for n,v in old.items() if n.startswith("upstream/")}:
        raise ValueError("vendor source drift")
    delta=snap.candidate(path)
    if {n[11:]:v for n,v in d.items() if n.startswith("diagnostic/")}!=delta:
        raise ValueError("diagnostic source replay")
    q.exact(d["diagnostic_sources.json"],DIAGNOSTIC_SHA,"reviewed diagnostic manifest")
    effective=candidate.verify_overlay({n[10:]:v for n,v in old.items() if n.startswith("effective/")},delta)
    if effective!={n[10:]:v for n,v in d.items() if n.startswith("effective/")}:
        raise ValueError("effective TF-A overlay")
    if not candidate.native.build_log_ok(d["build.txt"].decode()):raise ValueError("native build log")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"reviewed diagnostic BL31",666112)
    binding=json.loads(d["binding/binding.json"])["binding"]
    segs=candidate.linked(elf,binding)
    inv=json.loads(q.exact(d["bl31_inventory.json"],INVENTORY_SHA,"reviewed diagnostic inventory"))
    if inv["retained_boot_payloads"]!=m["payloads"] or inv["binding_sha256"]!=prior.candidate.BINDING_SHA or inv["physical_authorized"] is not False:
        raise ValueError("retained boot payloads")
    for i,(a,v,f) in enumerate(segs):
        name="bl31_load%d.bin"%i
        if v!=d["bl31_loads/"+name] or inv["loads"][i]!={"name":name,"address":a,"bytes":len(v),"flags":f,"sha256":q.sha(v)}:
            raise ValueError("linked diagnostic payload")
        values[name]=v
    words=json.loads(q.exact(d["instruction_delta.json"],DELTA_SHA,"reviewed diagnostic instruction delta"))
    if prior.candidate.machine_delta(elf,d["bl31_disassembly.txt"],old)!=words:
        raise ValueError("instruction delta replay")
    runner,m,encoded=derive(old,m,segs)
    for row in m["payloads"]:
        q.exact(values[row["name"]],row["sha256"],row["name"],row["bytes"])
    d[q.RUNNER]=runner;d["manifest.json"]=encoded;d[q.BIT]=old[q.BIT];d["bound_linux.dtb"]=old["bound_linux.dtb"]
    return d,m,values,reference

def reserve(base,out,rev):
    record={"pack_sha256":PACK_SHA,"runner_sha256":RUNNER_SHA,"manifest_sha256":MANIFEST_SHA,
            "owner_revision":rev,"session":str(out),"operator_approved_cold_nps1":True,
            "frames":1024,"hardware_trace":False,"component_profile":True,"control_snapshot":True}
    with (base/ATTEMPT).open("x") as f:
        json.dump(record,f,indent=2);f.write("\n");f.flush();os.fsync(f.fileno())
    return (base/ATTEMPT).read_bytes()


def run_host(session,uart,before_launch):
    """Application-only host; use unchanged shared UART and PTY primitives."""
    result={"status":"INCOMPLETE_OR_FAILED","xsdb_started":False,
        "xsdb_exit_code":None,"arm_enabled":False,"physical_release":False,
        "pack_sha256":PACK_SHA,"runner_sha256":RUNNER_SHA,
        "manifest_sha256":MANIFEST_SHA,"debugger_staging_bytes":DDR_BYTES,
        "cold_nps1_operator_approved":True,"allocation_release_authorized":False}
    proc=None;master=None
    try:
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=physical.XSDB_PATH:
            raise ValueError("source exact reviewed Vivado 2025.2 XSDB")
        with host.exclusive_uart(uart) as fd, (session/"prelaunch_uart.bin").open("xb+") as pre, \
                (session/"uart.log").open("xb") as serial, (session/"xsdb.log").open("xb") as terminal:
            result.update(uart_device=str(uart.resolve()),capture_pid=os.getpid(),exclusive_uart=True)
            result["prelaunch_initial_nul_bytes"]=recovery_quiet_preflight(fd,pre)
            result["prelaunch_quiet_pass"]=True
            host.require_users(uart.resolve(),{os.getpid()})
            # Reserve after the quiet gate, before the first possible XSDB
            # invocation. Failure after reservation still consumes the guard.
            before_launch()
            env=dict(os.environ,BUNDLE=str(session/"verified_bundle"),SESSION=str(session))
            print("Launching XSDB once. Monitor xsdb.log and uart.log.",flush=True)
            proc,master=host.launch_terminal([xsdb,str(session/q.RUNNER)],env)
            result.update(xsdb_started=True,xsdb_terminal="dedicated_controlling_pty")
            terminal_open=True
            deadline=time.monotonic()+pn.HOST_BACKSTOP_SECONDS
            while proc.poll() is None:
                if time.monotonic()>=deadline:raise RuntimeError("host session deadline; power off")
                host.capture(fd,serial,.05)
                if serial.tell()>pn.UART_LIMIT:raise RuntimeError("UART extent exceeded; power off")
                if terminal_open:terminal_open=host.drain_terminal(master,terminal,0)
            result["xsdb_exit_code"]=proc.returncode
            host.finish_terminal(master,terminal)
            deadline=time.monotonic()+.3
            while time.monotonic()<deadline:
                host.capture(fd,serial,max(0,min(.1,deadline-time.monotonic())))
            if proc.returncode!=0:raise RuntimeError("XSDB failed; see original log; power off")
            if serial.tell()>pn.UART_LIMIT:raise RuntimeError("UART extent exceeded; power off")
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
        print(json.dumps(result,indent=2),flush=True)
        print("Power off the KV260. Preserve this session; no automatic retry.",flush=True)
    return 0 if result["status"]=="HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED" else 1


def execute(base,out,archive,uart):
    rev=q.current_revision();raw=archive.read_bytes()
    baseline=baseline_bytes(base)
    d,m,values,reference=validate(raw,rev,baseline)
    guards=prior_guard(base,baseline)
    uart=physical.uart_preflight(uart)
    session=out/"receipt";session.mkdir()
    result={"status":"INCOMPLETE_OR_FAILED","host_complete":False,"physical_ddr_verified":False,
        "arm_observed":None,"attempt_reserved":False,"physical_acceptance":False,
        "allocation_release_authorized":False}
    try:
        for n,v in d.items():
            if n.startswith("inputs/"):q.write(session,n,v)
        for n in (SELF,TEST):q.write(session,"inputs/"+n,(q.ROOT/n).read_bytes())
        q.write(session,"owner_revision.txt",(rev+"\n").encode())
        q.write(session,"accepted_"+candidate.ARCHIVE,raw)
        for n,v in guards.items():q.write(session,n,v)
        for n in ("manifest.json","binding/binding.json","bound_linux.dtb",q.RUNNER):
            q.write(session,n,d[n])
        q.syntax_check(d[q.RUNNER],session)
        q.write(session,"verified_bundle/"+q.BIT,d[q.BIT])
        for n,v in values.items():q.write(session,"verified_bundle/payloads/"+n,v)
        def before_launch():
            attempt=reserve(base,out,rev)
            result["attempt_reserved"]=True
            q.write(session,"attempt.json",attempt)
        rc=run_host(session,uart,before_launch)
        if (session/"uart.log").is_file():
            uart_data=(session/"uart.log").read_bytes()
            if b"NPS1 op=3 rc=0 state=3 " in uart_data:result["arm_observed"]=True
        if rc:raise ValueError("host incomplete or failed; preserve original evidence")
        result["host_complete"]=True
        if not check_staged(session,values,m):raise ValueError("physical staging")
        result["physical_ddr_verified"]=True
        captured=capture(uart_data)
        q.write(session,"inference_capture.bin",captured)
        # Board may be powered off now; no target access during CPU review.
        print("Capture complete. Power off now; reviewing retained bytes offline.",flush=True)
        checked=pn.profile.review_capture(captured,reference)
        summary=prior.component_summary(checked)
        q.put_json(session,"component_timing_summary.json",summary)
        q.put_json(session,"uart_numeric_review.json",checked)
        clock=clock_evidence(uart_data)
        q.put_json(session,"clock_evidence.json",clock)
        internal=snap.review_uart(uart_data,summary["components"]["smc"]["sum_ns"])
        q.put_json(session,"control_snapshot_review.json",internal)
        scheduling=scheduling_evidence(uart_data)
        q.put_json(session,"scheduling_evidence.json",scheduling)
        result.update(arm_observed=True,frames=checked["frames"],
            capture_bytes=len(captured),commands=checked["commands"],
            verified_output_counts=checked["frames"]*10,clocksource=clock["clocksource"],
            median_service_ns=checked["median_service_ns"],p95_service_ns=checked["p95_service_ns"],
            sum_service_ns=checked["sum_service_ns"],population_span_ns=checked["population_span_ns"],
            component_summary_sha256=q.sha((session/"component_timing_summary.json").read_bytes()),
            control_snapshot_sha256=q.sha((session/"control_snapshot_review.json").read_bytes()),
            total_profiler_overhead_measured=False,
            rcu_or_lockup_warnings=scheduling["warning_count"])
        if scheduling["warning_count"]:raise ValueError("RCU or lockup warnings; timing acceptance refused; numeric evidence retained")
        result["status"]=SUCCESS
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"application_session_result.json",result)
        q.seal(out,ARCHIVE)
        print(json.dumps(result,indent=2));print(out/ARCHIVE,flush=True)
        print("Power off the KV260; do not retry.",flush=True)
    return 0 if result["status"]==SUCCESS else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run-control-snapshot-full1024",action="store_true")
    mode.add_argument("--verify-only",action="store_true")
    p.add_argument("--approve-cold-nps1",action="store_true")
    p.add_argument("--out",type=Path)
    p.add_argument("--uart",type=Path,default=physical.UART_DEVICE)
    a=p.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,candidate.ARCHIVE,PACK_SHA)
        if a.verify_only:
            if a.approve_cold_nps1 or a.out is not None:raise ValueError("offline verification only")
            baseline=baseline_bytes(base)
            d,m,values,reference=validate(archive.read_bytes(),q.current_revision(),baseline)
            prior_guard(base,baseline)
            if (base/ATTEMPT).exists():raise ValueError("profile attempt already consumed")
            with tempfile.TemporaryDirectory() as tmp:q.syntax_check(d[q.RUNNER],Path(tmp))
            print("NPS1_TRACK_A_FULL1024_CONTROL_SNAPSHOT_EXACT_PACKAGE_OFFLINE_PASS")
            return 0
        if not a.approve_cold_nps1 or a.out is None:raise ValueError("explicit cold approval and output required")
        out=a.out.resolve(strict=True)
        if out.parent!=base or not out.name.startswith(PREFIX) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh full1024 physical output required")
        if (base/ATTEMPT).exists():raise ValueError("full1024 attempt already consumed")
        xsdb=shutil.which("xsdb")
        if not xsdb or str(Path(xsdb).resolve())!=physical.XSDB_PATH:
            raise ValueError("source exact reviewed Vivado 2025.2 XSDB")
        for tool in ("tclsh","sha256sum","cmp","fuser"):
            if not shutil.which(tool):raise ValueError("missing "+tool)
        return execute(base,out,archive,a.uart)
    except (Exception,KeyboardInterrupt) as exc:
        print("Full1024 gate refused:",exc,file=sys.stderr)
        print("Power off the KV260; do not retry automatically.",file=sys.stderr)
        return 1


if __name__=="__main__":raise SystemExit(main())
