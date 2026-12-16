#!/usr/bin/env python3
"""Complete ONLY the missing offline XSDB smoke for the exact sealed population pack."""
import argparse
import contextlib
import json
from pathlib import Path
import shutil

import m08_m085_qualified_physical_session as q
import m08_m085_startup_physical_session as host
import m08_option_b_population_loader as loader

PACK_SHA="f4c51da65ae6a2da09615bda1699733f19367b789844324c84609ee52a62ead3"
PACK_BYTES=62749551
PACK_REV="c1ceaa4e63938a9fa5cb9d20cdf548e64f368bf6"
MANIFEST_SHA="d1bab26f93ac1540e860345c05bc6e76ebc445226a12f859ce177fd9eca2bbbf"
RUNNER_SHA="9925ddc58c6627aa1e081b5cd4db35a2d4b2d9c18f6ebb5f7600b5762fab3180"
NATIVE_SHA="49e0e7b596f60ac7ace3003cc3800e5b6d766c489a9d263dec932a50dd9ce101"
PILOT_SHA="3ae27376c296bfb1f5e890aa381eac83cd79af421a77e18cae6aaff89a1ba186"
PACK_ARCHIVE="original_option_b_population_native_pack.tar.gz"
ARCHIVE="original_option_b_population_xsdb_completion.tar.gz"
PASS="M08_OPTION_B_POPULATION_OFFLINE_XSDB_COMPLETION_PASS"
SELF="scripts/m08_option_b_population_xsdb_completion.py"
TEST="tests/test_m08_option_b_population_xsdb_completion.py"
INPUTS=(SELF,TEST,"scripts/m08_m085_qualified_physical_session.py",
        "scripts/m08_m085_startup_physical_session.py","scripts/m08_option_b_population_loader.py")
EXPECTED_RESULT=dict(status="INCOMPLETE",physical_release=False,physical_authorized=False,
    board_access=False,boot_authorized=False,arm_authorized=False,attempt_reserved=False,
    xsdb_smoke_pass=False,native_replayed=True,loader_derived=True,expected_outputs_staged=False,
    timing_measured=False,runner_sha256=RUNNER_SHA,debugger_staging_bytes=6328948,
    capture_bytes=86016,frames=1024,observation_timeout_ms=1200000,error="source Vivado 2025.2 settings")


def check_result(result):
    # No other incomplete or failed receipt is eligible for this completion.
    if result!=EXPECTED_RESULT or any(type(result[k]) is not bool for k,v in EXPECTED_RESULT.items() if type(v) is bool):
        raise ValueError("not the missing-XSDB-only result")


def review(raw,rev):
    d=q.records(q.exact(raw,PACK_SHA,"original missing-XSDB population pack",PACK_BYTES))
    if len(d)!=156 or d["owner_revision.txt"].decode().strip()!=PACK_REV:
        raise ValueError("original population pack identity")
    check_result(json.loads(d["result.json"]))
    sources={k[7:]:v for k,v in d.items() if k.startswith("inputs/")}
    if len(sources)!=134:raise ValueError("pack source count")
    for name,v in sources.items():
        if v!=q.git_bytes(PACK_REV,name) or v!=q.git_bytes(rev,name) or v!=(q.ROOT/name).read_bytes():
            raise ValueError("pack source drift "+name)
    native=q.records(q.exact(d["accepted_original_population_tfa_native.tar.gz"],NATIVE_SHA,"native original",31774712))
    pilot=q.records(q.exact(d["accepted_original_pilot_pack.tar.gz"],PILOT_SHA,"pilot original",27835097))
    if len(native)!=197 or len(pilot)!=143:raise ValueError("nested ledger count")
    values={k[9:]:v for k,v in native.items() if k.startswith("payloads/")}
    aligned=loader.aligned_values(values,json.loads(native["payload_inventory.json"]))
    original,oldmanifest=pilot[q.RUNNER],pilot["manifest.json"]
    runner,rows,gate=loader.derive(original,oldmanifest,aligned)
    q.exact(runner,RUNNER_SHA,"population runner")
    if (d[q.RUNNER]!=runner or d["original_"+q.RUNNER]!=original or
        d["original_pilot_manifest.json"]!=oldmanifest or d["population_uart_gate.tcl"]!=gate.encode("ascii")):
        raise ValueError("population runner replay")
    manifest=json.loads(q.exact(d["manifest.json"],MANIFEST_SHA,"population manifest"))
    if manifest["payloads"]!=rows or d["bound_linux.dtb"]!=values["application_candidate.dtb"]:
        raise ValueError("population manifest replay")
    bundle={"candidate_bundle/"+q.BIT:aligned["nbo1_option_b.bit"]}
    bundle.update({"candidate_bundle/payloads/"+name:aligned[key] for name,key in loader.NAMES.items()})
    if bundle!={k:v for k,v in d.items() if k.startswith("candidate_bundle/")}:
        raise ValueError("population bundle replay")
    suffix=b"if {[catch {m085_run} reason options]} {"
    if (runner.count(suffix)!=1 or
        d["definitions_only.tcl"]!=runner.split(suffix)[0]+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n' or
        d["tcl_syntax_stdout.txt"]!=b"M085_QUALIFIED_TCL_SYNTAX_PASS\n" or d["tcl_syntax_stderr.txt"]):
        raise ValueError("original Tcl syntax evidence")
    return d,json.loads(pilot["result.json"])["xsdb_path"]


