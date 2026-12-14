#!/usr/bin/env python3
"""NPS1 exact native package preflight. No hardware launch mode.
Derive only from the pinned previously accepted Test4 loader, not its guard.
"""
import argparse
import contextlib
import json
from pathlib import Path
import re
import shutil
import struct
import tempfile

import m08_application_track_b_tfa_native as native
import m08_application_track_b_clock_review as clock
import m08_application_native_pack as original_pack
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
import m08_m085_test4_full_physical as previous
from m08_m085_boot_integration_review import find_archive

NATIVE_SHA="e97acf773f8b454ee4deccea1623c0f8aeaf0d0d36c2a0943134acd96f5be9e0"
NATIVE_REVS=("69f1b176892b473ab73f44d01a1d6a750e928309","a76461cd80f10c73e43eb26c7c2df1474b720eec")
CLOCK_SHA="c9c1f20654cc649d56c6a6702844487d94146dc015f59a4bd9e3a1f0529e83ab"
CLOCK_REV="a76461cd80f10c73e43eb26c7c2df1474b720eec"
ELF_SHA="87085e40f7db56db70c6b411eb5645ca4f5ba42363ce0d7f1995cf6c5e614f78"
INVENTORY_SHA="0123c1ed5a07dd249a7baffd5a3ebcab40c703fd83d905536082c08ffa1a3541"
PASS="M08_TRACK_B_OFFLINE_PACKAGE_PREFLIGHT_ONLY"
ARCHIVE="original_application_track_b_native_pack.tar.gz"
SELF="scripts/m08_application_track_b_native_pack.py"
TEST="tests/test_m08_application_track_b_native_pack.py"
INPUTS=tuple(dict.fromkeys((*native.INPUTS,*clock.INPUTS,*original_pack.INPUTS,SELF,TEST,
    "scripts/m08_m085_test4_full_physical.py","scripts/m08_m085_startup_physical_session.py",
    "scripts/m08_application_uart_review.py")))
NAMES={"pmufw.elf":"pmufw.elf","fsbl.elf":"fsbl.elf",
       "bl31_load0.bin":"bl31_load0.bin","bl31_load1.bin":"bl31_load1.bin",
       "bl33_load0.bin":"bl33.bin","linux_Image.bin":"linux_Image_padded.bin",
       "linux.dtb":"application_candidate.dtb","initramfs.cpio":"initramfs.cpio"}
ADDR={"pmufw.elf":None,"fsbl.elf":None,"bl31_load0.bin":0x1000,"bl31_load1.bin":0xf000,
      "bl33_load0.bin":0x08000000,"linux_Image.bin":0x02000000,"linux.dtb":0x06000000,
      "initramfs.cpio":0x06200000}
