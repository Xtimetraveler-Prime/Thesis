#!/usr/bin/env python3
"""One supervised cold Test4, bound to independently accepted native pack.

No build, warm retry, post-release debugger access, rearm or allocation free.
"""
import argparse
import json
from pathlib import Path
import shutil
import sys

import m08_m085_test4_full_native_pack as pack
import m08_m085_test4_uart_review as review
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
from m08_m085_boot_integration_review import find_archive

ROOT=q.ROOT
PACK_REV="6dc103c067d4ee485c905c269b09616f857f1b4d"
PACK_SHA="43850d0d1c493981c4f039fbb98a65a72124576ffcb66aeed51d7a3da2f3fb79"
PACK_BYTES=60852521
MANIFEST_SHA="0b1d8d42575e519eef587fde5a8a6145fa42a1aa56c595d31c226fb64b51297e"
RUNNER_SHA="9462a820097b7f0d29295925c4a3bf0844014456174b2797a75d30f508280cf7"
IMAGE_SHA="e71f9d78c715f9d83d715a506c458c6648203eb2e0d92a6ace9f090a87ce8576"
VMLINUX_SHA="4bac2deb98013d11eb26d29dbea836a1f7e5cb77f4177ae7611a63d945c88327"
INIT_SHA="8ddd8d2a360871a77d0b66b7c180629d96b30f2866dc5f474b0fd0eb47210901"
INITRD_SHA="434ebdbfd3a5a966296600f855e2720afcd7154b8d7ae3044a17d9c0b0c4b594"
INPUT_SHA="9a6b7137b1f1a449a2d4ffb744447ebcac27d2af4edc127e9b85636baf35a33e"
DDR_BYTES=5427972
SMOKE_SHA="8c64a26c1699a2ea7dfef401a9ad1c34cc40056d88e543ea0ea541f714bea272"
SMOKE_BYTES=104
ATTEMPT_NAME="m08_m085_test4_full_attempt_"+PACK_SHA+".json"
ARCHIVE="original_test4_full_physical.tar.gz"
DIR_PREFIX="m08_m085_test4_full_physical_"
SELF="scripts/m08_m085_test4_full_physical.py"
TEST="tests/test_m08_m085_test4_full_physical.py"
SUCCESS="TEST4_FULL_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"

