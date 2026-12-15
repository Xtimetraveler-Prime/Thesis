#!/usr/bin/env python3
"""Prepare a review-only full1024 package from a newly produced BL31 receipt.

The owner-supplied digest identifies the original to review, not independent
acceptance or permission to load it. No board or physical mode exists here.
"""
import argparse
import contextlib
import json
from pathlib import Path
import re
import shutil
import struct
import tempfile

import m08_application_track_b_full1024_tfa_native as native
import m08_application_track_b_native_pack as prior
from m08_m085_boot_integration_review import find_archive

q=prior.q
host=prior.host
previous=prior.previous
SELF="scripts/m08_application_track_b_full1024_native_pack.py"
TEST="tests/test_m08_application_track_b_full1024_native_pack.py"
INPUTS=tuple(dict.fromkeys((*native.INPUTS,*prior.INPUTS,SELF,TEST)))
PASS="M08_TRACK_B_FULL1024_OFFLINE_PACKAGE_PREFLIGHT_ONLY"
ARCHIVE="original_application_track_b_full1024_native_pack.tar.gz"
NAMES=prior.NAMES
ADDR=prior.ADDR
TAIL=prior.TAIL
once=prior.once
CAPTURE_BYTES=86016
CAPTURE_LINES=1344
UART_TIMEOUT_MS=5400000
HOST_BACKSTOP_SECONDS=6000
# Reuse the historical UART-only procedure with exact profile deltas.
GATE=once(once(once(prior.GATE,"frames=1 capture=1","frames=1024 capture=1"),
          "$end-$begin!=4927","$end-$begin!=1345"),"+180000}","+5400000}").replace("630408","172032")


def native_records(raw,digest,scratch,rev):
    d=q.records(q.exact(raw,digest,"owner-identified full1024 BL31 original"))
    owner=d["owner_revision.txt"].decode().strip()
    if owner!=rev:
        raise ValueError("BL31 and offline pack must use same committed revision")
    prior.source_identity(d,native.INPUTS,owner,rev)
    r=json.loads(d["result.json"])
    if (r.get("status")!=native.PASS or "error" in r or r.get("profile")!="full1024"
        or r.get("frames")!=1024 or r.get("trace") is not False
        or r.get("binding_sha256")!=native.BINDING_SHA or r.get("exchanges_per_live")!=96
        or any(r.get(k) is not True for k in ("bl31_built","inventory_created"))
        or any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized",
            "arm_authorized","pmu_rebuilt","fsbl_rebuilt","bitstream_created",
            "physical_authorized","native_acceptance","coalescing_used"))):
        raise ValueError("full1024 BL31 result scope")
    protected,bit,binding=native.accepted(d["accepted_original_track_b_full1024_linux.tar.gz"],rev)
    for n in ("binding.json","m08_application_package.h"):
        v=d["binding/"+n]
        if v!=protected["binding/"+n]:raise ValueError("binding drift")
        q.write(scratch,n,v)
    pins={**native.tfa.PINS,**native.fs.prior.EXTRA_PINS,native.fs.prior.PLATFORM:native.stage.PLATFORM_PIN}
    upstream={n:d["upstream/"+n] for n in pins}
    if set(k[9:] for k in d if k.startswith("upstream/"))!=set(pins) or any(native.tfa.blob(v)!=pins[n] for n,v in upstream.items()):
        raise ValueError("vendor source pin")
    files,meta=native.stage.tfa_overlay(scratch,upstream)
    if files!={n[10:]:v for n,v in d.items() if n.startswith("effective/")} or meta!=json.loads(d["overlay.json"]):
        raise ValueError("effective TF-A source replay")
    if native.overlay_scope(files)!=json.loads(d["lifetime_scope.json"]):
        raise ValueError("lifetime scope drift")
    log=d["lifetime_test.txt"].decode()
    if (log.splitlines().count("M08_TRACK_B_TRACE_OFF_LIFETIME_PASS live=96 fault_positions=96")!=1
        or not log.endswith("exit=0\n") or not d["lifetime_compile.txt"].endswith(b"exit=0\n")):
        raise ValueError("actual lifetime fixture evidence")
    if not native.build_log_ok(d["build.txt"].decode()):
        raise ValueError("native compile/link")
    elf=d["bl31.elf"]
    if r.get("bl31_sha256")!=q.sha(elf) or r.get("bl31_bytes")!=len(elf):
        raise ValueError("BL31 receipt identity")
    count=native.old.code_words(elf,d["bl31_disassembly.txt"])
    if count<=0 or r.get("linked_instruction_words")!=count:
        raise ValueError("linked instruction comparison")
    values,inventory=native.inventory(protected,bit,binding,elf)
    if native.linked_tables(values["bl31_load0.bin"],binding)!=json.loads(d["linked_binding.json"]):
        raise ValueError("linked table receipt drift")
    if (inventory!=json.loads(d["payload_inventory.json"]) or r.get("inventory_sha256")!=q.sha(d["payload_inventory.json"])
        or values!={n[9:]:v for n,v in d.items() if n.startswith("payloads/")}):
        raise ValueError("inventory replay")
    return d,values,inventory,protected


