#!/usr/bin/env python3
"""Guarded Track A combined offline package and cold preflight. No launch mode."""
import argparse
import json
from pathlib import Path
import re
import struct
import tempfile

import m08_option_b_guarded_tfa_native as n
import m08_option_b_guarded_owner as owner
import m08_option_b_population_loader as loader
import m08_option_b_population_xsdb_completion as completion
import m08_option_b_population_physical as transport
import m08_option_b_track_a_physical as pilot
import m08_option_b_scaled_population_physical as scaled
import m08_option_b_timed_capture as timed
from m08_option_b_track_a_capture_review import array
from m08_m085_boot_integration_review import find_archive

q=n.q
NATIVE_SHA="01c303af8535e4b7014e011fd84f17e9a0d69b85d39c47946adbd4315da910b5"
NATIVE_REV="f0e898f868d585883f61731599fbf7ff4018dd79"
NATIVE_BYTES=33926876
BL31_SHA="919787964e1ed8f7b6059124efdd489c313e5fb25bb8e34ac364db2972660ab5"
BINDING_SHA="38a16e2950ff0f5a089897c3ea7c43b6bf21142c000f243f509b94b4a3bfd8a8"
INVENTORY_SHA="5ddbce3484a0f2a4bd73d7225f1371e3043cb3fc2e70abd9b7cc6a9535b7b058"
BASE_SHA="edd936b222d70b7b1c2a1f1d12f4f86292a4df065202a15448ee15999608e897"
BASE_CAPTURE_SHA="507e0c2f3d8bdb4f7c0df2aa46181175e9dbadc3316214330f6f73c4b0b4fdd4"
LAST_SHA="b1d3152d2f49c593d6548ec5ce090a31033f3594b9bd659998348e79d0e91928"
LAST_GUARD="c10dc5eedd127e956355f0ed68bb3f39177cb667c5102fdb7acacfc91fba7532"
DT_SHA="a3c3cfcb152f267bcdf02c8ffbc3902827fef0c9810df55427d04f0ec99b0a18"
CAPTURE_BYTES=352256
LINES=5504
DDR_BYTES=6591116
UART_LIMIT=1048576
WAIT_MS=loader.WAIT_MS
TIMING="M08_OPTION_B_GUARDED_PROFILE_TIMING LINUX_KTIME_GET_RAW_NS frame_bytes=344 trace_cap=1 trace_mode=0"
BEGIN=b"M08_OPTION_B_GUARDED_CAPTURE_BEGIN"
END=b"M08_OPTION_B_GUARDED_CAPTURE_END"
ATTEMPT="m08_option_b_guarded_population_attempt_"+NATIVE_SHA+".json"
PASS="M08_OPTION_B_GUARDED_COLD_PREFLIGHT_ONLY"
ARCHIVE="original_option_b_guarded_cold_preflight.tar.gz"
SELF="scripts/m08_option_b_guarded_cold_preflight.py"
TEST="tests/test_m08_option_b_guarded_cold_preflight.py"
INPUTS=tuple(dict.fromkeys((*n.INPUTS,*scaled.INPUTS,*transport.HELPERS,*completion.INPUTS,
    transport.SELF,SELF,TEST,"scripts/m08_option_b_track_a_capture_review.py",
    "scripts/m08_option_b_guarded_owner.py","scripts/m08_option_b_track_a_native_pack.py",
    "scripts/m08_option_b_guarded_physical.py","tests/test_m08_option_b_guarded_physical.py")))


def need(ok,reason):
    if not ok:raise ValueError(reason)


def exact_json(raw,obj,label):
    if json.loads(raw)!=json.loads(json.dumps(obj)):raise ValueError(label)


