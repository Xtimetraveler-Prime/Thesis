#!/usr/bin/env python3
"""Exact qualified Test2 profile; offline preflight before one cold run.

No synthesis, route, firmware build, new export, ARM or accelerator DDR.
The physical CLI remains closed until the original owner preflight is reviewed.
"""
import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile

import m08_m085_startup_physical_session as host

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "Neuromorphic_Accelerator/v1/"
PACK_REV = "73673cf48e5784e7e046de098d1ba0b2b4c40d2c"
PACK_BYTES = 3769959
PACK_SHA = "425630af5bc3a9c1b8dd3b24e37bcf4f15aac2875b15be3d67478a2320d83dcf"
MANIFEST_SHA = "a317ba811a94b5888e2249c3db3569cecb57d215babf6ea19b41d024d6f27793"
RUNNER_SHA = "446336035e9c63b9bfe37d5aac13d6b03b8af2ef85bde370e48084b763e90ac4"
DERIVED_SHA = "382256593242cacb91aad5620f2130764190514b21efb90b20a01e22269c1f2b"
STAGE_SHA = "c2d4c880ee8b39245be8be9abcfc7b878ab15e68b219018dc2199e4f6358aa4b"
BIT_SHA = "53c3a274f24d41c0ea613d7a8afd360fc160bb3c91aad36d05f081156b1c6478"
ELF_SHA = "3544b88faab866d60a255da16d2156107b3f9cf9d1c55eebbcf3ea534e646757"
PROFILE = "VOLATILE_JTAG_QUALIFIED_DIAGNOSTIC"
PASS = "OFFLINE_QUALIFIED_TEST2_PREFLIGHT_PASS"
BIT = "m085_deny_diagnostic.bit"
RUNNER = host.RUNNER
HOST = "scripts/m08_m085_startup_physical_session.py"
STAGE = "scripts/m08_m085_startup_stage_wait.tcl"
SELF = "scripts/m08_m085_qualified_physical_session.py"
REVIEW = "scripts/m08_m085_qualified_uart_review.py"
TEST = "tests/test_m08_m085_qualified_physical_session.py"
SOURCES = (SELF, HOST, STAGE, REVIEW, TEST)
# Set only in a later commit after independent review of the original owner
# smoke archive. No command-line override or unreviewed launch is possible.
REVIEWED_PREFLIGHT_SHA = "0ee685080bcef08d3c501e6566e98e6ea0f67a1698bfdab3c1f2a6c9b979d2de"
PAYLOAD_ADDRESSES = {"pmufw.elf":None, "fsbl.elf":None,
                     "bl31_load0.bin":0x1000, "bl31_load1.bin":0xe000,
                     "bl33_load0.bin":0x08000000, "linux_Image.bin":0x02000000,
                     "linux.dtb":0x06000000, "initramfs.cpio":0x06200000}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(root, name, data):
    dest = root / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as f:
        f.write(data)


def put_json(root, name, obj):
    write(root, name, (json.dumps(obj, indent=2)+"\n").encode())


def records(raw):
    """Safe, complete immutable ledger; never extract arbitrary tar paths."""
    found, seen = {}, set()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as ar:
        for m in ar:
            path = PurePosixPath(m.name)
            if (not path.parts or path.parts[0] != "receipt" or
                    path.as_posix() != m.name or ".." in path.parts or
                    m.name in seen or not (m.isfile() or m.isdir())):
                raise ValueError("unsafe or duplicate archive member: "+m.name)
            seen.add(m.name)
            if m.isfile():
                if len(path.parts) < 2:
                    raise ValueError("unexpected archive file")
                found[path.as_posix().removeprefix("receipt/")] = ar.extractfile(m).read()
    lines = found.pop("SHA256SUMS").decode("ascii").splitlines()
    ledger = {}
    for line in lines:
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match or match[2] in ledger:
            raise ValueError("invalid archive ledger")
        ledger[match[2]] = match[1]
    if set(ledger) != set(found) or any(sha(data) != ledger[name] for name,data in found.items()):
        raise ValueError("archive ledger mismatch")
    return found


def exact(data, digest, label, size=None):
    if sha(data) != digest or (size is not None and len(data) != size):
        raise ValueError("not accepted "+label)
    return data