CAPTURE_BYTES=315204
CAPTURE_LINES=(CAPTURE_BYTES+63)//64
DDR_BYTES=9212586
TAIL="    m085_diag_wait $uart\n    return\n"
GATE=r"""# NPS1 UART-only gate. Structural capture, not numerical acceptance.
proc nps1_accept {text} {
    set text [string map [list "\r" ""] $text]
    set last -1
    foreach marker [list {M085 JTAG STAGING ONLY} {M085 JTAG FINAL DENY HANDOFF} \
        {M085_STARTUP_QUALIFY PASS; ARM disabled} \
        {NPS1 boot payload hashes verified; ARM not yet attempted} \
        {M08_APPLICATION_OWNER terminal rc=0 frames=1 capture=1 retained=1} \
        M08_APPLICATION_INIT M08_APPLICATION_CAPTURE_BEGIN M08_APPLICATION_CAPTURE_END \
        M08_APPLICATION_IDLE_NO_COMMANDS] {
        set at [string first $marker $text]
        if {$at <= $last || $at != [string last $marker $text]} {error "NPS1 missing/repeated/out-of-order marker: $marker"}
        set last $at
    }
    set entries [regexp -all -inline {NPS1 op=[^\n]*} $text]
    if {[llength $entries]!=2 ||
        ![regexp {^NPS1 op=1 rc=0 state=1 seq=([1-9][0-9]*)$} [lindex $entries 0] -> claim] ||
        ![regexp {^NPS1 op=3 rc=0 state=3 seq=([1-9][0-9]*)$} [lindex $entries 1] -> arm] ||
        $arm <= $claim || $arm > 4294967295} {error "NPS1 CLAIM/ARM evidence"}
    set a [string first [lindex $entries 0] $text]
    set b [string first [lindex $entries 1] $text]
    if {$a <= [string first {NPS1 boot payload hashes verified;} $text] ||
        $b <= $a || $b >= [string first {M08_APPLICATION_OWNER terminal} $text]} {error "NPS1 provider order"}
    set lines [split $text "\n"]
    set begin [lsearch -exact $lines M08_APPLICATION_CAPTURE_BEGIN]
    set end [lsearch -exact $lines M08_APPLICATION_CAPTURE_END]
    if {$begin<0 || $end-$begin!=4927} {error "NPS1 capture line count"}
    set count 0
    foreach line [lrange $lines [expr {$begin+1}] [expr {$end-1}]] {
        set want [expr {min(128,630408-$count)}]
        if {[string length $line]!=$want || ![regexp {^[0-9a-f]+$} $line]} {error "NPS1 capture hex extent"}
        incr count [string length $line]
    }
    if {$count!=630408} {error "NPS1 capture byte count"}
}
proc nps1_wait {uart} {
    set end [expr {[clock milliseconds]+180000}]
    while {[clock milliseconds] < $end} {
        set text [m085_uart $uart]
        if {[regexp -nocase {kernel panic|(^|[[:space:]])PANIC([[:space:]:]|$)|\mSError\M|unhandled exception|M085_STARTUP_QUALIFY FAILED|M085_TEST3 PMU_TRANSPORT_FAILED|M08_APPLICATION_SYSFS_FAILED|M08_APPLICATION_CAPTURE_UNAVAILABLE|NPS1 op=[123] rc=-[0-9]+|NPS1 op=2 rc=0|M08_APPLICATION_OWNER terminal rc=-[0-9]+} $text]} {
            error "NPS1 terminal fault; power off without retry"
        }
        if {[regexp -all {M085 JTAG STAGING ONLY} $text]>1 ||
            [regexp -all {NPS1 boot payload hashes verified;} $text]>1} {error "NPS1 repeated boot"}
        if {[string first M08_APPLICATION_IDLE_NO_COMMANDS $text]>=0} {
            nps1_accept $text
            m085_log "NPS1 structural capture complete; independent numerical review required"
            return
        }
        after 250
    }
    error "NPS1 UART timeout; power off"
}
"""


def source_identity(d,inputs,owner,rev):
    if {n[7:] for n in d if n.startswith("inputs/")}!=set(inputs):
        raise ValueError("archived source set")
    for n in inputs:
        v=d["inputs/"+n]
        if v!=q.git_bytes(owner,n) or v!=q.git_bytes(rev,n) or v!=(q.ROOT/n).read_bytes():
            raise ValueError("archived source drift "+n)


def clock_records(raw,route_raw,linux_raw,rev):
    d=q.records(q.exact(raw,CLOCK_SHA,"accepted scaled clock review"))
    if d["owner_revision.txt"].decode().strip()!=CLOCK_REV:
        raise ValueError("clock owner revision")
    source_identity(d,clock.INPUTS,CLOCK_REV,rev)
    expected,rd=clock.review(route_raw,linux_raw,rev)
    r=json.loads(d["result.json"])
    expected.update(status=clock.PASS,physical_authorized=False,board_access=False,
                    vivado_run=False,reroute=False,boot_authorized=False,arm_authorized=False)
    if r!=expected or any(d[n]!=rd[n] for n in expected["report_sha256"]):
        raise ValueError("clock review replay")
    require_coverage(r)
    return r


