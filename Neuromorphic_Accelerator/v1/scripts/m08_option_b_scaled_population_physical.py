#!/usr/bin/env python3
"""Exact scaled population offline preflight and locked one-shot release."""
import argparse
import json
import os
from pathlib import Path
import tempfile
import sys
import m08_option_b_scaled_population_prepare as prep
import m08_option_b_population_physical as transport
import m08_option_b_track_b_rmw_physical as pilot
import m08_application_physical as physical

c,q,f,p=prep.c,prep.q,prep.f,prep.p
PIN=("cd2224f0c53aa1a090f548dedc0c6cb868b597c116b05c79920bb53630f30d45",78670058,248)
REV="a108e3f2b944068b48f75bda141456f930c3cfdb"
PILOT=("810e61c77841271d031e55dc5680d9c568083b2192ee4f224c2ee6526b68f296",65448431,201)
GUARD="7d7cfeecd5fccc452cbd0d6773e1a1a35ba18b70c28151e00496adb9dc73b318"
ATTEMPT="m08_option_b_scaled_population_attempt_"+PIN[0]+".json"
PREFIX="m08_option_b_scaled_population_"
PREFLIGHT_ARCHIVE="original_option_b_scaled_population_cold_preflight.tar.gz"
ARCHIVE="original_option_b_scaled_population_physical.tar.gz"
PASS="M08_OPTION_B_SCALED_POPULATION_COLD_PREFLIGHT_ONLY"
SUCCESS="M08_OPTION_B_SCALED_POPULATION_TIMED_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED"
REVIEWED_PREFLIGHT_SHA="30f30ca96ccdfb49faa8ba043e64e87fe71f4c96d6646c839dd39acad1304f8f"
PREFLIGHT_REV="2818c7812718cacdf123cb01ae05bbc2c287a920"
SELF="scripts/m08_option_b_scaled_population_physical.py"
TEST="tests/test_m08_option_b_scaled_population_physical.py"
INPUTS=tuple(dict.fromkeys((*prep.INPUTS,*pilot.INPUTS,*transport.HELPERS,transport.SELF,SELF,TEST)))

def unused(base):
    path=base/ATTEMPT
    c.require(not path.exists() and not path.is_symlink(),"population attempt consumed")

def guards(base,rev,failed,pilot_raw):
    g=f.retained_guards(base,rev,failed)
    d=c.records(pilot_raw,PILOT)
    c.require(len(g)==16 and all(d.get(k)==v for k,v in g.items()),"historical guard drift")
    path=base/f.ATTEMPT
    c.require(path.is_file() and not path.is_symlink(),"pilot guard absent")
    v=path.read_bytes()
    c.require(c.sha(v)==GUARD and v==d["attempt.json"],"pilot guard drift")
    return dict(g,consumed_repaired_pilot_attempt=v)