def transport(values,inventory):
    """Keep the measured DT exact; pad only its debugger transport by two bytes."""
    rows={r["name"]:r for r in inventory["staged_extents"]}
    if len(rows)!=6 or len(inventory["staged_extents"])!=6 or set(rows)!={NAMES[n] for n in ADDR if ADDR[n] is not None}:
        raise ValueError("inventory extents")
    for n,a in ADDR.items():
        if a is None:continue
        v=values[NAMES[n]];r=rows[NAMES[n]]
        if (r["address"],r["bytes"],r["sha256"])!=(a,len(v),q.sha(v)):
            raise ValueError("inventory address/bytes "+n)
        if a%4 or (n!="linux.dtb" and len(v)%4):
            raise ValueError("unaligned payload "+n)
    dt=q.exact(values["application_candidate.dtb"],native.DT_SHA,"bound DT",46310)
    if struct.unpack_from(">II",dt)!=(0xd00dfeed,46310):
        raise ValueError("FDT totalsize")
    return {**values,"application_candidate.dtb":dt+b"\0\0"}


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
    spans=sorted((r["address"],r["address"]+r["bytes"]) for r in rows if "address" in r)
    if len(spans)!=6 or any(a[1]>b[0] for a,b in zip(spans,spans[1:])) or any(a%4 or z%4 for a,z in spans):
        raise ValueError("aligned staging extents")
    s=once(s,"# M08.5 distinct Test4 full inference candidate, XSDB 2025.2.",
           "# M08.5 distinct NPS1 Track B full1024 trace-off application candidate, XSDB 2025.2.")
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



def clock_disposition(protected):
    c=json.loads(protected["clock_review.json"])
    b=native.fs.b
    if (c.get("route_sha256")!=b.ex.ROUTE_SHA or c.get("checkpoint_sha256")!=b.ex.DCP_SHA
        or c.get("check_timing_counts")!={n:0 for n in b.clock.REQUIRED_CHECKS}
        or c.get("timed_clock_pairs")!=[["clk_pl_0","clk_pl_0"]] or c.get("timed_endpoints")!=32209
        or c.get("failing_endpoints")!=0 or c.get("missing_categories")!=[] or c.get("nonzero_categories")!={}
        or c.get("zero_reported_check_counts") is not True or c.get("cdc_full_coverage_proven") is not False
        or c.get("full_timing_coverage_accepted") is not False or c.get("physical_authorized") is not False):
        raise ValueError("scoped clock review")
    return dict(clock_review_sha256=q.sha(protected["clock_review.json"]),route_sha256=b.ex.ROUTE_SHA,
        reported_timing_coverage_accepted=True,check_timing_counts=c["check_timing_counts"],
        cdc_full_coverage_proven=False,physical_authorized=False)