def require_coverage(r):
    if (r.get("check_timing_counts")!={n:0 for n in clock.REQUIRED_CHECKS} or
        r.get("missing_categories")!=[] or r.get("nonzero_categories")!={} or
        r.get("zero_reported_check_counts") is not True or
        r.get("timed_clock_pairs")!=[["clk_pl_0","clk_pl_0"]] or
        r.get("failing_endpoints")!=0 or r.get("timed_endpoints")!=55203 or
        r.get("cdc_full_coverage_proven") is not False or
        r.get("full_timing_coverage_accepted") is not False):
        raise ValueError("reported timing coverage not admitted")


def linked_tables(elf,binding):
    segs=native.load_segments(elf,0x1000,0,0x200000)
    if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,57344,5),(0xf000,126976,6)]:
        raise ValueError("scaled BL31 LOAD geometry")
    for (_,v,_),digest in zip(segs,(
        "4eeb25dc2097646ff2e30279ab0833afc3e3cfc3df42b9752d7466c1b33355b0",
        "d261b31f44669fb061fe735dd97197c6af9155875a0911601671ebc4cb82098c")):
        q.exact(v,digest,"scaled BL31 LOAD")
    linked=native.linked_tables(segs[0][1],binding)
    if linked!=dict(descriptor_offset=45856,boot_table_offset=45616):
        raise ValueError("linked object offsets")
    return linked


def native_records(raw,scratch,rev):
    d=q.records(q.exact(raw,NATIVE_SHA,"accepted scaled BL31 original"))
    owner=d["owner_revision.txt"].decode().strip()
    if owner not in NATIVE_REVS:
        raise ValueError("scaled BL31 revision")
    source_identity(d,native.INPUTS,owner,rev)
    r=json.loads(d["result.json"])
    if (r.get("status")!=native.PASS or "error" in r or r.get("binding_sha256")!=native.BINDING_SHA or
        r.get("bl31_sha256")!=ELF_SHA or r.get("inventory_sha256")!=INVENTORY_SHA or
        r.get("linked_instruction_words")!=10585 or r.get("bl31_bytes")!=655192 or r.get("exchanges_per_live")!=96 or
        any(r.get(k) is not True for k in ("bl31_built","inventory_created")) or
        any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized",
             "pmu_rebuilt","fsbl_rebuilt","bitstream_created","physical_authorized","coalescing_used"))):
        raise ValueError("scaled BL31 result scope")
    protected,bit,binding=native.accepted(d["accepted_original_track_b_protected_fsbl.tar.gz"],rev)
    for n in ("binding.json","m08_application_package.h"):
        v=d["binding/"+n]
        if v!=protected["binding/"+n]:raise ValueError("binding drift")
        q.write(scratch,n,v)
    pins={**native.tfa.PINS,**native.fs.prior.EXTRA_PINS,
          native.fs.prior.PLATFORM:native.stage.PLATFORM_PIN}
    upstream={n:d["upstream/"+n] for n in pins}
    if set(k[9:] for k in d if k.startswith("upstream/"))!=set(pins) or any(native.tfa.blob(v)!=pins[n] for n,v in upstream.items()):
        raise ValueError("vendor source pin")
    files,meta=native.stage.tfa_overlay(scratch,upstream)
    if files!={n[10:]:v for n,v in d.items() if n.startswith("effective/")} or meta!=json.loads(d["overlay.json"]):
        raise ValueError("effective TF-A source replay")
    if native.overlay_scope(files)!=json.loads(d["lifetime_scope.json"]):
        raise ValueError("lifetime scope drift")
    log=d["lifetime_test.txt"].decode()
    if log.splitlines().count("M08_TRACK_B_LIFETIME_PASS live=96 fault_positions=96")!=1 or not log.endswith("exit=0\n") or not d["lifetime_compile.txt"].endswith(b"exit=0\n"):
        raise ValueError("actual lifetime fixture evidence")
    if not native.build_log_ok(d["build.txt"].decode()):
        raise ValueError("native compile/link")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"linked scaled BL31",655192)
    if native.old.code_words(elf,d["bl31_disassembly.txt"])!=10585:
        raise ValueError("linked instruction comparison")
    if linked_tables(elf,binding)!=json.loads(d["linked_binding.json"]):
        raise ValueError("linked table receipt drift")
    values,inventory=native.inventory(protected,bit,binding,elf)
    if inventory!=json.loads(q.exact(d["payload_inventory.json"],INVENTORY_SHA,"scaled inventory")):
        raise ValueError("inventory replay")
    if values!={n[9:]:v for n,v in d.items() if n.startswith("payloads/")}:
        raise ValueError("inventory bytes")
    return d,values,inventory,protected