def accepted_native(raw,rev):
    d=q.records(q.exact(raw,NATIVE_SHA,"accepted guarded native TF-A",NATIVE_BYTES))
    if len(d)!=205 or d["owner_revision.txt"].decode().strip()!=NATIVE_REV:
        raise ValueError("guarded native receipt identity")
    n.fs.b.ex.verify_sources(d,n.INPUTS,NATIVE_REV,rev)
    r=json.loads(d["result.json"])
    if (r.get("status")!=n.PASS or "error" in r or
        any(r.get(k) is not True for k in ("bl31_built","inventory_created","binding_created","dt_candidate_created","offline_owner_enabled")) or
        any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized","physical_authorized","pmu_rebuilt","fsbl_rebuilt","bitstream_created","coalescing_used")) or
        (r.get("bl31_sha256"),r.get("bl31_bytes"),r.get("binding_sha256"),r.get("inventory_sha256"),r.get("linked_instruction_words"),r.get("exchanges_per_live"))!=
        (BL31_SHA,654944,BINDING_SHA,INVENTORY_SHA,10574,96) or r.get("guarded_scope")!=n.guarded_scope()):
        raise ValueError("guarded native result scope")
    protected,bit,base=n.accepted(d["accepted_original_protected_fsbl.tar.gz"],rev)
    with tempfile.TemporaryDirectory() as tmp:
        payloads,header,binding,digest,plan=n.generate_binding(dict(protected,Image=base["Image"]),bit,Path(tmp)/"application_candidate.dtb")
    if (digest!=BINDING_SHA or header!=d["binding/m08_option_b_package.h"] or
        payloads["application_candidate.dtb"]!=d["application_candidate.dtb"] or
        base["workload.json"]!=d["workload.json"]):
        raise ValueError("guarded binding replay")
    exact_json(d["binding/binding.json"],dict(binding=binding,binding_sha256=digest),"binding JSON")
    exact_json(d["candidate_boot_layout.json"],plan,"candidate boot layout")
    exact_json(d["guarded_scope.json"],n.guarded_scope(),"guarded scope")
    pins={**n.tfa.PINS,**n.fs.prior.EXTRA_PINS,n.fs.prior.PLATFORM:n.stage.PLATFORM_PIN}
    upstream={k[9:]:v for k,v in d.items() if k.startswith("upstream/")}
    if set(upstream)!=set(pins) or any(n.tfa.blob(v)!=pins[k] for k,v in upstream.items()):
        raise ValueError("vendor source identity")
    effective,meta=n.tfa_overlay(header,binding,digest,upstream)
    if effective!={k[10:]:v for k,v in d.items() if k.startswith("effective/")}:
        raise ValueError("effective overlay replay")
    exact_json(d["overlay.json"],meta,"overlay metadata")
    exact_json(d["lifetime_scope.json"],n.overlay_scope(effective),"lifetime scope")
    if (not n.build_log_ok(d["build.txt"].decode()) or not d["lifetime_test.txt"].endswith(b"exit=0\n") or
        b"M08_OPTION_B_LIFETIME_PASS live=96 fault_positions=96" not in d["lifetime_test.txt"].splitlines()):
        raise ValueError("native build/lifetime evidence")
    elf=q.exact(d["bl31.elf"],BL31_SHA,"linked guarded BL31",654944)
    values,inv=n.inventory(payloads,bit,binding,elf)
    inv["guarded_scope"]=n.guarded_scope()
    if values!={k[9:]:v for k,v in d.items() if k.startswith("payloads/")}:
        raise ValueError("native payload bytes")
    exact_json(q.exact(d["payload_inventory.json"],INVENTORY_SHA,"guarded inventory"),inv,"inventory replay")
    exact_json(d["linked_binding.json"],n.linked_tables(values["bl31_load0.bin"],binding),"linked tables")
    if n.old.code_words(elf,d["bl31_disassembly.txt"])!=10574:raise ValueError("linked instructions")
    return values,inv,base