def build(base,out,archive,digest):
    receipt=out/"receipt";receipt.mkdir()
    result={"status":"INCOMPLETE","physical_release":False,"physical_authorized":False,"board_access":False,
            "boot_authorized":False,"arm_authorized":False,"xsdb_smoke_pass":False,"independent_acceptance":False}
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for n in INPUTS:
            v=(q.ROOT/n).read_bytes()
            if v!=q.git_bytes(rev,n):raise ValueError("uncommitted input "+n)
            q.write(receipt,"inputs/"+n,v)
        raw=archive.read_bytes()
        with tempfile.TemporaryDirectory(dir=out) as tmp:
            d,values,inv,protected=native_records(raw,digest,Path(tmp),rev)
        q.write(receipt,"accepted_original_track_b_full1024_tfa_native.tar.gz",raw)
        cr=clock_disposition(protected)
        q.put_json(receipt,"clock_disposition.json",cr)
        old=find_archive(base,"original_test4_full_native_pack.tar.gz",previous.PACK_SHA).read_bytes()
        original,rows=prior.prior_loader(old)
        aligned=transport(values,inv)
        runner,new=derive(original,rows,aligned)
        q.write(receipt,"original_"+q.RUNNER,original)
        q.write(receipt,q.RUNNER,runner)
        q.syntax_check(runner,receipt)
        q.write(receipt,q.BIT,aligned["nps1_application.bit"])
        for name,key in NAMES.items():q.write(receipt,"payloads/"+name,aligned[key])
        q.write(receipt,"bound_linux.dtb",values["application_candidate.dtb"])
        q.write(receipt,"bl31.elf",values["bl31.elf"])
        for n in ("workload.json","m08_application_workload.h"):q.write(receipt,n,protected[n])
        manifest={"profile":"NPS1_TRACK_B_FULL1024_TRACE_OFF_COLD_OFFLINE_ONLY","owner_revision":rev,
            "native_sha256":digest,"binding_sha256":native.BINDING_SHA,"bl31_sha256":q.sha(values["bl31.elf"]),
            "bitstream_sha256":q.sha(values["nps1_application.bit"]),"runner_sha256":q.sha(runner),
            "original_runner_sha256":previous.RUNNER_SHA,"payloads":new,
            "debugger_staging_bytes":sum(r["bytes"] for r in new if "address" in r),
            "dt_bound_bytes":46310,"dt_bound_sha256":native.DT_SHA,"dt_transport_padding_bytes":2,
            "capture_bytes":CAPTURE_BYTES,"capture_lines":CAPTURE_LINES,"commands_per_frame":27,"commands":27648,
            "hidden":1000,"lanes":8,"trace":False,"frames":1024,"normal_abi":0x10000,
            "window_bytes":97536,"exchanges_per_live":96,"uart_timeout_ms":UART_TIMEOUT_MS,"host_backstop_seconds":HOST_BACKSTOP_SECONDS,
            "clock_review_sha256":cr["clock_review_sha256"],"contains_conditional_arm":True,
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
    p.add_argument("--native-sha256",required=True)
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out,archive=a.out.resolve(strict=True),a.native.resolve(strict=True)
    if (not re.fullmatch("[0-9a-f]{64}",a.native_sha256) or out.parent!=base
        or not out.name.startswith("m08_track_b_full1024_native_pack_") or not out.is_dir() or any(out.iterdir())
        or archive.parent.parent!=base or archive.name!=native.ARCHIVE or a.out.is_symlink()
        or a.native.is_symlink() or not archive.is_file()):
        p.error("fresh M08 output and owner-identified original native archive required")
    return build(base,out,archive,a.native_sha256)


if __name__=="__main__":
    raise SystemExit(main())