def smoke(receipt,prior_path):
    xsdb=shutil.which("xsdb")
    if not xsdb:raise ValueError("source Vivado 2025.2 settings first")
    resolved=str(Path(xsdb).resolve())
    if resolved!=prior_path:raise ValueError("XSDB path differs from accepted pilot: "+resolved)
    with (receipt/"xsdb_smoke.log").open("x") as log,contextlib.redirect_stdout(log):
        if host.check_xsdb()!=0:raise ValueError("offline XSDB terminal smoke")
    raw=(receipt/"xsdb_smoke.log").read_bytes()
    if raw.count(host.SMOKE_MARKER.encode())!=1 or b"Offline XSDB terminal smoke PASS; no board connection attempted." not in raw:
        raise ValueError("missing XSDB smoke evidence")
    return resolved,q.sha(raw)


def build(out,archive):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",pack_sha256=PACK_SHA,physical_release=False,
        physical_authorized=False,board_access=False,boot_authorized=False,arm_authorized=False,
        attempt_reserved=False,expected_outputs_staged=False,timing_measured=False,
        original_replayed=False,xsdb_smoke_pass=False)
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            v=(q.ROOT/name).read_bytes()
            if v!=q.git_bytes(rev,name):raise ValueError("uncommitted source "+name)
            q.write(receipt,"inputs/"+name,v)
        d,prior_path=review(archive.read_bytes(),rev)
        q.write(receipt,"original_pack_result.json",d["result.json"])
        q.write(receipt,"original_pack_manifest.json",d["manifest.json"])
        result.update(original_replayed=True,manifest_sha256=MANIFEST_SHA,runner_sha256=RUNNER_SHA,
            debugger_staging_bytes=loader.DDR_BYTES,capture_bytes=loader.CAPTURE_BYTES,frames=1024)
        path,digest=smoke(receipt,prior_path)
        result.update(status=PASS,xsdb_smoke_pass=True,xsdb_path=path,xsdb_smoke_sha256=digest)
    except (Exception,KeyboardInterrupt) as err:
        result["error"]=str(err) or type(err).__name__
    finally:
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pack",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out,archive=a.out.resolve(strict=True),a.pack.resolve(strict=True)
    if (a.out.is_symlink() or a.pack.is_symlink() or out.parent!=base or
        not out.name.startswith("m08_option_b_population_xsdb_completion_") or
        not out.is_dir() or any(out.iterdir()) or archive.parent.parent!=base or
        archive.name!=PACK_ARCHIVE or not archive.is_file()):
        p.error("fresh M08 completion directory and exact original pack required")
    return build(out,archive)


if __name__=="__main__":raise SystemExit(main())
