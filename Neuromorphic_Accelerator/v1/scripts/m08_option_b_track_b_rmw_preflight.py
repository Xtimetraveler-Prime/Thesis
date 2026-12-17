#!/usr/bin/env python3
"""Repaired Track B cold preflight: offline only, no launch or guard reservation."""
import argparse
import json
from pathlib import Path

import m08_option_b_track_b_rmw_prepare as prep
import m08_option_b_track_b_physical as old

c,q,p,n=prep.c,prep.q,prep.p,prep.n
SELF="scripts/m08_option_b_track_b_rmw_preflight.py"
TEST="tests/test_m08_option_b_track_b_rmw_preflight.py"
INPUTS=tuple(dict.fromkeys((*prep.INPUTS,SELF,TEST,old.SELF,old.TEST,*old.HELPERS)))
PIN=("0361034d653292a9ddfa2968664f85f5f45e1b2214e9b98d312aa8dd0acf2ba7",58063237,229)
REV="faaea4ca00a6d7479532eb852389576fc32bd223"
MANIFEST="3635939d9529d4e707e2a56bb1b822e3144e18f3e539bbb8efcdd62e28f0a7c0"
RUNNER="e17265017b3fddf939eb417e096ac6a85eda403d650cf96850c6001f7b2d1a6f"
ELF="baf8aab7b4ffe6e55663442ff06967f46de7f252611586f7b4d74d0e42f4f230"
FAILED_PHYSICAL=("be5e9a8e2427a5759eb108fd4d37b9e7498747248c3c71e5812af941cc8feecd",53148625,191)
FAILED_GUARD="3dcf2f2e655c9f5bf609d5e62d94f6f869cb11e9ddc9ee20942e807d98fc2b7e"
ATTEMPT="m08_option_b_track_b_rmw_attempt_"+PIN[0]+".json"
PASS="M08_OPTION_B_TRACK_B_RMW_COLD_PREFLIGHT_ONLY"
ARCHIVE="original_option_b_track_b_rmw_preflight.tar.gz"


def unused(base):
    path=base/ATTEMPT
    c.require(not path.exists() and not path.is_symlink(),"repaired attempt already consumed")


def retained_guards(base,rev,failed_raw):
    previous=old.prior_guards(base,rev)
    d=c.records(failed_raw,FAILED_PHYSICAL)
    c.require(len(previous)==15 and all(d.get(k)==v for k,v in previous.items()),"historical fifteen guards drift")
    path=base/old.ATTEMPT
    c.require(path.is_file() and not path.is_symlink(),"missing failed scaled guard")
    guard=path.read_bytes()
    c.require(c.sha(guard)==FAILED_GUARD and guard==d["attempt.json"],"failed scaled guard drift")
    result=json.loads(d["application_session_result.json"])
    c.require(result["attempt_reserved"] is True and result["physical_acceptance"] is False
              and result["host_complete"] is True and result["physical_ddr_verified"] is True,
              "failed physical scope")
    return dict(previous,consumed_option_b_track_b_failed_attempt=guard)