def validate(raw,rev):
    d=c.records(raw,PIN)
    c.require(d["owner_revision.txt"].decode().strip()==REV,"preparation revision")
    c.require({k[7:] for k in d if k.startswith("inputs/")}==set(prep.INPUTS),"source set")
    for k in INPUTS:
        v=(q.ROOT/k).read_bytes()
        c.require(v==q.git_bytes(rev,k),"uncommitted source "+k)
        if k in prep.INPUTS:c.require(v==d["inputs/"+k]==q.git_bytes(REV,k),"source drift "+k)
    r=json.loads(d["result.json"])
    c.require(r["status"]==prep.PASS and all(r[k] is True for k in ("bl31_built","inventory_created","loader_derived","xsdb_smoke_pass")) and all(r[k] is False for k in ("physical_release","physical_authorized","board_access","boot_authorized","arm_authorized","attempt_reserved","fsbl_rebuilt","pmu_rebuilt","linux_rebuilt","bitstream_created")) and r["exchanges_per_live"]==96,"preparation scope")
    prior,*_=f.validate(d["accepted_pilot_prepare.tar.gz"],rev)
    linux=prep.accepted_linux(d["accepted_population_linux.tar.gz"],rev)
    compact=prep.oracle_compact(d["host_only_population_oracle.json"])
    c.require(compact==d["host_only_expected_compact.bin"],"oracle drift")
    with tempfile.TemporaryDirectory() as tmp:
        boot,header,binding,digest=prep.population_binding(prior,linux,Path(tmp))
    c.require(header==d["binding/m08_option_b_package.h"] and json.loads(d["binding/binding.json"])==dict(binding=binding,binding_sha256=digest),"binding replay")
    elf=d["bl31.elf"]
    values,inv=prep.n.inventory(boot,prior["payloads/nbo1_option_b.bit"],binding,elf)
    c.require(json.loads(d["payload_inventory.json"])==inv and all(d["payloads/"+k]==v for k,v in values.items()),"inventory replay")
    c.require(prep.n.old.code_words(elf,d["bl31_disassembly.txt"])==10574 and json.loads(d["linked_binding.json"])==prep.n.linked_tables(values["bl31_load0.bin"],binding),"linked code")
    runner,rows,gate,aligned=prep.derive_runner(prior,values,inv)
    m=json.loads(d["manifest.json"])
    c.require(runner==d[q.RUNNER] and gate.encode()==d["population_uart_gate.tcl"] and rows==m["payloads"] and c.sha(runner)==r["runner_sha256"] and c.sha(d["manifest.json"])==r["manifest_sha256"],"loader replay")
    bundle={q.BIT:aligned["nbo1_option_b.bit"],**{"payloads/"+k:aligned[v] for k,v in p.NAMES.items()}}
    c.require(bundle=={k[17:]:v for k,v in d.items() if k.startswith("candidate_bundle/")},"transport allowlist")
    return d,m,runner,bundle,compact,gate

def require_release(raw):
    c.require(REVIEWED_PREFLIGHT_SHA is not None,"release locked pending independent preflight review")
    d=q.records(q.exact(raw,REVIEWED_PREFLIGHT_SHA,"reviewed preflight",368157))
    c.require(len(d)==186 and d["owner_revision.txt"].decode().strip()==PREFLIGHT_REV,"preflight ledger/revision")
    c.require({k[7:] for k in d if k.startswith("inputs/")}==set(INPUTS),"preflight source set")
    c.require(c.sha(d["manifest.json"])=="2caf038db23916aebe25e98ff82df5b86bb2aa649f17cbc37dfc8eba6d30c9fa" and c.sha(d[q.RUNNER])=="bd3f14de3618a0d42c2ee50c551294235335fb1b4a408be5271fcf4ffaf26b86","preflight transport identity")
    c.require(c.sha(d["fresh_xsdb_smoke.log"])=="8c64a26c1699a2ea7dfef401a9ad1c34cc40056d88e543ea0ea541f714bea272","preflight smoke")
    return d

