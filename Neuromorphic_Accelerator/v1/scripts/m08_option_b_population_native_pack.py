#!/usr/bin/env python3
"""Offline population-native replay and loader preflight only. Never launch XSDB target commands."""
import argparse
import contextlib
import json
from pathlib import Path
import tempfile
import shutil

import m08_option_b_population_tfa_native as native
import m08_option_b_population_binding as pop
import m08_option_b_track_a_native_pack as pilot
import m08_option_b_population_loader as loader
import m08_m085_startup_physical_session as host

n=pop.n
q=n.q
NATIVE_SHA="49e0e7b596f60ac7ace3003cc3800e5b6d766c489a9d263dec932a50dd9ce101"
NATIVE_REV="72ce56ca143d401a0c0c6957850c65bad846cc79"
NATIVE_BYTES=31774712
BL31_SHA="977a6670e2ba0a41e3ec9324ae0f9a9f8fb9842b2a50228a94d178eb1cc4d40d"
BINDING_SHA="ff2124c70d3212ad635a9993c4a5fb449ebabfcdbd4cd4731440d9ad72dacaae"
INVENTORY_SHA="2661bac81af1f78f812bce57f765f3398f91e81749237adc7ef4151ebe14230e"
PILOT_SHA="3ae27376c296bfb1f5e890aa381eac83cd79af421a77e18cae6aaff89a1ba186"
RUNNER_SHA="9925ddc58c6627aa1e081b5cd4db35a2d4b2d9c18f6ebb5f7600b5762fab3180"
PASS="M08_OPTION_B_POPULATION_OFFLINE_LOADER_PREFLIGHT_ONLY"
ARCHIVE="original_option_b_population_native_pack.tar.gz"
SELF="scripts/m08_option_b_population_native_pack.py"
TEST="tests/test_m08_option_b_population_native_pack.py"
INPUTS=tuple(dict.fromkeys((*native.INPUTS,*pilot.INPUTS,SELF,TEST,
    "scripts/m08_option_b_population_loader.py","scripts/m08_option_b_timed_capture.py")))


def exact_json(raw,obj,label):
    if json.loads(raw)!=json.loads(json.dumps(obj)):raise ValueError(label)


def accepted_native(raw,rev):
    d=q.records(q.exact(raw,NATIVE_SHA,"accepted population native TF-A",NATIVE_BYTES))
    if len(d)!=197 or d["owner_revision.txt"].decode().strip()!=NATIVE_REV:
        raise ValueError("population native receipt identity")
    n.fs.b.ex.verify_sources(d,native.INPUTS,NATIVE_REV,rev)
    r=json.loads(d["result.json"])
    if (r.get("status")!=native.PASS or "error" in r or
        any(r.get(k) is not True for k in ("bl31_built","inventory_created","binding_created","dt_candidate_created","offline_owner_enabled")) or
        any(r.get(k) is not False for k in ("physical_release","board_access","boot_authorized","arm_authorized","physical_authorized","pmu_rebuilt","fsbl_rebuilt","bitstream_created","coalescing_used")) or
        (r.get("bl31_sha256"),r.get("bl31_bytes"),r.get("binding_sha256"),r.get("inventory_sha256"),r.get("linked_instruction_words"),r.get("exchanges_per_live"),r.get("frames"),r.get("trace_cap"),r.get("trace_mode"),r.get("capture_bytes"),r.get("population_linux_sha256"))!=
        (BL31_SHA,654960,BINDING_SHA,INVENTORY_SHA,10574,96,1024,1,0,loader.CAPTURE_BYTES,pop.LINUX_SHA)):
        raise ValueError("population native result scope")
    protected,bit,base=n.accepted(d["accepted_original_protected_fsbl.tar.gz"],rev)
    linux=pop.accepted(d["accepted_original_population_linux.tar.gz"],rev)
    with tempfile.TemporaryDirectory() as tmp:
        payloads,header,binding,digest,plan=pop.combine(protected,bit,base,linux,Path(tmp)/"application_candidate.dtb")
    if (digest!=BINDING_SHA or header!=d["binding/m08_option_b_package.h"] or
        payloads["application_candidate.dtb"]!=d["application_candidate.dtb"] or
        payloads["application_console_disabled.dtb"]!=d["application_console_disabled.dtb"] or
        linux["workload.json"]!=d["workload.json"]):
        raise ValueError("population binding replay")
    exact_json(d["binding/binding.json"],dict(binding=binding,binding_sha256=digest),"binding JSON")
    exact_json(d["candidate_boot_layout.json"],plan,"candidate boot layout")
    exact_json(d["population_scope.json"],dict(linux_sha256=pop.LINUX_SHA,frames=1024,trace_cap=1,trace_mode=0,
        capture_bytes=loader.CAPTURE_BYTES,timing="LINUX_KTIME_GET_RAW_NS",physical_authorized=False),"population scope")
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
    elf=q.exact(d["bl31.elf"],BL31_SHA,"linked population BL31",654960)
    values,inv=n.inventory(payloads,bit,binding,elf)
    inv["population_linux_sha256"]=pop.LINUX_SHA
    if values!={k[9:]:v for k,v in d.items() if k.startswith("payloads/")}:
        raise ValueError("native payload bytes")
    exact_json(q.exact(d["payload_inventory.json"],INVENTORY_SHA,"population inventory"),inv,"inventory replay")
    exact_json(d["linked_binding.json"],n.linked_tables(values["bl31_load0.bin"],binding),"linked tables")
    if n.old.code_words(elf,d["bl31_disassembly.txt"])!=10574:raise ValueError("linked instructions")
    return values,inv