def prior_loader(raw):
    d=q.records(q.exact(raw,previous.PACK_SHA,"accepted Test4 loader package",previous.PACK_BYTES))
    if len(d)!=194 or d["owner_revision.txt"].decode().strip()!=previous.PACK_REV:
        raise ValueError("historical loader package")
    m=json.loads(q.exact(d["manifest.json"],previous.MANIFEST_SHA,"historical loader manifest"))
    runner=q.exact(d[q.RUNNER],previous.RUNNER_SHA,"historical loader")
    if (m["runner_sha256"]!=previous.RUNNER_SHA or m["debugger_staging_bytes"]!=previous.DDR_BYTES or
        any(m.get(k) is not False for k in ("physical_release","arm_enabled","boot_authorized"))):
        raise ValueError("historical loader scope")
    rows={r["name"]:r for r in m["payloads"]}
    if len(rows)!=8 or set(rows)!=set(NAMES):raise ValueError("historical payload set")
    for n,r in rows.items():q.exact(d["payloads/"+n],r["sha256"],n,r["bytes"])
    return runner,rows


def once(s,a,b):
    if s.count(a)!=1:raise ValueError("loader anchor: "+a)
    return s.replace(a,b,1)


def derive(raw,old,values):
    s=raw.decode("ascii")
    bit=values["nps1_application.bit"]
    s=once(s,"m085_check_file $bit 7797837 "+q.BIT_SHA,
           "m085_check_file $bit %d %s"%(len(bit),q.sha(bit)))
    rows=[]
    for name,key in NAMES.items():
        a=old[name];v=values[key];h=q.sha(v)
        s=once(s,"%s %d %s"%(name,a["bytes"],a["sha256"]),"%s %d %s"%(name,len(v),h))
        if a.get("address")!=ADDR[name]:
            if a.get("address") is None or ADDR[name] is None:raise ValueError("loader address class")
            s=once(s,"%s 0x%08x"%(name,a["address"]),"%s 0x%08x"%(name,ADDR[name]))
        row={"name":name,"bytes":len(v),"sha256":h}
        if ADDR[name] is not None:row["address"]=ADDR[name]
        rows.append(row)
    if sum(r["bytes"] for r in rows if "address" in r)!=DDR_BYTES:
        raise ValueError("staging byte count")
    s=once(s,"# M08.5 distinct Test4 full inference candidate, XSDB 2025.2.",
           "# M08.5 distinct NPS1 Track B trace-one application candidate, XSDB 2025.2.")
    s=once(s,"proc m085_run {} {",GATE+"\nproc m085_run {} {")
    s=once(s,TAIL,"    nps1_wait $uart\n    return\n")
    # Only the historical staging flow may perform target operations. All
    # post-release code is the preserved template tail + UART-only gate.
    release="mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"
    if s.count(release)!=1 or s.index(release)>s.index("    nps1_wait $uart\n"):
        raise ValueError("one release boundary")
    if q.BIT_SHA in s or any(a["sha256"] in s for n,a in old.items()
                              if a["sha256"]!=q.sha(values[NAMES[n]])):
        raise ValueError("stale loader identity")
    return s.encode("ascii"),rows