# Historical loader reuse is not current-DUT source reuse. The old compact
# pack predates the accepted scaled RMW repair; its RTL must match PACK_REV,
# not the guarded experiment's current revision. Keep the actual replay
# helpers on their exact reviewed bytes.
HISTORICAL_REPLAY_HELPERS=(
    "scripts/m08_m085_qualified_physical_session.py",
    "scripts/m08_option_b_population_loader.py",
)


def historical_pack_sources(d,rev):
    sources={k[7:]:v for k,v in d.items() if k.startswith("inputs/")}
    need(len(sources)==134,"historical pack source count")
    for name,v in sources.items():
        need(v==q.git_bytes(completion.PACK_REV,name),"historical pack source drift "+name)
    for name in HISTORICAL_REPLAY_HELPERS:
        need(name in sources and sources[name]==q.git_bytes(rev,name)==(q.ROOT/name).read_bytes(),
             "historical loader helper drift "+name)


def historical_pack(raw,rev):
    """Replay the exact historical transport without requiring old DUT RTL today."""
    d=q.records(q.exact(raw,completion.PACK_SHA,"original missing-XSDB population pack",completion.PACK_BYTES))
    if len(d)!=156 or d["owner_revision.txt"].decode().strip()!=completion.PACK_REV:
        raise ValueError("original population pack identity")
    completion.check_result(json.loads(d["result.json"]))
    historical_pack_sources(d,rev)
    native=q.records(q.exact(d["accepted_original_population_tfa_native.tar.gz"],completion.NATIVE_SHA,"native original",31774712))
    pilot=q.records(q.exact(d["accepted_original_pilot_pack.tar.gz"],completion.PILOT_SHA,"pilot original",27835097))
    if len(native)!=197 or len(pilot)!=143:raise ValueError("nested ledger count")
    values={k[9:]:v for k,v in native.items() if k.startswith("payloads/")}
    aligned=loader.aligned_values(values,json.loads(native["payload_inventory.json"]))
    original,oldmanifest=pilot[q.RUNNER],pilot["manifest.json"]
    runner,rows,gate=loader.derive(original,oldmanifest,aligned)
    q.exact(runner,completion.RUNNER_SHA,"population runner")
    if (d[q.RUNNER]!=runner or d["original_"+q.RUNNER]!=original or
        d["original_pilot_manifest.json"]!=oldmanifest or d["population_uart_gate.tcl"]!=gate.encode("ascii")):
        raise ValueError("population runner replay")
    manifest=json.loads(q.exact(d["manifest.json"],completion.MANIFEST_SHA,"population manifest"))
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



def align(values,inv):
    expected=set(loader.NAMES.values())|{"nbo1_option_b.bit","bl31.elf"}
    need(set(values)==set(inv["artifacts"])==expected,"payload allowlist")
    for name,data in values.items():
        need(inv["artifacts"][name]==dict(bytes=len(data),sha256=q.sha(data)),"artifact "+name)
    dt=q.exact(values["application_candidate.dtb"],DT_SHA,"bound DT",46310)
    need(struct.unpack_from(">II",dt)==(0xd00dfeed,len(dt)),"FDT header")
    aligned=dict(values)
    aligned["application_candidate.dtb"]=dt+b"\0\0"
    spans=[]
    ext=inv["staged_extents"]
    need(len(ext)==6 and len({r["name"] for r in ext})==6,"six DDR extents")
    for name,addr in loader.ADDR.items():
        if addr is None:continue
        key=loader.NAMES[name];raw=values[key];data=aligned[key]
        rows=[r for r in ext if r["name"]==key]
        need(len(rows)==1 and all(rows[0].get(k)==v for k,v in
            dict(address=addr,bytes=len(raw),sha256=q.sha(raw)).items()),"DDR identity "+name)
        need(len(data)>0 and len(data)%4==addr%4==0,"DDR alignment")
        spans.append((addr,addr+len(data)))
    spans.sort()
    need(sum(b-a for a,b in spans)==DDR_BYTES and all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
        and all(b<=0x7fe00000 for a,b in spans),"DDR spans")
    return aligned