def validate(raw,rev):
    d=c.records(raw,PIN)
    c.require(d["owner_revision.txt"].decode().strip()==REV,"preparation revision")
    c.require({k[7:] for k in d if k.startswith("inputs/")}==set(prep.INPUTS),"preparation source set")
    for name in prep.INPUTS:
        c.require(d["inputs/"+name]==q.git_bytes(REV,name)==q.git_bytes(rev,name)==(q.ROOT/name).read_bytes(),"source drift "+name)
    r=json.loads(d["result.json"])
    c.require(r["status"]==prep.PASS and all(r[k] is True for k in
        ("bl31_built","inventory_created","loader_derived","xsdb_smoke_pass"))
        and all(r[k] is False for k in ("physical_release","physical_authorized","board_access",
        "boot_authorized","arm_authorized","attempt_reserved","fsbl_rebuilt","pmu_rebuilt","linux_rebuilt","bitstream_created"))
        and r["exchanges_per_live"]==96 and r["debugger_staging_bytes"]==p.DDR_BYTES,"preparation scope")
    actual,e,pk,cap,native,protected=prep.admission(d["originals/compat.tar.gz"],d["originals/export.tar.gz"],
        d["originals/pack.tar.gz"],d["originals/replay.json"],rev)
    header,binding,digest=prep.binding_header(actual,native,protected)
    c.require(header==d["binding/m08_option_b_package.h"] and
              json.loads(d["binding/binding.json"])==dict(binding=binding,binding_sha256=digest),"binding replay")
    upstream={k[9:]:v for k,v in d.items() if k.startswith("upstream/")}
    files,meta=n.tfa_overlay(header,binding,digest,upstream)
    c.require(files=={k[10:]:v for k,v in d.items() if k.startswith("effective/")} and
              json.loads(d["overlay.json"])==meta,"firmware overlay replay")
    elf=d["bl31.elf"]
    c.require(c.sha(elf)==ELF==r["bl31_sha256"] and n.build_log_ok(d["build.txt"].decode()),"native BL31 evidence")
    protected=dict(protected,**{"application_candidate.dtb":native["payloads/application_candidate.dtb"]})
    values,inv=n.inventory(protected,e["nbo1_option_b.bit"],binding,elf)
    c.require(values=={k[9:]:v for k,v in d.items() if k.startswith("payloads/")} and
              inv==json.loads(d["payload_inventory.json"]),"inventory replay")
    c.require(n.old.code_words(elf,d["bl31_disassembly.txt"])==10574 and
              n.linked_tables(values["bl31_load0.bin"],binding)==json.loads(d["linked_binding.json"]),"linked code replay")
    aligned=p.aligned_values(values,inv)
    old_bundle={k[17:]:v for k,v in pk.items() if k.startswith("candidate_bundle/")}
    runner,rows=prep.rebind_runner(pk[q.RUNNER],json.loads(pk["manifest.json"]),old_bundle,aligned)
    m=json.loads(d["manifest.json"])
    c.require(runner==d[q.RUNNER] and c.sha(runner)==RUNNER and c.sha(d["manifest.json"])==MANIFEST
              and m["payloads"]==rows and m["binding_sha256"]==digest,"loader replay")
    bundle={q.BIT:aligned["nbo1_option_b.bit"],**{"payloads/"+name:aligned[key] for name,key in p.NAMES.items()}}
    c.require(bundle=={k[17:]:v for k,v in d.items() if k.startswith("candidate_bundle/")},"bundle allowlist")
    reference=d["host_only_expected_capture.bin"]
    c.require(reference==cap["host_only_expected_capture.bin"] and c.sha(reference)==c.ORACLE,"host oracle")
    return d,m,runner,bundle,reference


def run(base,out,archive,failed):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",physical_authorized=False,physical_release=False,board_access=False,
        boot_authorized=False,arm_authorized=False,attempt_reserved=False,release_reviewed=False,
        expected_outputs_staged=False,prepare_sha256=PIN[0],runner_sha256=RUNNER,manifest_sha256=MANIFEST)
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            v=(q.ROOT/name).read_bytes()
            c.require(v==q.git_bytes(rev,name),"uncommitted preflight input "+name)
            q.write(receipt,"inputs/"+name,v)
        unused(base)
        d,m,runner,bundle,reference=validate(archive.read_bytes(),rev)
        guards=retained_guards(base,rev,failed.read_bytes())
        c.require(len(guards)==16,"sixteen historical guards required")
        for name,value in guards.items():q.write(receipt,name,value)
        q.write(receipt,"original_prepare_result.json",d["result.json"])
        q.write(receipt,"manifest.json",d["manifest.json"])
        q.write(receipt,q.RUNNER,runner)
        q.write(receipt,"accepted_trained_axi_replay.json",d["originals/replay.json"])
        q.syntax_check(runner,receipt)
        smoke=old.fresh_xsdb_smoke()
        q.write(receipt,"fresh_xsdb_smoke.log",smoke)
        unused(base)
        result.update(status=PASS,historical_guards_verified=16,attempt_already_consumed=False,
            xsdb_smoke_pass=True,binding_sha256=prep.BINDING,bl31_sha256=ELF,
            debugger_staging_bytes=p.DDR_BYTES,capture_bytes=len(reference),exchanges_per_live=96,
            new_guard_name=ATTEMPT,host_backstop_seconds=old.HOST_BACKSTOP_SECONDS,uart_limit=old.UART_LIMIT)
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2));print(out/ARCHIVE)
    return 0 if result["status"]==PASS else 1


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("prepare","failed","out"):ap.add_argument("--"+name,type=Path,required=True)
    a=ap.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True);out=a.out.resolve(strict=True)
    if a.out.is_symlink() or out.parent!=base or not out.name.startswith("m08_option_b_track_b_rmw_preflight_") or not out.is_dir() or any(out.iterdir()):
        ap.error("fresh M08 preflight directory required")
    for path in (a.prepare,a.failed):
        if path.is_symlink() or not path.is_file():ap.error("regular original archive required")
    return run(base,out,a.prepare,a.failed)


if __name__=="__main__":raise SystemExit(main())