def git_bytes(rev, name):
    return subprocess.check_output(["git","show",rev+":"+PREFIX+name], cwd=ROOT)


def current_revision():
    return subprocess.check_output(["git","rev-parse","HEAD"], cwd=ROOT, text=True).strip()


def expected_shared_host(old):
    # Exact three substitutions, no changes to UART, PTY, staging, or old
    # profile defaults. Verify against the archived historical source.
    text = old.decode("ascii")
    for a,z in (
        ("def run(bundle,session,uart):",
         "def run(bundle,session,uart,*,prepare_session=None,execution_bundle=None):\n"
         "    # Default is the historical exact startup profile. Only a separate\n"
         "    # explicitly bound profile may supply its own preparation and staging.\n"
         "    if prepare_session is None:prepare_session=prepare\n"
         "    if execution_bundle is None:execution_bundle=bundle"),
        ("        result.update(prepare(bundle,session))",
         "        result.update(prepare_session(bundle,session))"),
        ("env=dict(os.environ,BUNDLE=str(bundle),SESSION=str(session))",
         "env=dict(os.environ,BUNDLE=str(execution_bundle),SESSION=str(session))")):
        if text.count(a) != 1:
            raise ValueError("shared host anchor changed")
        text = text.replace(a,z,1)
    return text.encode("ascii")


def verify_sources(data, rev):
    inputs = {name.removeprefix("inputs/"):v for name,v in data.items() if name.startswith("inputs/")}
    if len(inputs) != 56:
        raise ValueError("qualified input count mismatch")
    for name,old in inputs.items():
        if old != git_bytes(PACK_REV,name):
            raise ValueError("pack source identity mismatch: "+name)
        expected = expected_shared_host(old) if name == HOST else old
        if expected != git_bytes(rev,name) or expected != (ROOT/name).read_bytes():
            raise ValueError("current source identity mismatch: "+name)
    for name in SOURCES:
        if (ROOT/name).read_bytes() != git_bytes(rev,name):
            raise ValueError("uncommitted launcher source: "+name)


def validate_pack(raw):
    exact(raw, PACK_SHA, "qualified pack archive", PACK_BYTES)
    data = records(raw)
    if len(data) != 88 or data["owner_revision.txt"].decode().strip() != PACK_REV:
        raise ValueError("wrong qualified pack ledger or revision")
    manifest = json.loads(exact(data["manifest.json"],MANIFEST_SHA,"manifest"))
    result = json.loads(data["result.json"])
    if (result["status"] != "OFFLINE_QUALIFIED_PROBE_PACK_PASS" or
            result["stage"] != "COMPLETE" or result["recovered_export"] is not True or
            result["bitstream_created"] is not True or result["payloads"] != 8):
        raise ValueError("incomplete qualified pack")
    for obj in (manifest,result):
        if (obj["profile"] != PROFILE or obj["bitstream_sha256"] != BIT_SHA or
                obj["bl31_sha256"] != ELF_SHA or obj["debugger_staging_bytes"] != 5423868 or
                any(obj.get(k) is not False for k in ("arm_enabled","physical_release","boot_authorized"))):
            raise ValueError("unexpected qualified identity or authorization")
    if manifest["owner_revision"] != PACK_REV or manifest["runner_sha256"] != RUNNER_SHA:
        raise ValueError("wrong runner or pack revision")
    exact(data[BIT],BIT_SHA,"bitstream",7797837)
    exact(data["bl31.elf"],ELF_SHA,"BL31",633496)
    exact(data[RUNNER],RUNNER_SHA,"runner")
    rows = manifest["payloads"]
    if len(rows) != 8 or {r["name"] for r in rows} != set(PAYLOAD_ADDRESSES):
        raise ValueError("wrong payload set")
    ranges = []
    for row in rows:
        name = row["name"]
        addr = PAYLOAD_ADDRESSES[name]
        if row.get("address") != addr:
            raise ValueError("wrong payload address")
        exact(data["payloads/"+name],row["sha256"],name,row["bytes"])
        if addr is not None:
            ranges.append((addr,addr+row["bytes"]))
    ranges.sort()
    if any(a[1] > b[0] for a,b in zip(ranges,ranges[1:])):
        raise ValueError("overlapping staged payloads")
    if sum(z-a for a,z in ranges) != 5423868:
        raise ValueError("wrong debugger staging size")
    return data