def gate_from(old):
    """Transform the previously qualified population-only UART gate."""
    g=old
    for x,y in ((loader.TIMING,TIMING),("M08_OPTION_B_CAPTURE_BEGIN",BEGIN.decode()),
        ("M08_OPTION_B_CAPTURE_END",END.decode()),("$end-$begin!=1345","$end-$begin!=5505"),
        ("172032-$count","704512-$count"),("$count!=172032","$count!=704512"),
        (">524288",">1048576")):
        # Timing and delimiters intentionally occur in multiple validated places.
        counts={loader.TIMING:2,"M08_OPTION_B_CAPTURE_BEGIN":2,"M08_OPTION_B_CAPTURE_END":2,">524288":2}
        need(g.count(x)==counts.get(x,1),"UART gate anchor "+x)
        g=g.replace(x,y)
    return g


def derive(raw,manifest_raw,values,inv):
    q.exact(raw,completion.RUNNER_SHA,"prior population runner")
    q.exact(manifest_raw,completion.MANIFEST_SHA,"prior population manifest")
    old=json.loads(manifest_raw);aligned=align(values,inv)
    s=raw.decode("ascii")
    bit=aligned["nbo1_option_b.bit"]
    s=loader.once(s,"m085_check_file $bit 7797839 "+old["bitstream_sha256"],
        "m085_check_file $bit %d %s"%(len(bit),q.sha(bit)))
    prior={r["name"]:r for r in old["payloads"]}
    need(set(prior)==set(loader.NAMES),"old payload set")
    rows=[]
    for name,key in loader.NAMES.items():
        r=prior[name];v=aligned[key];h=q.sha(v)
        need(r.get("address")==loader.ADDR[name],"unchanged loader address "+name)
        s=loader.once(s,f'{name} {r["bytes"]} {r["sha256"]}',f"{name} {len(v)} {h}")
        rows.append(dict(r,bytes=len(v),sha256=h))
    a=s.index("# NBO1 UART-only gate.");b=s.index("proc m085_run {} {",a)
    gate=gate_from(s[a:b]);s=s[:a]+gate+s[b:]
    s=loader.once(s,"# M08.6 NBO1 Track A timed population candidate, offline qualification only.",
                  "# M08.7 NBO1 Track A guarded population candidate, offline qualification only.")
    release="mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"
    tail="    nbo1_wait $uart\n    return\n}"
    need(s.count(release)==s.count(tail)==1 and s.index(release)<s.index(tail),"single release boundary")
    need(old["bitstream_sha256"] not in s,"stale bit identity")
    # Only transport aliases, never oracle, reference capture or BL31 ELF.
    bundle={q.BIT:bit,**{"payloads/"+k:aligned[v] for k,v in loader.NAMES.items()}}
    return s.encode("ascii"),rows,gate,bundle


def decode_uart(raw):
    need(len(raw)<=UART_LIMIT,"UART limit")
    lines=raw.splitlines()
    need(lines.count(BEGIN)==lines.count(END)==1,"capture envelope")
    a,b=lines.index(BEGIN),lines.index(END)
    need(b-a==LINES+1,"capture line count")
    rows=lines[a+1:b]
    need(all(re.fullmatch(rb"[0-9a-f]{128}",row) for row in rows),"capture hex extent")
    observed=bytes.fromhex(b"".join(rows).decode("ascii"))
    need(len(observed)==CAPTURE_BYTES,"capture extent")
    return observed


def reference(raw,base):
    d=q.records(q.exact(raw,BASE_SHA,"accepted Track A physical population",68336880))
    need(len(d)==194,"baseline ledger")
    capture=q.exact(d["observed_capture.bin"],BASE_CAPTURE_SHA,"accepted timed capture",86016)
    oracle=q.exact(d["host_only_population_oracle.json"],timed.ORACLE_SHA,"accepted population oracle")
    compact,_=timed.expected(oracle)
    stats=timed.compare(capture,compact)
    pixels=q.exact(array(base["m08_option_b_workload.h"],b"app_pixels"),
        "739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e","TRAIN pixels",802816)
    return capture,oracle,pixels,stats


