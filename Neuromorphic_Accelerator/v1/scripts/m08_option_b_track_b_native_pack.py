#!/usr/bin/env python3
"""Offline NBO1 volatile loader qualification. No hardware launch mode."""
import argparse
import contextlib
import json
from pathlib import Path
import shutil
import struct

import m08_option_b_track_b_capture_review as cap
import m08_application_native_pack as prior
import m08_m085_startup_physical_session as host
from m08_m085_boot_integration_review import find_archive

q=cap.q
REVIEW_SHA="75373fa436729e6b7ee40a04fbc1161e7b0d5518d307f251fc37f90e59ec8e90"
REVIEW_REV="fafd6081b414e284581dc69276b5bdef4450f9e4"
REVIEW_BYTES=41629753
PASS="M08_OPTION_B_TRACK_B_OFFLINE_LOADER_PREFLIGHT_ONLY"
ARCHIVE="original_option_b_track_b_native_pack.tar.gz"
SELF="scripts/m08_option_b_track_b_native_pack.py"
TEST="tests/test_m08_option_b_track_b_native_pack.py"
INPUTS=tuple(dict.fromkeys((*cap.INPUTS,*prior.INPUTS,SELF,TEST,"scripts/m08_option_b_track_b_uart_gate.tcl",
    "scripts/m08_m085_startup_physical_session.py")))
NAMES=dict(prior.NAMES)
ADDR=dict(prior.ADDR)
CAPTURE_BYTES=630308
DDR_BYTES=8163996
DT_BYTES=46310
DT_SHA="51ec7eab8aa259eaa1912f6e10faac27154bc4d0878eb3cd3b3d346d01e76f68"
TAIL=prior.TAIL
once=prior.once
GATE_SOURCE="scripts/m08_option_b_track_b_uart_gate.tcl"
CAPTURE_LINES=9849
UART_TIMEOUT_MS=240000
GATE=(q.ROOT/GATE_SOURCE).read_text(encoding="ascii")



def accepted_review(raw,rev):
    d=q.records(q.exact(raw,REVIEW_SHA,"accepted Option B capture review",REVIEW_BYTES))
    if len(d)!=131 or d["owner_revision.txt"].decode().strip()!=REVIEW_REV:
        raise ValueError("capture review identity")
    if {k[7:] for k in d if k.startswith("inputs/")}!=set(cap.INPUTS):
        raise ValueError("capture review source set")
    for name in cap.INPUTS:
        v=d["inputs/"+name]
        if v!=q.git_bytes(REVIEW_REV,name) or v!=q.git_bytes(rev,name) or v!=(q.ROOT/name).read_bytes():
            raise ValueError("capture review source drift "+name)
    frozen=(q.ROOT.parents[1]/cap.TWIN_ORACLE).read_bytes()
    if d["frozen_oracle.py"]!=frozen or cap.n.tfa.blob(frozen)!=cap.TWIN_BLOB:
        raise ValueError("frozen scalar oracle")
    r=json.loads(d["result.json"])
    if (r.get("status")!=cap.PASS or "error" in r or
        any(r.get(k) is not True for k in ("native_replayed","oracle_created")) or
        any(r.get(k) is not False for k in ("physical_authorized","physical_release","board_access",
            "boot_authorized","arm_authorized","physical_acceptance","capture_compared","timing_measured")) or
        r.get("expected_capture_sha256")!=cap.CAPTURE_SHA):
        raise ValueError("capture review scope")
    q.exact(d["host_only_expected_capture.bin"],cap.CAPTURE_SHA,"host-only oracle",CAPTURE_BYTES)
    summary=dict(frame=1,prediction=1,counts=[0,25,0,0,0,0,0,0,0,0],
        external_events=1212,delivered_hidden_events=1489,read_bursts=6559,
        read_beats=77845,write_bursts=0,axi_bytes=1245520,ticks=26,
        neurons=1010,rows=26260,fields=157560)
    if any(r.get(k)!=v for k,v in summary.items()):
        raise ValueError("scaled capture summary")
    cap.exact_json(d["oracle.json"],dict(summary,capture_sha256=cap.CAPTURE_SHA,
        binding_sha256=cap.BINDING_SHA,source="frozen scalar LIF oracle; no physical timing",
        physical_authorized=False),"scaled oracle metadata")
    n,protected=cap.review_native(d["accepted_original_tfa_native.tar.gz"],rev)
    values={k[9:]:v for k,v in n.items() if k.startswith("payloads/")}
    inventory=json.loads(n["payload_inventory.json"])
    return values,inventory


def aligned_values(values,inventory):
    """Only the exact six DDR extents plus two ELF files and bit may be staged."""
    expected=set(NAMES.values())|{"nbo1_option_b.bit","bl31.elf"}
    if set(values)!=expected or set(inventory["artifacts"])!=expected:
        raise ValueError("native payload allowlist")
    for name,data in values.items():
        row=inventory["artifacts"][name]
        q.exact(data,row["sha256"],name,row["bytes"])
    measured=q.exact(values["application_candidate.dtb"],DT_SHA,"bound DT",DT_BYTES)
    if len(inventory["staged_extents"])!=6 or len({r["name"] for r in inventory["staged_extents"]})!=6:
        raise ValueError("native DDR extent set")
    if struct.unpack_from(">II",measured)!=(0xd00dfeed,DT_BYTES):
        raise ValueError("bound FDT totalsize")
    aligned=dict(values,**{"application_candidate.dtb":measured+b"\0\0"})
    spans=[]
    for name,key in NAMES.items():
        addr=ADDR[name]
        if addr is None:continue
        data=aligned[key]
        if addr%4 or len(data)%4:raise ValueError("unaligned DDR transfer")
        original=next((r for r in inventory["staged_extents"] if r["name"]==key),None)
        if original is None or original["address"]!=addr or original["bytes"]!=len(values[key]) or original["sha256"]!=q.sha(values[key]):
            raise ValueError("native DDR extent "+name)
        spans.append((addr,addr+len(data)))
    spans.sort()
    if len(spans)!=6 or sum(b-a for a,b in spans)!=DDR_BYTES or any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError("aligned DDR spans")
    return aligned


