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

import m08_application_tfa_native as native
import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
import m08_m085_test4_full_physical as previous
from m08_m085_boot_integration_review import find_archive

NATIVE_SHA="5bd16538b94783de3f3bf6078b854de1960eeb9329681b241c2a38f713320124"
NATIVE_REV="5b9a153584b913d4bf9bc84639bc164b2a7ba9c9"
ELF_SHA="a9088f9793e2957c6ed7697b6e02a5f38946b0c7499e3d8b4a63d022c0a6d2cf"
INVENTORY_SHA="f27811d2feeb847a2481b8046311606ae0b4a5bfc7913bd8bacf0322ab707cb6"
PASS="M08_NPS1_OFFLINE_PACKAGE_PREFLIGHT_ONLY"
SELF="scripts/m08_application_native_pack.py"
TEST="tests/test_m08_application_native_pack.py"
INPUTS=tuple(dict.fromkeys((*native.INPUTS,SELF,TEST,
    "scripts/m08_m085_test4_full_physical.py","scripts/m08_m085_startup_physical_session.py",
    "scripts/m08_application_uart_review.py")))
NAMES={"pmufw.elf":"pmufw.elf","fsbl.elf":"fsbl.elf",
       "bl31_load0.bin":"bl31_load0.bin","bl31_load1.bin":"bl31_load1.bin",
       "bl33_load0.bin":"bl33.bin","linux_Image.bin":"linux_Image_padded.bin",
       "linux.dtb":"application_candidate.dtb","initramfs.cpio":"initramfs.cpio"}
ADDR={"pmufw.elf":None,"fsbl.elf":None,"bl31_load0.bin":0x1000,"bl31_load1.bin":0xf000,
      "bl33_load0.bin":0x08000000,"linux_Image.bin":0x02000000,"linux.dtb":0x06000000,
      "initramfs.cpio":0x06200000}
CAPTURE_BYTES=13172
DDR_BYTES=5477018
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
    if {$begin<0 || $end-$begin!=207} {error "NPS1 capture line count"}
    set count 0
    foreach line [lrange $lines [expr {$begin+1}] [expr {$end-1}]] {
        set want [expr {min(128,26344-$count)}]
        if {[string length $line]!=$want || ![regexp {^[0-9a-f]+$} $line]} {error "NPS1 capture hex extent"}
        incr count [string length $line]
    }
    if {$count!=26344} {error "NPS1 capture byte count"}
}
proc nps1_wait {uart} {
    set end [expr {[clock milliseconds]+90000}]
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


def linked_tables(elf,binding):
    segs=native.load_segments(elf,0x1000,0,0x200000)
    if [(a,len(v),f) for a,v,f in segs]!=[(0x1000,57344,5),(0xf000,126976,6)]:
        raise ValueError("BL31 exact LOAD geometry")
    ro=segs[0][1]
    boot=b"".join(struct.pack("<QI",r["base"],r["bytes"])+bytes.fromhex(r["sha256"])+bytes(4)
                  for r in binding["boot"])
    desc=bytes.fromhex(native.BINDING_SHA)+struct.pack("<IIIIQQ",32,8,1,4608,0x7fe00000,0x100000)
    if len(boot)!=192 or ro[0xc230-0x1000:0xc230-0x1000+192]!=boot or ro[0xc320-0x1000:0xc320-0x1000+64]!=desc:
        raise ValueError("actual linked boot/binding objects")
    return segs


def native_records(raw, scratch):
    d=q.records(q.exact(raw,NATIVE_SHA,"accepted application BL31 original",17667393))
    if len(d)!=129 or d["owner_revision.txt"].decode().strip()!=NATIVE_REV:
        raise ValueError("native revision/ledger")
    if {n[7:] for n in d if n.startswith("inputs/")}!=set(native.INPUTS):
        raise ValueError("native input set")
    for n in native.INPUTS:
        if d["inputs/"+n]!=q.git_bytes(NATIVE_REV,n) or d["inputs/"+n]!=(q.ROOT/n).read_bytes():
            raise ValueError("native input drift "+n)
    r=json.loads(d["result.json"])
    if (r["status"]!=native.PASS or r["binding_sha256"]!=native.BINDING_SHA or
        r["bl31_sha256"]!=ELF_SHA or r["inventory_sha256"]!=INVENTORY_SHA or
        r["linked_instruction_words"]!=10584 or r["bl31_bytes"]!=655192 or
        any(r.get(k) is not True for k in ("bl31_built","inventory_created")) or
        any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized",
                                             "pmu_rebuilt","fsbl_rebuilt","bitstream_created"))):
        raise ValueError("native result scope")
    protected,bit,binding=native.accepted(d["accepted_original_application_protected_fsbl.tar.gz"])
    for n in ("binding.json","m08_application_package.h"):
        v=d["binding/"+n]
        if v!=protected["binding/"+n]:raise ValueError("binding drift")
        q.write(scratch,n,v)
    pins={**native.tfa.PINS,**native.fs.prior.EXTRA_PINS,
          native.fs.prior.PLATFORM:native.stage.PLATFORM_PIN}
    upstream={n:d["upstream/"+n] for n in pins}
    if any(native.tfa.blob(v)!=pins[n] for n,v in upstream.items()):
        raise ValueError("vendor source pin")
    files,meta=native.stage.tfa_overlay(scratch,upstream)
    if files!={n[10:]:v for n,v in d.items() if n.startswith("effective/")} or meta!=json.loads(d["overlay.json"]):
        raise ValueError("effective TF-A source replay")
    if not native.build_log_ok(d["build.txt"].decode()):
        raise ValueError("native compile/link")
    elf=q.exact(d["bl31.elf"],ELF_SHA,"linked application BL31",655192)
    if native.old.code_words(elf,d["bl31_disassembly.txt"])!=10584:
        raise ValueError("linked instruction comparison")
    linked_tables(elf,binding)
    values,inventory=native.inventory(protected,bit,binding,elf)
    if inventory!=json.loads(q.exact(d["payload_inventory.json"],INVENTORY_SHA,"native inventory")):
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
           "# M08.5 distinct NPS1 Track A application candidate, XSDB 2025.2.")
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


def build(base,out,archive):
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
            d,values,inv,protected=native_records(raw,Path(tmp))
        q.write(receipt,"accepted_original_application_tfa_native.tar.gz",raw)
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
        manifest={"profile":"NPS1_TRACK_A_COLD_PILOT_OFFLINE_ONLY","owner_revision":rev,
            "native_sha256":NATIVE_SHA,"binding_sha256":native.BINDING_SHA,"bl31_sha256":ELF_SHA,
            "bitstream_sha256":q.sha(values["nps1_application.bit"]),"runner_sha256":q.sha(runner),
            "original_runner_sha256":previous.RUNNER_SHA,"payloads":new,"debugger_staging_bytes":DDR_BYTES,
            "capture_bytes":CAPTURE_BYTES,"commands":27,"contains_conditional_arm":True,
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
        q.seal(out,"original_application_native_pack.tar.gz")
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--native",type=Path,required=True)
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out,archive=a.out.resolve(strict=True),a.native.resolve(strict=True)
    if (out.parent!=base or not out.name.startswith("m08_application_native_pack_") or
        not out.is_dir() or any(out.iterdir()) or archive.parent.parent!=base or
        archive.name!="original_application_tfa_native.tar.gz"):
        p.error("fresh M08 output and exact native original required")
    return build(base,out,archive)


if __name__=="__main__":
    raise SystemExit(main())