def derive(raw, stage):
    exact(raw,RUNNER_SHA,"qualified runner")
    exact(stage,STAGE_SHA,"stage helper")
    text = raw.decode("ascii")
    anchor = "proc m085_run {} {"
    if text.count(anchor) != 1 or text.count(host.OLD_WAIT) != 1:
        raise ValueError("qualified stage anchors changed")
    derived = text.replace(anchor,stage.decode("ascii")+"\n"+anchor,1).replace(
        host.OLD_WAIT,"    m085_wait_stage $s $uart $launch 60000",1).encode("ascii")
    return exact(derived,DERIVED_SHA,"derived qualified runner")


def syntax_check(derived, session):
    # Execute only the procedure definitions, never m085_run or its caller.
    suffix = b"if {[catch {m085_run} reason options]} {"
    if derived.count(suffix) != 1:
        raise ValueError("runner invocation anchor mismatch")
    definitions = derived.split(suffix)[0]
    path = session/"definitions_only.tcl"
    write(session,path.name,definitions+b'\nputs "M085_QUALIFIED_TCL_SYNTAX_PASS"\n')
    proc = subprocess.run(["tclsh",str(path)],capture_output=True,timeout=10)
    write(session,"tcl_syntax_stdout.txt",proc.stdout)
    write(session,"tcl_syntax_stderr.txt",proc.stderr)
    if proc.returncode != 0 or proc.stdout.splitlines() != [b"M085_QUALIFIED_TCL_SYNTAX_PASS"] or proc.stderr:
        raise ValueError("offline Tcl syntax check failed")


def prepare(archive, session, *, stage_payloads=False):
    data = validate_pack(archive.read_bytes())
    rev = current_revision()
    verify_sources(data,rev)
    stage = (ROOT/STAGE).read_bytes()
    derived = derive(data[RUNNER],stage)
    for name in SOURCES:
        write(session,"inputs/"+name,(ROOT/name).read_bytes())
    write(session,"owner_revision.txt",(rev+"\n").encode())
    for name,raw in (("original_"+RUNNER,data[RUNNER]),(RUNNER,derived),
                     ("manifest.json",data["manifest.json"])):
        write(session,name,raw)
    syntax_check(derived,session)
    if stage_payloads:
        # The launch uses only a private copy of bytes from the pinned
        # archive, never unverified loose files from the owner's directory.
        for name in (BIT,*("payloads/"+n for n in PAYLOAD_ADDRESSES)):
            write(session,"verified_bundle/"+name,data[name])
    return {"profile":PROFILE,"owner_revision":rev,"pack_sha256":PACK_SHA,
            "manifest_sha256":MANIFEST_SHA,"original_runner_sha256":RUNNER_SHA,
            "runner_sha256":DERIVED_SHA,"stage_source_sha256":STAGE_SHA,
            "bitstream_sha256":BIT_SHA,"bl31_sha256":ELF_SHA,
            "debugger_staging_bytes":5423868,"pack_sources":56,"pack_ledger":88}


def seal(out, filename):
    receipt = out/"receipt"
    rows = []
    for path in sorted(receipt.rglob("*")):
        if path.is_symlink():
            raise ValueError("unexpected symlink in evidence")
        if path.is_file():
            rows.append(sha(path.read_bytes())+"  "+path.relative_to(receipt).as_posix())
    write(receipt,"SHA256SUMS",("\n".join(rows)+"\n").encode())
    with tarfile.open(out/filename,"x:gz") as ar:
        ar.add(receipt,arcname="receipt")