def compare(raw,accepted,pixels):
    reviewed=owner.review(raw,accepted,pixels,32)
    reviewed["baseline_median_service_ns"]=timed.compare(accepted,b"".join(
        accepted[i:i+68] for i in range(0,len(accepted),84)))["median_ns"]
    reviewed["median_service_ratio"]=reviewed["median_service_ns"]/reviewed["baseline_median_service_ns"]
    reviewed["matched_predictions"]=1024
    reviewed["matched_counts"]=10240
    return reviewed


def unused(base):
    path=base/ATTEMPT
    need(not path.exists() and not path.is_symlink(),"guarded attempt already consumed")


def historical(base,rev):
    # Re-run the established 17-guard chain and independently bind the final
    # accepted scaled physical archive to its live eighteenth guard.
    failed=find_archive(base,scaled.f.old.ARCHIVE,scaled.f.FAILED_PHYSICAL[0]).read_bytes()
    repaired=find_archive(base,scaled.pilot.ARCHIVE,scaled.PILOT[0]).read_bytes()
    retained=scaled.guards(base,rev,failed,repaired)
    d=q.records(q.exact(find_archive(base,scaled.ARCHIVE,LAST_SHA).read_bytes(),LAST_SHA,
                      "accepted scaled physical population",86350751))
    need(len(d)==214 and len(retained)==17 and all(d.get(k)==v for k,v in retained.items()),
        "historical 17 guard chain")
    path=base/scaled.ATTEMPT
    need(path.is_file() and not path.is_symlink(),"eighteenth guard absent")
    guard=q.exact(path.read_bytes(),LAST_GUARD,"eighteenth guard")
    need(guard==d["attempt.json"],"eighteenth archive guard")
    return dict(retained,consumed_scaled_population_attempt=guard)