def build(base,out,archive,clock_archive,route_archive,linux_archive):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"board_access":False,
            "boot_authorized":False,"arm_authorized":False,"xsdb_smoke_pass":False}
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for n in INPUTS:
            v=(q.ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n):raise ValueError("uncommitted input "+n)
            q.write(receipt,"inputs/"+n,v)
        raw=archive.read_bytes()
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            d,values,inv,protected=native_records(raw,Path(tmp),rev)
        q.write(receipt,"accepted_original_track_b_tfa_native.tar.gz",raw)
        craw=clock_archive.read_bytes()
        cr=clock_records(craw,route_archive.read_bytes(),linux_archive.read_bytes(),rev)
        q.write(receipt,"accepted_original_track_b_clock_review.tar.gz",craw)
        q.put_json(receipt,"clock_disposition.json",dict(clock_original_sha256=CLOCK_SHA,
            route_sha256=clock.ex.ROUTE_SHA,reported_timing_coverage_accepted=True,
            check_timing_counts=cr["check_timing_counts"],cdc_full_coverage_proven=False,
            physical_authorized=False))
        old=find_archive(base,"original_test4_full_native_pack.tar.gz",previous.PACK_SHA).read_bytes()
        original,rows=prior_loader(old)
        runner,new=derive(original,rows,values)
        q.write(receipt,"original_"+q.RUNNER,original)
        q.write(receipt,q.RUNNER,runner)
        q.syntax_check(runner,receipt)
        # Historical filenames are transport aliases only, not old bytes.
        q.write(receipt,q.BIT,values["nps1_application.bit"])
        for name,key in NAMES.items():q.write(receipt,"payloads/"+name,values[key])
        q.write(receipt,"bl31.elf",values["bl31.elf"])
        q.write(receipt,"workload.json",protected["workload.json"])
        q.write(receipt,"m08_application_workload.h",protected["m08_application_workload.h"])
        manifest={"profile":"NPS1_TRACK_B_TRACE1_COLD_PILOT_OFFLINE_ONLY","owner_revision":rev,
            "native_sha256":NATIVE_SHA,"binding_sha256":native.BINDING_SHA,"bl31_sha256":ELF_SHA,
            "bitstream_sha256":q.sha(values["nps1_application.bit"]),"runner_sha256":q.sha(runner),
            "original_runner_sha256":previous.RUNNER_SHA,"payloads":new,"debugger_staging_bytes":DDR_BYTES,
            "capture_bytes":CAPTURE_BYTES,"capture_lines":CAPTURE_LINES,"commands":27,
            "hidden":1000,"lanes":8,"trace":True,"frames":1,"normal_abi":0x10000,
            "window_bytes":97536,"exchanges_per_live":96,"uart_timeout_ms":180000,
            "clock_original_sha256":CLOCK_SHA,"contains_conditional_arm":True,
            "physical_release":False,"boot_authorized":False,"arm_authorized":False}
        q.put_json(receipt,"manifest.json",manifest)
        xsdb=shutil.which("xsdb")
        if not xsdb:raise ValueError("source Vivado 2025.2 settings")
        result["xsdb_path"]=str(Path(xsdb).resolve())
        with (receipt/"xsdb_smoke.log").open("x") as log,contextlib.redirect_stdout(log):
            if host.check_xsdb()!=0:raise ValueError("offline terminal smoke")
        result.update(status=PASS,xsdb_smoke_pass=True,runner_sha256=q.sha(runner),
                      manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()))
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(receipt,"result.json",result)
        q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--native",type=Path,required=True)
    for name in ("clock","route","linux"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out,archive=a.out.resolve(strict=True),a.native.resolve(strict=True)
    if (out.parent!=base or not out.name.startswith("m08_track_b_native_pack_") or
        not out.is_dir() or any(out.iterdir()) or archive.parent.parent!=base or
        archive.name!=native.ARCHIVE or a.out.is_symlink() or a.native.is_symlink() or not archive.is_file()):
        p.error("fresh M08 output and exact native original required")
    for path,name in ((a.clock,clock.ARCHIVE),(a.route,clock.ex.route.ARCHIVE),(a.linux,clock.ex.route.l.ARCHIVE)):
        if path.is_symlink() or not path.is_file() or path.resolve().parent.parent!=base or path.name!=name:
            p.error("original M08 archive required: "+name)
    return build(base,out,archive,a.clock,a.route,a.linux)


if __name__=="__main__":
    raise SystemExit(main())