def validate(raw,rev):
    d=q.records(q.exact(raw,PACK_SHA,"independently accepted Test4 native pack",PACK_BYTES))
    if len(d)!=194 or d["owner_revision.txt"].decode().strip()!=PACK_REV:
        raise ValueError("Test4 ledger/revision")
    names={k.removeprefix("inputs/") for k in d if k.startswith("inputs/")}
    if len(names)!=133 or names!=set(pack.inputs()):
        raise ValueError("Test4 source inventory")
    for n in names:
        v=d["inputs/"+n]
        if v!=q.git_bytes(PACK_REV,n) or v!=q.git_bytes(rev,n) or v!=(ROOT/n).read_bytes():
            raise ValueError("Test4 source drift: "+n)
    for n in (SELF,TEST):
        if (ROOT/n).read_bytes()!=q.git_bytes(rev,n):
            raise ValueError("uncommitted physical launcher: "+n)
    r=json.loads(d["result.json"])
    m=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"accepted Test4 manifest"))
    if (r.get("status")!=pack.PASS or r.get("stage")!="COMPLETE" or r.get("payloads")!=8 or
        any(r.get(k) is not True for k in ("linux_built","init_built","xsdb_smoke_pass")) or
        any(r.get(k) is not False for k in ("board_access","bitstream_created","bl31_built","pmu_rebuilt")) or
        r.get("manifest_sha256")!=MANIFEST_SHA or m.get("owner_revision")!=PACK_REV or
        m.get("accepted_test3_sha256")!=pack.TEST3_SHA or
        m.get("accepted_test3_pack_sha256")!=pack.prior.PACK_SHA or
        m.get("xmpu_region_words")!=[0x7fe00,0x7fe00] or
        m.get("contains_conditional_arm") is not True or
        tuple(m.get(k) for k in ("commands_expected","captures_expected","comparisons_expected",
                               "expected_capture_bytes","expected_axi_read_bytes","expected_axi_write_bytes"))
        !=(75,25,512,71936,12800,6400)):
        raise ValueError("Test4 preflight status")
    for obj in (r,m):
        if (obj.get("profile")!=pack.PROFILE or obj.get("runner_sha256")!=RUNNER_SHA or
            obj.get("bitstream_sha256")!=q.BIT_SHA or obj.get("pmu_sha256")!=pack.prior.PMU_SHA or
            obj.get("bl31_sha256")!=pack.prior.ELF_SHA or obj.get("debugger_staging_bytes")!=DDR_BYTES or
            any(obj.get(k) is not False for k in ("physical_release","arm_enabled","boot_authorized"))):
            raise ValueError("Test4 identity or offline flags")
    before=pack.original_records(d["accepted_original_test3_physical.tar.gz"],rev)
    console=q.records(q.exact(d["accepted_original_console_review.tar.gz"],pack.CONSOLE_SHA,
                               "accepted console original",pack.CONSOLE_BYTES))
    if d["resolved.config"]!=q.exact(console["resolved.config"],pack.CONFIG_SHA,"closed configuration",41031):
        raise ValueError("kernel configuration drift")
    pack.linux.verify_config(d["resolved.config"].decode())
    for n in pack.KERNEL_FILES:
        if d["effective_kernel/"+n]!=d["inputs/kernel/"+n]:
            raise ValueError("effective kernel source: "+n)
    workload=q.exact(d["workload/input_pool.bin"],INPUT_SHA,"original input",65536)
    if workload!=pack.capture.input_image():raise ValueError("original input changed")
    header="static const unsigned char m085_review_input[65536] = {\n"
    header+="\n".join(",".join("0x%02x"%v for v in workload[i:i+16])+"," for i in range(0,len(workload),16))
    header+="\n};\n"
    if d["effective_kernel/m085_review_input.h"]!=header.encode():
        raise ValueError("embedded input header")
    image=q.exact(d["Image"],IMAGE_SHA,"reviewed Linux Image",4648968)
    q.exact(d["vmlinux"],VMLINUX_SHA,"reviewed linked kernel",5410000)
    q.exact(d["full_static_owner.o"],"f36d844b898d8032c3c8ff2abe8257ac70dac5442ab24fde43d4a7c2c06b9673",
            "reviewed full owner object",92832)
    init=q.exact(d["init.elf"],INIT_SHA,"reviewed PID1",2704)
    initrd=q.exact(d["initramfs.cpio"],INITRD_SHA,"reviewed initramfs",3300)
    if pack.console.cpio(init)!=initrd:raise ValueError("initramfs reconstruction")
    if (r.get("image_sha256"),r.get("vmlinux_sha256"),r.get("init_sha256"),
        r.get("initrd_sha256"),r.get("workload_sha256"))!=(IMAGE_SHA,VMLINUX_SHA,INIT_SHA,INITRD_SHA,INPUT_SHA):
        raise ValueError("native result identity")
    a,z,values,total,plan=pack.payloads(before,image,initrd)
    if list(z.values())!=m["payloads"] or total!=DDR_BYTES or plan!=m["layout"]:
        raise ValueError("Test4 layout/manifest")
    for n,v in values.items():
        if d["payloads/"+n]!=v:raise ValueError("Test4 payload drift: "+n)
    if d[q.BIT]!=before[q.BIT] or d["original_"+q.RUNNER]!=before[q.RUNNER]:
        raise ValueError("original bit or runner")
    runner=q.exact(pack.derive_runner(before[q.RUNNER],a,z),RUNNER_SHA,"reviewed Test4 runner")
    if d[q.RUNNER]!=runner:raise ValueError("runner reconstruction")
    defs=runner.split(b"if {[catch {m085_run} reason options]} {")
    if len(defs)!=2 or d["definitions_only.tcl"]!=defs[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n' or \
       d["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or d["tcl_syntax_stderr.txt"]:
        raise ValueError("Tcl syntax proof")
    verify_smoke(d["xsdb_smoke.log"],r)
    return d

def verify_smoke(raw,result):
    # The accepted native PTY output contains CR and ANSI erase-line bytes.
    # Pin the original raw bytes, not a normalized or idealized transcript.
    q.exact(raw,SMOKE_SHA,"reviewed Test4 XSDB smoke log",SMOKE_BYTES)
    expected_path=pack.prior.pack.previous.XSDB_PATH
    xsdb=shutil.which("xsdb")
    if result.get("xsdb_path")!=expected_path:
        raise ValueError("archived XSDB path differs from accepted path")
    if not xsdb or str(Path(xsdb).resolve())!=expected_path:
        raise ValueError("current XSDB path differs from accepted path; source Vivado 2025.2 settings64.sh")

def reserve_attempt(base,out,rev):
    with (base/ATTEMPT_NAME).open("x") as f:
        json.dump({"profile":pack.PROFILE,"pack_sha256":PACK_SHA,"owner_revision":rev,
                   "session":str(out),"operator_approved_cold_test4":True},f,indent=2)
        f.write("\n")
    return (base/ATTEMPT_NAME).read_bytes()

def prepare(d,raw,session,rev,attempt):
    for name in (*pack.inputs(),SELF,TEST):
        q.write(session,"inputs/"+name,(ROOT/name).read_bytes())
    q.write(session,"owner_revision.txt",(rev+"\n").encode())
    q.write(session,"attempt.json",attempt)
    q.write(session,"accepted_original_test4_full_native_pack.tar.gz",raw)
    for name in ("manifest.json","original_"+q.RUNNER,q.RUNNER):
        q.write(session,name,d[name])
    q.syntax_check(d[q.RUNNER],session)
    for name in (q.BIT,*("payloads/"+r["name"] for r in json.loads(d["manifest.json"])["payloads"])):
        q.write(session,"verified_bundle/"+name,d[name])
    return {"profile":pack.PROFILE,"pack_sha256":PACK_SHA,"manifest_sha256":MANIFEST_SHA,
            "runner_sha256":RUNNER_SHA,"bitstream_sha256":q.BIT_SHA,
            "bl31_sha256":pack.prior.ELF_SHA,"pmu_sha256":pack.prior.PMU_SHA,
            "debugger_staging_bytes":DDR_BYTES,"contains_conditional_arm":True,
            "cold_test4_operator_approved":True,"allocation_release_authorized":False}

def physical(base,archive,out,uart):
    rev=q.current_revision()
    raw=archive.read_bytes()
    data=validate(raw,rev)
    attempt=reserve_attempt(base,out,rev)
    session=out/"receipt";session.mkdir()
    result={"status":"INCOMPLETE_OR_FAILED","profile":pack.PROFILE,
            "host_complete":False,"arm_observed":None,"physical_ddr_verified":False,
            "allocation_release_authorized":False,"physical_release":False}
    try:
        rc=host.run(archive,session,uart,
            prepare_session=lambda path,root:prepare(data,raw,root,rev,attempt),
            execution_bundle=session/"verified_bundle")
        if not (session/"uart.log").is_file():raise ValueError("no UART capture")
        observed=(session/"uart.log").read_bytes()
        if rc!=0:
            fault=review.review_fault(observed)
            q.put_json(session,"uart_fault_review.json",fault)
            result.update(status=fault["status"],arm_observed=True,workload_failed=True,
                          commands=fault["commands"],captures=fault["captures"])
        else:
            result["host_complete"]=True
            checked,captured=review.review_success(observed)
            q.write(session,"inference_capture.bin",captured)
            q.put_json(session,"uart_numeric_review.json",checked)
            result.update(status=SUCCESS,arm_observed=True,capture_bytes=len(captured),
                          commands=checked["commands"],captures=checked["captures"])
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"test4_session_result.json",result)
        q.seal(out,ARCHIVE)
        print(json.dumps(result,indent=2));print(out/ARCHIVE,flush=True)
        print("Power off the KV260; do not retry.",flush=True)
    return 0 if result["status"]==SUCCESS else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-test4-full",action="store_true",required=True)
    ap.add_argument("--approve-cold-test4",action="store_true",required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--uart",type=Path,required=True)
    a=ap.parse_args()
    try:
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        archive=find_archive(base,pack.ARCHIVE,PACK_SHA)
        out=a.out.resolve(strict=True)
        if out.parent!=base or not out.name.startswith(DIR_PREFIX) or not out.is_dir() or any(out.iterdir()):
            raise ValueError("fresh Test4 evidence directory required")
        if (base/ATTEMPT_NAME).exists():raise ValueError("Test4 attempt already consumed")
        return physical(base,archive,out,a.uart)
    except (Exception,KeyboardInterrupt) as exc:
        print("Test4 gate refused:",exc,file=sys.stderr)
        return 1

if __name__=="__main__":raise SystemExit(main())