def prepare(base,out,native_archive):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",physical_release=False,physical_authorized=False,
        board_access=False,boot_authorized=False,arm_authorized=False,attempt_reserved=False,
        expected_outputs_staged=False,timing_measured=False,release_reviewed=False)
    try:
        rev=q.current_revision()
        q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            v=(q.ROOT/name).read_bytes()
            need(v==q.git_bytes(rev,name),"uncommitted input "+name)
            q.write(receipt,"inputs/"+name,v)
        unused(base)
        native_raw=native_archive.read_bytes()
        values,inv,baseline=accepted_native(native_raw,rev)
        old_raw=find_archive(base,completion.PACK_ARCHIVE,completion.PACK_SHA).read_bytes()
        old,path=historical_pack(old_raw,rev)
        need(path==pilot.XSDB_PATH,"reviewed XSDB path")
        runner,rows,gate,bundle=derive(old[q.RUNNER],old["manifest.json"],values,inv)
        capture,oracle,pixels,stats=reference(find_archive(base,transport.ARCHIVE,BASE_SHA).read_bytes(),baseline)
        retained=historical(base,rev)
        need(len(retained)==18,"18 historical guards required")
        for name,v in retained.items():q.write(receipt,name,v)
        for name,v in (("accepted_native.tar.gz",native_raw),
                       ("prior_manifest.json",old["manifest.json"]),("prior_"+q.RUNNER,old[q.RUNNER]),
                       ("host_only_baseline_capture.bin",capture),("host_only_population_oracle.json",oracle),
                       ("host_only_pixels.bin",pixels),(q.RUNNER,runner),("guarded_uart_gate.tcl",gate.encode())):
            q.write(receipt,name,v)
        for name,v in bundle.items():q.write(receipt,"candidate_bundle/"+name,v)
        q.syntax_check(runner,receipt)
        # Test the actual derived Tcl against a complete synthetic structural
        # capture; no numerical or timing claim. Negative truncation must fail.
        dummy=synthetic_uart()
        pilot.uart_structure(dummy,gate)
        need(decode_uart(dummy)==bytes(CAPTURE_BYTES),"synthetic decode")
        try:pilot.uart_structure(dummy.replace(END,b"MISSING"),gate)
        except ValueError:pass
        else:raise ValueError("truncated gate accepted")
        manifest=dict(profile="NBO1_TRACK_A_GUARDED_COLD_OFFLINE_ONLY",owner_revision=rev,
            native_sha256=NATIVE_SHA,binding_sha256=BINDING_SHA,prior_pack_sha256=completion.PACK_SHA,
            bitstream_sha256=q.sha(values["nbo1_option_b.bit"]),runner_sha256=q.sha(runner),
            payloads=rows,debugger_staging_bytes=DDR_BYTES,capture_bytes=CAPTURE_BYTES,frames=1024,
            frame_bytes=344,trace_cap=1,trace_mode=0,uart_lines=LINES,uart_limit=UART_LIMIT,
            observation_timeout_ms=WAIT_MS,dt_bound_bytes=46310,dt_bound_sha256=DT_SHA,
            dt_transport_padding_bytes=2,contains_conditional_arm=True,
            expected_outputs_staged=False,physical_release=False,physical_authorized=False,
            boot_authorized=False,arm_authorized=False,timing_measured=False)
        q.put_json(receipt,"manifest.json",manifest)
        smoke=pilot.fresh_xsdb_smoke()
        q.write(receipt,"fresh_xsdb_smoke.log",smoke)
        unused(base)
        result.update(status=PASS,native_replayed=True,loader_derived=True,synthetic_gate_pass=True,
            historical_guards_verified=18,xsdb_smoke_pass=True,xsdb_path=path,
            runner_sha256=q.sha(runner),manifest_sha256=q.sha((receipt/"manifest.json").read_bytes()),
            native_sha256=NATIVE_SHA,binding_sha256=BINDING_SHA,debugger_staging_bytes=DDR_BYTES,
            capture_bytes=CAPTURE_BYTES,frames=1024,uart_lines=LINES,
            baseline_capture_sha256=BASE_CAPTURE_SHA,baseline_median_ns=stats["median_ns"],
            new_guard_name=ATTEMPT)
    except (Exception,KeyboardInterrupt) as err:
        result["error"]=str(err) or type(err).__name__
    finally:
        q.put_json(receipt,"result.json",result);q.seal(out,ARCHIVE)
    print(json.dumps(result,indent=2))
    return 0 if result["status"]==PASS else 1


def synthetic_uart():
    lines=[b"M085 JTAG STAGING ONLY",b"M085 JTAG FINAL DENY HANDOFF",
           b"M085_STARTUP_QUALIFY PASS; ARM disabled",
           b"NBO1 boot payload hashes verified; ARM not yet attempted",
           b"NBO1 op=1 rc=0 state=1 seq=95",b"NBO1 op=3 rc=0 state=3 seq=297",
           TIMING.encode(),b"M08_OPTION_B_OWNER terminal rc=0 frames=1024 capture=1 retained=1",
           b"M08_OPTION_B_INIT",BEGIN]
    return b"\n".join(lines+[b"0"*128]*LINES+[END,b"M08_OPTION_B_IDLE_NO_COMMANDS",b""])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--native",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args()
    base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True)
    archive=a.native.resolve(strict=True)
    if (a.out.is_symlink() or a.native.is_symlink() or out.parent!=base or
        not out.name.startswith("m08_option_b_guarded_cold_preflight_") or not out.is_dir() or
        any(out.iterdir()) or archive.parent.parent!=base or archive.name!=n.ARCHIVE):
        ap.error("fresh M08 output and exact original guarded native archive required")
    return prepare(base,out,archive)


if __name__=="__main__":raise SystemExit(main())