def run(base,out,args):
    session=out/"receipt";session.mkdir()
    result=dict(status="INCOMPLETE",physical_authorized=False,physical_acceptance=False,allocation_release_authorized=False,attempt_reserved=False,board_access=False,timing_measured=False,expected_outputs_staged=False)
    try:
        rev=q.current_revision()
        unused(base)
        raw=args.prepare.read_bytes();failed=args.failed.read_bytes();pilot_raw=args.pilot.read_bytes()
        d,m,runner,bundle,compact,gate=validate(raw,rev)
        retained=guards(base,rev,failed,pilot_raw)
        smoke=f.old.fresh_xsdb_smoke()
        unused(base)
        for k in INPUTS:q.write(session,"inputs/"+k,(q.ROOT/k).read_bytes())
        q.write(session,"owner_revision.txt",(rev+"\n").encode())
        for k,v in retained.items():q.write(session,k,v)
        q.write(session,"manifest.json",d["manifest.json"]);q.write(session,q.RUNNER,runner)
        q.syntax_check(runner,session)
        q.write(session,"fresh_xsdb_smoke.log",smoke)
        result.update(prepare_sha256=PIN[0],manifest_sha256=c.sha(d["manifest.json"]),runner_sha256=c.sha(runner),historical_guards_verified=17,xsdb_smoke_pass=True,attempt_already_consumed=False,frames=1024,capture_bytes=86016,debugger_staging_bytes=prep.DDR_BYTES,exchanges_per_live=96)
        if args.verify_only:result["status"]=PASS
        else:
            release_raw=args.preflight.read_bytes();release=require_release(release_raw)
            rr=json.loads(release["result.json"])
            c.require(rr["status"]==PASS and all(rr.get(k)==v for k,v in result.items() if k!="status") and all(release.get(k)==v for k,v in retained.items()) and release[q.RUNNER]==runner and release["manifest.json"]==d["manifest.json"],"preflight drift")
            for k in INPUTS:
                c.require(release["inputs/"+k]==q.git_bytes(PREFLIGHT_REV,k),"reviewed source drift "+k)
                if k not in (SELF,TEST):c.require(release["inputs/"+k]==(q.ROOT/k).read_bytes(),"release helper drift "+k)
            q.write(session,"accepted_prepare.tar.gz",raw);q.write(session,"accepted_preflight.tar.gz",release_raw)
            for k,v in bundle.items():q.write(session,"verified_bundle/"+k,v)
            uart=physical.uart_preflight(args.uart)
            def reserve():
                c.require(guards(base,rev,failed,pilot_raw)==retained,"guard drift")
                unused(base)
                path=base/ATTEMPT
                with path.open("x") as file:
                    json.dump(dict(prepare_sha256=PIN[0],preflight_sha256=REVIEWED_PREFLIGHT_SHA,owner_revision=rev,frames=1024,trace_mode=0,exchanges_per_live=96,operator_approved=True),file);file.flush();os.fsync(file.fileno())
                fd=os.open(base,os.O_RDONLY|os.O_DIRECTORY)
                try:os.fsync(fd)
                finally:os.close(fd)
                result["attempt_reserved"]=True
                q.write(session,"attempt.json",path.read_bytes())
            c.require(transport.run_host(session,uart,reserve),"host incomplete")
            result["host_complete"]=True
            f.old.check_staged(session,bundle,m);result["physical_ddr_verified"]=True
            uart_raw=(session/"uart.log").read_bytes()
            f.old.uart_structure(uart_raw,gate)
            observed=transport.decode_uart(uart_raw)
            q.write(session,"observed_capture.bin",observed)
            checked=prep.timed.compare(observed,compact)
            q.put_json(session,"timed_capture_comparison.json",checked)
            result.update(status=SUCCESS,timing_measured=True,**{k:v for k,v in checked.items() if k not in ("service_ns","frames")})
    except (Exception,KeyboardInterrupt) as exc:
        result["error"]=str(exc) or type(exc).__name__
    finally:
        q.put_json(session,"result.json",result)
        q.seal(out,PREFLIGHT_ARCHIVE if args.verify_only else ARCHIVE)
        print(json.dumps(result,indent=2))
        if not args.verify_only:print("Power off; preserve evidence; no retry.",flush=True)
    return 0 if result["status"] in (PASS,SUCCESS) else 1

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only",action="store_true")
    mode.add_argument("--run-population",action="store_true")
    for k in ("prepare","failed","pilot","out"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--preflight",type=Path)
    ap.add_argument("--uart",type=Path)
    ap.add_argument("--approve-cold-population",action="store_true")
    a=ap.parse_args()
    try:
        if a.run_population:
            c.require(a.approve_cold_population and a.preflight and a.uart,"explicit cold approval required")
            require_release(a.preflight.read_bytes())
        else:c.require(not a.approve_cold_population and not a.preflight and not a.uart,"offline only")
        base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
        out=a.out.resolve(strict=True)
        prefix=PREFIX+("cold_preflight_" if a.verify_only else "physical_")
        c.require(not a.out.is_symlink() and out.parent==base and out.name.startswith(prefix) and out.is_dir() and not any(out.iterdir()),"fresh output required")
        return run(base,out,a)
    except (Exception,KeyboardInterrupt) as exc:
        print("Cold gate refused:",exc,file=sys.stderr);return 1

if __name__=="__main__":raise SystemExit(main())