def accepted_pilot(raw):
    d=q.records(q.exact(raw,PILOT_SHA,"accepted prior pilot pack",27835097))
    if len(d)!=143 or d["owner_revision.txt"].decode().strip()!="475733e1218fd8fcf192aabb9636f21fea00b1bd":
        raise ValueError("pilot pack identity")
    return (q.exact(d[q.RUNNER],loader.PILOT_RUNNER_SHA,"pilot runner"),
            q.exact(d["manifest.json"],loader.PILOT_MANIFEST_SHA,"pilot manifest"))


def build(out,archive,pilot_archive):
    receipt=out/"receipt";receipt.mkdir()
    result=dict(status="INCOMPLETE",physical_release=False,physical_authorized=False,board_access=False,
        boot_authorized=False,arm_authorized=False,attempt_reserved=False,xsdb_smoke_pass=False,
        native_replayed=False,loader_derived=False,expected_outputs_staged=False,timing_measured=False)
    try:
        rev=q.current_revision();q.write(receipt,"owner_revision.txt",(rev+"\n").encode())
        for name in INPUTS:
            v=(q.ROOT/name).read_bytes()
            if v!=q.git_bytes(rev,name):raise ValueError("uncommitted source "+name)
            q.write(receipt,"inputs/"+name,v)
        raw=archive.read_bytes();old=pilot_archive.read_bytes()
        values,inv=accepted_native(raw,rev)
        original,manifest_raw=accepted_pilot(old)
        q.write(receipt,"accepted_original_population_tfa_native.tar.gz",raw)
        q.write(receipt,"accepted_original_pilot_pack.tar.gz",old)
        aligned=loader.aligned_values(values,inv)
        result["native_replayed"]=True
        runner,rows,gate=loader.derive(original,manifest_raw,aligned)
        q.exact(runner,RUNNER_SHA,"independently derived population runner")
        q.write(receipt,"original_"+q.RUNNER,original)
        q.write(receipt,"original_pilot_manifest.json",manifest_raw)
        q.write(receipt,q.RUNNER,runner)
        q.write(receipt,"population_uart_gate.tcl",gate.encode("ascii"))
        q.syntax_check(runner,receipt)
        q.write(receipt,"candidate_bundle/"+q.BIT,aligned["nbo1_option_b.bit"])
        for name,key in loader.NAMES.items():q.write(receipt,"candidate_bundle/payloads/"+name,aligned[key])
        q.write(receipt,"bound_linux.dtb",values["application_candidate.dtb"])
        manifest=dict(profile="NBO1_TRACK_A_TIMED_POPULATION_OFFLINE_ONLY",owner_revision=rev,
            native_sha256=NATIVE_SHA,pilot_pack_sha256=PILOT_SHA,binding_sha256=BINDING_SHA,
            bitstream_sha256=q.sha(aligned["nbo1_option_b.bit"]),runner_sha256=q.sha(runner),
            original_runner_sha256=loader.PILOT_RUNNER_SHA,payloads=rows,
            debugger_staging_bytes=loader.DDR_BYTES,capture_bytes=loader.CAPTURE_BYTES,
            frames=1024,trace_cap=1,trace_mode=0,timing="LINUX_KTIME_GET_RAW_NS",
            uart_lines=1344,uart_limit=loader.UART_LIMIT,observation_timeout_ms=loader.WAIT_MS,
            dt_bound_bytes=46310,dt_bound_sha256=loader.DT_SHA,dt_transport_padding_bytes=2,
            contains_conditional_arm=True,expected_outputs_staged=False,
            physical_release=False,physical_authorized=False,boot_authorized=False,arm_authorized=False,timing_measured=False)
        q.put_json(receipt,"manifest.json",manifest)
        result.update(loader_derived=True,runner_sha256=q.sha(runner),debugger_staging_bytes=loader.DDR_BYTES,
            capture_bytes=loader.CAPTURE_BYTES,frames=1024,observation_timeout_ms=loader.WAIT_MS)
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
    p.add_argument("--native",type=Path,required=True)
    p.add_argument("--pilot",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();base=(Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    out=a.out.resolve(strict=True);archive=a.native.resolve(strict=True);old=a.pilot.resolve(strict=True)
    if (any(x.is_symlink() for x in (a.out,a.native,a.pilot)) or out.parent!=base or
        not out.name.startswith("m08_option_b_population_native_pack_") or not out.is_dir() or any(out.iterdir()) or
        archive.parent.parent!=base or archive.name!=native.ARCHIVE or not archive.is_file() or
        old.parent.parent!=base or old.name!=pilot.ARCHIVE or not old.is_file()):
        p.error("fresh M08 output, original population native and accepted pilot pack required")
    return build(out,archive,old)


if __name__=="__main__":raise SystemExit(main())