def preflight(archive,out):
    session = out/"receipt"
    session.mkdir()
    result = {"status":"INCOMPLETE","arm_enabled":False,"physical_release":False,
              "boot_authorized":False,"board_access":False,"xsdb_smoke_pass":False}
    try:
        result.update(prepare(archive,session))
        # Same proven private PTY helper. The only Tcl in this XSDB
        # smoke is puts/flush/exit; no connect or targets, no UART open.
        result["xsdb_path"] = str(Path(shutil.which("xsdb") or "missing").resolve())
        with (session/"xsdb_smoke.log").open("x") as log, contextlib.redirect_stdout(log):
            if host.check_xsdb() != 0:
                raise ValueError("offline XSDB smoke failed")
        result["xsdb_smoke_pass"] = True
        result["status"] = PASS
    except (Exception,KeyboardInterrupt) as exc:
        result["error"] = str(exc) or type(exc).__name__
    finally:
        put_json(session,"result.json",result)
        seal(out,"original_qualified_test2_preflight.tar.gz")
    print(json.dumps(result,indent=2))
    print(out/"original_qualified_test2_preflight.tar.gz")
    return 0 if result["status"] == PASS else 1


def verify_preflight(path):
    # A reviewed, exact successful receipt is required even with the
    # operator approval flag. This gate is deliberately closed initially.
    if REVIEWED_PREFLIGHT_SHA is None:
        raise ValueError("owner preflight has not been independently reviewed; no physical run")
    raw = exact(path.read_bytes(),REVIEWED_PREFLIGHT_SHA,"reviewed preflight archive")
    data = records(raw)
    result = json.loads(data["result.json"])
    if (result.get("status") != PASS or result.get("xsdb_smoke_pass") is not True or
            result.get("pack_sha256") != PACK_SHA or result.get("runner_sha256") != DERIVED_SHA or
            result.get("manifest_sha256") != MANIFEST_SHA or
            any(result.get(k) is not False for k in ("arm_enabled","physical_release","boot_authorized","board_access"))):
        raise ValueError("reviewed preflight result mismatch")
    for name in (HOST,STAGE,REVIEW):
        if data["inputs/"+name] != (ROOT/name).read_bytes():
            raise ValueError("reviewed host source changed")
    if data[RUNNER] != derive(data["original_"+RUNNER],(ROOT/STAGE).read_bytes()):
        raise ValueError("reviewed derived runner mismatch")
    if str(Path(shutil.which("xsdb") or "missing").resolve()) != result["xsdb_path"]:
        raise ValueError("XSDB path changed since offline smoke")
    return raw


def physical(archive,out,uart,preflight_path):
    # Verify the preflight before touching UART, creating the session or
    # starting the vendor process. No automatic retry, even on failure.
    prior = verify_preflight(preflight_path)
    session = out/"receipt"
    session.mkdir()
    def prepare_physical(path,root):
        info = prepare(path,root,stage_payloads=True)
        write(root,"reviewed_preflight.tar.gz",prior)
        return info
    try:
        return host.run(archive,session,uart,prepare_session=prepare_physical,
                        execution_bundle=session/"verified_bundle")
    finally:
        seal(out,"original_qualified_test2_physical.tar.gz")
        print(out/"original_qualified_test2_physical.tar.gz")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--prepare-only",action="store_true")
    modes.add_argument("--run-test2",action="store_true")
    ap.add_argument("--archive",required=True,type=Path)
    ap.add_argument("--out",required=True,type=Path)
    ap.add_argument("--preflight",type=Path)
    ap.add_argument("--uart",type=Path)
    ap.add_argument("--approve-cold-test2",action="store_true")
    a = ap.parse_args()
    base = (Path.home()/"Thesis_Evidence/M08").resolve(strict=True)
    archive,out = a.archive.resolve(strict=True),a.out.resolve(strict=True)
    if (archive.parent.parent != base or archive.name != "original_qualified_probe_pack.tar.gz" or
            out.parent != base or not out.is_dir() or any(out.iterdir())):
        ap.error("use the exact pack and a fresh evidence directory under M08")
    if a.prepare_only:
        if (a.preflight or a.uart or a.approve_cold_test2 or
                not out.name.startswith("m08_m085_qualified_test2_preflight_")):
            ap.error("offline preflight only; no UART/physical arguments")
        return preflight(archive,out)
    if (not a.preflight or not a.uart or not a.approve_cold_test2 or
            not out.name.startswith("m08_m085_qualified_test2_physical_")):
        ap.error("reviewed preflight, UART and explicit cold operator approval required")
    try:
        return physical(archive,out,a.uart,a.preflight.resolve(strict=True))
    except (Exception,KeyboardInterrupt) as exc:
        print("Physical gate refused:",exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