def derive(raw,old,values):
    s=raw.decode("ascii")
    bit=values["nbo1_option_b.bit"]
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
           "# M08.6 distinct NBO1 Track B correctness-only candidate, XSDB 2025.2.")
    s=once(s,"proc m085_run {} {",GATE+"\nproc m085_run {} {")
    s=once(s,TAIL,"    nbo1_wait $uart\n    return\n")
    # Only the historical staging flow may perform target operations. All
    # post-release code is the preserved template tail + UART-only gate.
    release="mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"
    if s.count(release)!=1 or s.index(release)>s.index("    nbo1_wait $uart\n"):
        raise ValueError("one release boundary")
    if q.BIT_SHA in s or any(a["sha256"] in s for n,a in old.items()
                              if a["sha256"]!=q.sha(values[NAMES[n]])):
        raise ValueError("stale loader identity")
    return s.encode("ascii"),rows



def build(base,out,archive):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",physical_release=False,physical_authorized=False,board_access=False,
        boot_authorized=False,arm_authorized=False,attempt_reserved=False,xsdb_smoke_pass=False,
        native_replayed=False,loader_derived=False,trained_replay_verified=False)
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            v=(q.ROOT/name).read_bytes()
            if v!=q.git_bytes(rev,name):raise ValueError("uncommitted source "+name)
            q.write(receipt,"inputs/"+name,v)
        raw=archive.read_bytes();values,inv=accepted_review(raw,rev)
        q.write(receipt,"accepted_original_capture_review.tar.gz",raw)
        aligned=aligned_values(values,inv)
        result["native_replayed"]=True
        old=find_archive(base,"original_test4_full_native_pack.tar.gz",prior.previous.PACK_SHA).read_bytes()
        original,rows=prior.prior_loader(old)
        runner,new=derive(original,rows,aligned)
        q.write(receipt,"original_"+q.RUNNER,original)
        q.write(receipt,q.RUNNER,runner)
        q.syntax_check(runner,receipt)
        # Only these transport aliases enter the candidate bundle. No oracle,
        # prior archive, expected capture or executable script enters it.
        q.write(receipt,"candidate_bundle/"+q.BIT,aligned["nbo1_option_b.bit"])
        for name,key in NAMES.items():q.write(receipt,"candidate_bundle/payloads/"+name,aligned[key])
        q.write(receipt,"bound_linux.dtb",values["application_candidate.dtb"])
        manifest=dict(profile="NBO1_TRACK_B_COLD_CORRECTNESS_PILOT_OFFLINE_ONLY",owner_revision=rev,
            capture_review_sha256=REVIEW_SHA,native_sha256=cap.ORIGINAL_SHA,
            binding_sha256=cap.BINDING_SHA,bitstream_sha256=q.sha(aligned["nbo1_option_b.bit"]),
            runner_sha256=q.sha(runner),original_runner_sha256=prior.previous.RUNNER_SHA,
            payloads=new,debugger_staging_bytes=DDR_BYTES,capture_bytes=CAPTURE_BYTES,
            dt_bound_bytes=DT_BYTES,dt_bound_sha256=DT_SHA,dt_transport_padding_bytes=2,
            capture_lines=CAPTURE_LINES,uart_timeout_ms=UART_TIMEOUT_MS,uart_baud=115200,
            contains_conditional_arm=True,expected_outputs_staged=False,
            physical_release=False,physical_authorized=False,boot_authorized=False,arm_authorized=False,
            timing_measured=False,trained_replay_verified=False)
        q.put_json(receipt,"manifest.json",manifest)
        result.update(loader_derived=True,runner_sha256=q.sha(runner),debugger_staging_bytes=DDR_BYTES)
        xsdb=shutil.which("xsdb")
        if not xsdb:raise ValueError("source Vivado 2025.2 settings")
        result["xsdb_path"]=str(Path(xsdb).resolve())
        with (receipt/"xsdb_smoke.log").open("x") as log,contextlib.redirect_stdout(log):
            if host.check_xsdb()!=0:raise ValueError("offline XSDB terminal smoke")
        result.update(status=PASS,xsdb_smoke_pass=True,manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()))
    except (Exception,KeyboardInterrupt) as err:
        result["error"]=str(err) or type(err).__name__
    finally:
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--review",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out,archive=a.out.resolve(strict=True),a.review.resolve(strict=True)
    if (a.out.is_symlink() or a.review.is_symlink() or out.parent!=base or
        not out.name.startswith("m08_option_b_track_b_native_pack_") or not out.is_dir() or any(out.iterdir()) or
        archive.parent.parent!=base or archive.name!=cap.ARCHIVE or not archive.is_file()):
        p.error("fresh M08 output and accepted capture review original required")
    return build(base,out,archive)


if __name__=="__main__":raise SystemExit(main())
