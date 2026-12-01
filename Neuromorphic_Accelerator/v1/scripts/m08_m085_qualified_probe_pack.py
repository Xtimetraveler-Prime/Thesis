#!/usr/bin/env python3
"""Exact accepted corrected route -> offline qualified commissioning pack.
No board access, synthesis, routing, firmware compilation or physical release.
"""
import argparse
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import subprocess
import tarfile

from m08_m085_boot_integration_review import ROOT, sha
from m08_m085_boot_firmware_review import write
from m08_m085_volatile_fsbl_review import snapshot_inputs
from m08_m085_volatile_boot_pack import load_segments
from m08_m085_diagnostic_export import EXPECTED, parse_bit
from m08_m085_csr_probe_pack import exact
from m08_m085_native_route_review import INPUTS as ROUTE_INPUTS
import m08_m085_build_tfa_review as tfa

OWNER_REV = "21e37d0cd8a3fb8d49a32f6878c110352eac8f5d"
PROFILE = "VOLATILE_JTAG_QUALIFIED_DIAGNOSTIC"
PASS = "OFFLINE_QUALIFIED_PROBE_PACK_PASS"
ROUTE = ("m08_m085_native_route_review_VQKofVAo/original_native_route_review.tar.gz",
         "2bd9aeb3c7e75e95237007921752054fae56ff390529ab197d7605da2bae0416", 582435)
TFA = ("m08_m085_tfa_review_VabABVHs/original_tfa_build_receipt.tar.gz",
       "af8809d539a78605904a10aff9555d71f047bc3d7ce3bd225de08d67fad12101", 308103)
PRIOR = ("m08_m085_startup_probe_pack_GNkJZFFH/original_startup_probe_pack.tar.gz",
         "5cd3c6cf92b5fbf66ef908f26ad4f5fdc70e06387d606a1fbb23a73a206328c2", None)
# The one independently reviewed owner export; never substitute a new export.
RECOVERY = ("m08_m085_qualified_probe_pack_oE4txwoz/original_qualified_probe_pack.tar.gz",
            "72ab786d2ad047422c94077baf4706b136af16d179eb8e53e5958e170ee8b01e", 642944)
RECOVERY_REV = "9bcac3f29119815caddab4d3f5c6fc43039b6258"
RECOVERY_BIT_SHA = "53c3a274f24d41c0ea613d7a8afd360fc160bb3c91aad36d05f081156b1c6478"
RECOVERY_BIT_BYTES = 7797837
RECOVERY_CHANGED = frozenset(("scripts/m08_m085_qualified_probe_pack.py",
                              "tests/test_m08_m085_qualified_probe_pack.py"))
DCP_REL = "project/m085_native_route.runs/impl_1/m085_native_route_wrapper_routed.dcp"
DCP_BYTES = 8767630
DCP_SHA = "7ab3b30ce015aec820f4f3fd4f81eb1ab3a45ec6f03ff63984c107f62fcf26d7"
PS = {"psu_init.c": (727380, "81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a"),
      "psu_init.h": (1381546, "f4f546b1c971a06443518c0d131524f1ddc528b42b6a1ac94eaa5793ccb3a281"),
      "psu_init.tcl": (708450, "71935b6863ab26358a56fe98d54591e43c00d723ba7fc0906f49ca15b99a54dd")}
OLD_MANIFEST = "c05a43cba3c6aa60bc15e94f85fd404c52f395e32a61bb00c0044ac1f2be2c61"
OLD_RUNNER = "254fd3330ab842f0dfc575348471e1eb9ec5db2548298a760125087c91b2b304"
OLD_BIT = "9ef5fcd38a3f467c1876bc8e05b48f4b70be0f75e3fe8136a49f88f4de328dd5"
OLDER_BIT = "74305e6965a49ecfa35b133144290eca570f06ff20d8b5be5a0208f2b22d00d1"
OLD_ELF = "92860c34cea18ab68a8a564f57f842ccf86058baf14781adb5e7212dad490160"
ELF_SHA = "3544b88faab866d60a255da16d2156107b3f9cf9d1c55eebbcf3ea534e646757"
LOADS = ((0x1000, 53248, 5, 53248, "dd0e999c70a12f67d13b74a4336c6e1a99fbdb7328f12f316dfa5f0823c40874"),
         (0xe000, 77824, 6, 13595, "a1e2a45671823b5e41ae35f9e6d756ecd1058c6d47cdeb921693717c095636ec"))
OLD_LAYOUT = ((0x1000, 49152, 5), (0xd000, 77824, 6))
DDR_BYTES = 5423868
BIT = "m085_deny_diagnostic.bit"
RUNNER = "m085_physical_csr_probe.tcl"
TCL = "scripts/m08_m085_export_diagnostic_bitstream.tcl"
GATE = "scripts/m08_m085_qualified_uart_gate.tcl"
ACTIVE = "scripts/m08_m085_active_console_route.tcl"
ROUTE_SOURCES = tuple(x for x in ROUTE_INPUTS if x != "scripts/m08_m085_native_pspl_route.tcl") + (ACTIVE,)
UNCHANGED = {k: v for k, v in EXPECTED.items() if not k.startswith("bl31_")}
UNCHANGED["linux.dtb"] = (0x06000000, 46472, "30f10b361fc5c5dba435fdeccad55e62f41cead38ea6ce2ce4c1fbfe97280fc3")
INPUTS = tuple(sorted(set(ROUTE_SOURCES + tuple(tfa.INPUTS) + (
    "scripts/m08_m085_qualified_probe_pack.py", TCL, GATE,
    "scripts/m08_m085_qualified_uart_review.py", "scripts/m08_m085_startup_uart_review.py",
    "scripts/m08_m085_deny_uart_review.py", "scripts/m08_m085_startup_physical_session.py",
    "scripts/m08_m085_startup_stage_wait.tcl", "scripts/m08_m085_boot_integration_review.py",
    "scripts/m08_m085_boot_firmware_review.py", "scripts/m08_m085_boot_firmware_patch.py",
    "scripts/m08_m085_volatile_fsbl_review.py", "scripts/m08_m085_volatile_fsbl_patch.py",
    "scripts/m08_m085_volatile_boot_pack.py", "scripts/m08_m085_diagnostic_export.py",
    "scripts/m08_m085_csr_probe_pack.py", "scripts/m08_m085_protected_dtb_review.py",
    "tests/test_m08_m085_qualified_probe_pack.py"))))


def check(data, size, digest, label):
    if (size is not None and len(data) != size) or sha(data) != digest:
        raise ValueError("identity mismatch: " + label)


def archive(base, spec):
    rel, digest, size = spec
    path = base / rel
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError("unsafe or missing original archive: " + rel)
    raw = path.read_bytes()
    check(raw, size, digest, rel)
    # Parse the same immutable bytes that were checked; no extraction and
    # no second open of the archive after the digest check.
    records, seen = {}, set()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as ar:
        for member in ar:
            name = member.name
            posix = PurePosixPath(name)
            if (posix.is_absolute() or ".." in posix.parts or not posix.parts or
                posix.parts[0] != "receipt" or posix.as_posix() != name or
                name in seen or not (member.isfile() or member.isdir())):
                raise ValueError("unsafe or duplicate archive member: " + name)
            seen.add(name)
            if member.isfile():
                records[name] = ar.extractfile(member).read()
    ledger = records.pop("receipt/SHA256SUMS")
    expected = {}
    for line in ledger.decode("ascii").splitlines():
        digest, name = line.split("  ", 1)
        key = "receipt/" + name
        if key in expected or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("malformed archive ledger")
        expected[key] = digest
    if expected != {name: sha(data) for name, data in records.items()}:
        raise ValueError("archive ledger mismatch")
    return path, records


def git_bytes(rev, name):
    return subprocess.check_output(["git", "show", rev + ":Neuromorphic_Accelerator/v1/" + name], cwd=ROOT)


def verify_sources(records, names, rev, count):
    if len(names) != count or len(set(names)) != count:
        raise ValueError("native input contract changed")
    if records["receipt/owner_revision.txt"].decode().strip() != OWNER_REV:
        raise ValueError("native owner revision changed")
    actual = {k[len("receipt/inputs/"):] for k in records if k.startswith("receipt/inputs/")}
    if actual != set(names):
        raise ValueError("native input set mismatch")
    for name in names:
        data = records["receipt/inputs/" + name]
        if data != git_bytes(OWNER_REV, name) or data != git_bytes(rev, name) or data != (ROOT/name).read_bytes():
            raise ValueError("native source mismatch: " + name)


def one_member(records, name):
    matches = [v for k, v in records.items() if k.rsplit("/", 1)[-1] == name]
    if len(matches) != 1:
        raise ValueError("expected one native member: " + name)
    return matches[0]


def deny_flags(m, *keys):
    if any(m.get(k) is not False for k in keys):
        raise ValueError("authorization flags missing or enabled")


STARTUP_NETS = (
    frozenset(("accel/startup_qualify", "reset_observer/startup_qualify")),
    frozenset(("reset_observer/startup_ready", "accel/startup_ready")),
    frozenset(("reset_observer/operational_resetn", "accel/operational_ok")),
    frozenset(("ps/pl_resetn0", "reset_observer/ps_resetn")),
    frozenset(("fabric_por/aresetn", "accel/retention_resetn", "reset_observer/retention_resetn")),
)
PIN_WORD = re.compile(r"\[get_bd_pins(?:\s+-quiet)?\s+(\{[^{}]*\}|\"[^\"\\]*\"|[^\[\]{}\s\"]+)\s*\]")
NET_NAME = re.compile(r"^\s*-net\s+(?:\{[^{}]+\}|\"[^\"\\]+\"|[^\s\[\]{}\"]+)\s*")


def realized_startup_nets(bd):
    """Read generated BD Tcl statically, without evaluating any command.

    Vivado can split a connect_bd_net command across continued physical
    lines. Match complete literal pin arguments, not net names or arbitrary
    mentions. All five startup/retention nets must be disjoint and exact.
    """
    logical = re.sub(r"\\\r?\n[ \t]*", " ", bd)
    if len(re.findall(r"CONFIG\.EXPLICIT_STARTUP_QUALIFY\s+\{1\}", logical)) != 2:
        raise ValueError("realized qualification parameters missing")
    required = set().union(*STARTUP_NETS)
    observed = []
    for line in logical.splitlines():
        command = re.match(r"^\s*connect_bd_net\s+(.+)$", line)
        if not command:
            continue
        args = command[1]
        pins = []
        # A generated net may carry an explicit net name and each pin may
        # be slash-prefixed, braced, quoted or supplied as a literal list.
        # The net name is never counted as an endpoint.
        args = NET_NAME.sub("", args, count=1)
        for match in PIN_WORD.finditer(args):
            word = match[1]
            if word.startswith(("{", '"')):
                word = word[1:-1]
            pins.extend(pin.removeprefix("/") for pin in word.split())
        if not required.intersection(pins):
            continue
        # Do not infer a complete connection from a partially parsed
        # relevant command or from an extra port/dynamic expression.
        if PIN_WORD.sub("", args).strip():
            raise ValueError("unsupported realized startup net syntax: " + line.strip())
        if len(pins) != len(set(pins)):
            raise ValueError("duplicate realized startup endpoint")
        observed.append(frozenset(pins))
    for net in STARTUP_NETS:
        matches = [other for other in observed if other.intersection(net)]
        if matches != [net]:
            raise ValueError("realized startup binding absent or nonexclusive: " +
                             ", ".join(sorted(net)))
    return [sorted(net) for net in STARTUP_NETS]


def route_checkpoint(base, rev, receipt):
    path, records = archive(base, ROUTE)
    if len(records) != 90:
        raise ValueError("route ledger count mismatch")
    verify_sources(records, ROUTE_SOURCES, rev, 24)
    r = json.loads(records["receipt/result.json"])
    deny_flags(r, "physical_release", "arm_authorized", "bitstream_created")
    if r.get("status") != "DIRECT_ROUTE_DIAGNOSTIC_COMPLETE" or r.get("profile") != "CONSOLE_FIXED_FAN" or r.get("route_observed") is not True:
        raise ValueError("wrong route result/profile")
    if json.loads(records["receipt/routed_checkpoints.json"]) != [
            {"path": DCP_REL, "bytes": DCP_BYTES, "sha256": DCP_SHA}]:
        raise ValueError("route checkpoint ledger mismatch")
    for name, (size, digest) in PS.items():
        check(one_member(records, name), size, digest, name)
    # Retain exact native evidence before parsing, including on a parser
    # failure; the input archive was already pinned and ledger verified.
    bd = one_member(records, "realized_bd.tcl")
    write(receipt, "native_route_realized_bd.tcl", bd)
    write(receipt, "native_route_result.json", records["receipt/result.json"])
    bindings = realized_startup_nets(bd.decode("ascii"))
    write(receipt, "native_route_startup_nets.json", (json.dumps(bindings, indent=2)+"\n").encode())
    dcp = path.parent / DCP_REL
    if dcp.resolve(strict=True) != dcp or not dcp.is_file():
        raise ValueError("unsafe or missing retained DCP")
    check(dcp.read_bytes(), DCP_BYTES, DCP_SHA, "retained DCP")
    return dcp


def validated_loads(elf):
    check(elf, 633496, ELF_SHA, "qualified BL31 ELF")
    segments = load_segments(elf, 0x1000, 0x1000, 0x200000)
    if len(segments) != len(LOADS):
        raise ValueError("wrong qualified LOAD count")
    ph = struct.unpack_from("<Q", elf, 32)[0]
    count = struct.unpack_from("<H", elf, 56)[0]
    headers = sorted((row[4], row[2], row[5], row[6], row[1])
                     for row in (struct.unpack_from("<II6Q", elf, ph+i*56) for i in range(count))
                     if row[0] == 1)
    if headers != [(a, a, fs, size, flags) for a, size, flags, fs, _ in LOADS]:
        raise ValueError("qualified file/memory LOAD boundary mismatch")
    for (a, data, f), (addr, size, flags, fs, digest) in zip(segments, LOADS):
        if (a, f) != (addr, flags) or any(data[fs:]):
            raise ValueError("qualified LOAD address/flags/zero-fill mismatch")
        check(data, size, digest, "qualified LOAD")
    return segments


def new_bl31(base, rev):
    _, records = archive(base, TFA)
    if len(records) != 42:
        raise ValueError("TF-A ledger count mismatch")
    verify_sources(records, tfa.INPUTS, rev, 14)
    r = json.loads(records["receipt/result.json"])
    deny_flags(r, "arm_enabled", "physical_release")
    if r.get("status") != "BUILD_ONLY_PASS" or r.get("profile") != "VOLATILE_JTAG_STARTUP_QUALIFY" or not records["receipt/build.txt"].endswith(b"exit=0\n"):
        raise ValueError("wrong TF-A result/profile")
    for name, digest in dict(tfa.PINS, **{"plat/xilinx/zynqmp/include/platform_def.h":
                                        "bf6ed58bba5115b3e9544bba90314276c7f6034f"}).items():
        if tfa.blob(records["receipt/upstream/" + name]) != digest:
            raise ValueError("upstream source mismatch: " + name)
    expected = (b"#define M085_CSR_PROBE 1\n#define M085_STARTUP_QUALIFY 1\n" +
                records["receipt/inputs/firmware/tfa2025_2/m085_csr_probe_svc.c"])
    if records["receipt/probe_custom_svc.c"] != expected:
        raise ValueError("qualified generated service mismatch")
    elf = records["receipt/bl31.elf"]
    segments = validated_loads(elf)
    for token in (b"M085_STARTUP_QUALIFY BEGIN", b"M085_STARTUP_QUALIFY WRITE",
                  b"M085_STARTUP_QUALIFY PASS", b"M085_CSR_PROBE %s PASS", b"EL3_BOOT", b"LINUX_CLAIM"):
        if token not in elf:
            raise ValueError("qualified linked marker absent")
    return elf, segments


def prior_payloads(records):
    manifest = records["receipt/manifest.json"]
    check(manifest, None, OLD_MANIFEST, "historical manifest")
    m, r = json.loads(manifest), json.loads(records["receipt/result.json"])
    deny_flags(m, "arm_enabled", "physical_release", "boot_authorized")
    deny_flags(r, "arm_enabled", "physical_release", "boot_authorized")
    if (m.get("profile") != "VOLATILE_JTAG_STARTUP_DIAGNOSTIC" or
        r.get("status") != "OFFLINE_STARTUP_PROBE_PACK_PASS" or
        m.get("bitstream_sha256") != OLD_BIT or m.get("runner_sha256") != OLD_RUNNER or
        r.get("bitstream_created") is not True or r.get("payloads") != 8 or
        r.get("bitstream_sha256") != OLD_BIT or r.get("bl31_sha256") != OLD_ELF):
        raise ValueError("wrong historical pack profile")
    bit = records["receipt/" + BIT]
    check(bit, m["bitstream_bytes"], OLD_BIT, "historical bit")
    if parse_bit(bit) != m["bitstream_header"]:
        raise ValueError("historical bit header mismatch")
    check(records["receipt/" + RUNNER], None, OLD_RUNNER, "historical runner")
    elf = records["receipt/bl31.elf"]
    check(elf, None, OLD_ELF, "historical ELF")
    segments = load_segments(elf, 0x1000, 0x1000, 0x200000)
    if tuple((a, len(d), f) for a, d, f in segments) != OLD_LAYOUT:
        raise ValueError("historical LOAD layout mismatch")
    expected = dict(UNCHANGED)
    for i, (a, d, _) in enumerate(segments):
        expected["bl31_load%d.bin" % i] = (a, len(d), sha(d))
    rows = m["payloads"]
    if len(rows) != 8 or {x["name"] for x in rows} != set(expected):
        raise ValueError("historical payload set mismatch")
    payloads, addresses = {}, {}
    for row in rows:
        name = row["name"]
        addr, size, digest = expected[name]
        data = records["receipt/payloads/" + name]
        check(data, size, digest, name)
        if (row.get("address"), row["bytes"], row["sha256"]) != (addr, size, digest):
            raise ValueError("historical payload manifest mismatch: " + name)
        payloads[name], addresses[name] = data, addr
    if {k for k in records if k.startswith("receipt/payloads/")} != {
            "receipt/payloads/" + name for name in expected}:
        raise ValueError("extra historical payload")
    return payloads, addresses, len(bit)


def export_tcl(source):
    return exact(source, "{# of routable nets} 19583 {# of fully routed nets} 19583",
                 "{# of routable nets} 19626 {# of fully routed nets} 19626")


def export_bit(out, receipt, dcp):
    copy = out / "accepted_routed.dcp"
    check(dcp.read_bytes(), DCP_BYTES, DCP_SHA, "original DCP before export")
    shutil.copyfile(dcp, copy)
    check(copy.read_bytes(), DCP_BYTES, DCP_SHA, "copied DCP before export")
    identities = {label: {"bytes": q.stat().st_size, "sha256": sha(q.read_bytes())}
                  for label, q in (("original_before", dcp), ("copy_before", copy))}
    write(receipt, "checkpoint_before.json", (json.dumps(identities, indent=2)+"\n").encode())
    write(receipt, "qualified_export.tcl", export_tcl((receipt/"inputs"/TCL).read_text()).encode())
    vivado = shutil.which("vivado")
    if not vivado:
        raise ValueError("source Vivado 2025.2 settings")
    cmd = [vivado, "-mode", "batch", "-source", str(receipt/"qualified_export.tcl"),
           "-log", str(out/"vivado.log"), "-journal", str(out/"vivado.jou"),
           "-tclargs", str(copy), str(receipt)]
    with (receipt/"vivado_stdout.txt").open("xb") as log:
        log.write((json.dumps(cmd)+"\n").encode())
        log.flush()
        try:
            rc = subprocess.run(cmd, cwd=out, stdout=log, stderr=subprocess.STDOUT, check=False).returncode
            log.write(("exit=%d\n" % rc).encode())
        finally:
            identities = {label: {"bytes": p.stat().st_size, "sha256": sha(p.read_bytes())}
                          for label, p in (("original_after", dcp), ("copy_after", copy))}
            write(receipt, "checkpoint_after.json", (json.dumps(identities, indent=2)+"\n").encode())
            for p in (copy, dcp):
                check(p.read_bytes(), DCP_BYTES, DCP_SHA, "DCP after export")
    if rc:
        raise ValueError("native export incomplete")
    return verify_export(receipt)


EXPORT_MARKER = "M085_OFFLINE_DIAGNOSTIC_BITSTREAM_EXPORTED"
EXPORT_FILES = ("checkpoint_before.json", "checkpoint_after.json", "qualified_export.tcl",
                "export_checks.txt", "export_drc.rpt", "export_methodology.rpt",
                "export_route_status.rpt", "export_timing.rpt", "export_io.rpt",
                "vivado_stdout.txt", "vivado.log", "vivado.jou", BIT)


def verify_export_stdout(text):
    # Vivado echoes '# puts "MARKER"' before emitting the actual marker.
    # The subprocess exit record is appended by our Python host, not Tcl.
    lines = text.splitlines()
    exits = [line for line in lines if line.startswith("exit=")]
    if (lines.count(EXPORT_MARKER) != 1 or exits != ["exit=0"] or
            not lines or lines[-1] != "exit=0" or
            lines.index(EXPORT_MARKER) >= len(lines)-1):
        raise ValueError("native export incomplete")


def verify_export(receipt):
    verify_export_stdout((receipt/"vivado_stdout.txt").read_text(errors="strict"))
    identity = {"bytes": DCP_BYTES, "sha256": DCP_SHA}
    for when in ("before", "after"):
        expected = {label+"_"+when: identity for label in ("original", "copy")}
        if json.loads((receipt/("checkpoint_"+when+".json")).read_bytes()) != expected:
            raise ValueError("checkpoint identity changed during export")
    if (receipt/"qualified_export.tcl").read_bytes() != export_tcl((receipt/"inputs"/TCL).read_text()).encode():
        raise ValueError("export source changed")
    checks = dict(x.split("=", 1) for x in (receipt/"export_checks.txt").read_text().splitlines())
    if (checks.get("fan") != "GND_OBUF_A12" or checks.get("physical_release") != "NO" or
        checks.get("arm_enabled") != "NO" or checks.get("part", "").lower() != "xck26-sfvc784-2lv-c" or
        float(checks["pl0_period_ns"]) != 10 or
        any(not math.isfinite(float(checks[k])) or float(checks[k]) < 0 for k in ("max_slack_ns", "min_slack_ns"))):
        raise ValueError("export part/clock/timing/fan mismatch")
    for name in ("export_drc.rpt", "export_methodology.rpt"):
        if not re.search(r"Checks found:\s*0\s*$", (receipt/name).read_text(), re.M):
            raise ValueError("unclean native report")
    route = (receipt/"export_route_status.rpt").read_text()
    for label, value in (("# of routable nets", 19626), ("# of fully routed nets", 19626), ("# of nets with routing errors", 0)):
        if not re.search(re.escape(label) + r"\.*\s*:\s*" + str(value) + r"\s*:", route):
            raise ValueError("export route mismatch: " + label)
    bit = (receipt/BIT).read_bytes()
    parse_bit(bit)
    if sha(bit) in (OLD_BIT, OLDER_BIT):
        raise ValueError("historical bit refused")
    return bit


def recover_export(base, receipt, rev):
    """Recover ONLY the exact reviewed archive. No Vivado invocation.

    All current route/BL31/prior-pack checks have already run. Compare their
    regenerated evidence, the old source snapshots and the native export
    receipt before reusing bytes, then preserve the original archive itself.
    """
    path, records = archive(base, RECOVERY)
    result = json.loads(records["receipt/result.json"])
    expected = {"status": "INCOMPLETE", "profile": PROFILE,
                "arm_enabled": False, "physical_release": False,
                "boot_authorized": False, "bitstream_created": True,
                "stage": "OFFLINE_EXPORT", "error": "native export incomplete"}
    if result != expected or len(records) != 76:
        raise ValueError("wrong reviewed recovery stage or receipt")
    if records["receipt/owner_revision.txt"].decode().strip() != RECOVERY_REV:
        raise ValueError("wrong reviewed export revision")
    actual = {k[len("receipt/inputs/"):] for k in records if k.startswith("receipt/inputs/")}
    if actual != set(INPUTS) or len(actual) != 56:
        raise ValueError("reviewed export input set mismatch")
    for name in INPUTS:
        old = records["receipt/inputs/"+name]
        current = (receipt/"inputs"/name).read_bytes()
        if old != git_bytes(RECOVERY_REV, name) or current != git_bytes(rev, name):
            raise ValueError("reviewed export source identity mismatch: "+name)
        if name not in RECOVERY_CHANGED and old != current:
            raise ValueError("reviewed export native source changed: "+name)
    for name in ("native_route_realized_bd.tcl", "native_route_result.json",
                 "native_route_startup_nets.json", "original_"+RUNNER, "prior_manifest.json"):
        if records["receipt/"+name] != (receipt/name).read_bytes():
            raise ValueError("reviewed export evidence changed: "+name)
    # Preserve the reviewed original archive as a single nested evidence
    # file. Recheck these bytes to prevent a second-read substitution.
    original = path.read_bytes()
    check(original, RECOVERY[2], RECOVERY[1], "reviewed original export archive")
    write(receipt, "reviewed_original_export.tar.gz", original)
    bit = records["receipt/"+BIT]
    check(bit, RECOVERY_BIT_BYTES, RECOVERY_BIT_SHA, "reviewed bitstream")
    native = records["receipt/vivado.log"].decode("ascii")
    if (native.splitlines().count(EXPORT_MARKER) != 1 or
            "Bitgen Completed Successfully." not in native or
            "write_bitstream completed successfully" not in native):
        raise ValueError("reviewed native log incomplete")
    for name in EXPORT_FILES:
        write(receipt, name, records["receipt/"+name])
    verified = verify_export(receipt)
    check(verified, RECOVERY_BIT_BYTES, RECOVERY_BIT_SHA, "verified recovered bitstream")
    return verified


def update_runner(raw, old, old_addresses, old_bit_bytes, new, addresses, bit, gate):
    check(raw, None, OLD_RUNNER, "original runner")
    if sha(bit) in (OLD_BIT, OLDER_BIT):
        raise ValueError("historical bit refused")
    source = raw.decode("ascii")
    source = exact(source, "m085_check_file $bit %d %s" % (old_bit_bytes, OLD_BIT),
                   "m085_check_file $bit %d %s" % (len(bit), sha(bit)))
    for name in ("bl31_load0.bin", "bl31_load1.bin"):
        source = exact(source, "%s %d %s" % (name, len(old[name]), sha(old[name])),
                       "%s %d %s" % (name, len(new[name]), sha(new[name])))
        source = exact(source, "%s 0x%08x" % (name, old_addresses[name]),
                       "%s 0x%08x" % (name, addresses[name]))
    if re.search(r"(?i)\b0x0*d000\b", source):
        raise ValueError("stale BL31 LOAD1 address in derived runner")
    if any(sha(old[name]) != sha(new[name]) and sha(old[name]) in source
           for name in ("bl31_load0.bin", "bl31_load1.bin")):
        raise ValueError("stale BL31 payload identity in derived runner")
    if "5419772" in source:
        source = exact(source, "5419772", str(DDR_BYTES))
    # Accept only the exact pinned original; preserve every existing failure
    # alternative, adding the new explicit failure marker once.
    anchor = "M085_CSR_PROBE [A-Z0-9_]+ FAILED"
    source = exact(source, anchor, anchor + "|M085_STARTUP_QUALIFY FAILED")
    anchor = "            foreach marker {{M085_CSR_PROBE EL3_BOOT PASS"
    source = exact(source, anchor, "            m085_qualified_accept $text\n" + anchor)
    anchor = "proc m085_run {} {"
    source = exact(source, anchor, gate.rstrip() + "\n\n" + anchor)
    return source.encode("ascii")


def payload_rows(payloads, addresses):
    expected = dict(UNCHANGED)
    expected.update({"bl31_load%d.bin" % i: (a, n, h) for i, (a, n, _, _, h) in enumerate(LOADS)})
    if set(payloads) != set(expected) or set(addresses) != set(expected):
        raise ValueError("qualified payload set mismatch")
    rows = []
    ranges = []
    for name, (addr, n, digest) in expected.items():
        if addresses[name] != addr:
            raise ValueError("qualified address mismatch: " + name)
        check(payloads[name], n, digest, name)
        row = {"name": name, "bytes": n, "sha256": digest}
        if addr is not None:
            row["address"] = addr
            ranges.append((addr, addr+n))
        rows.append(row)
    if len(ranges) != 6 or sum(z-a for a, z in ranges) != DDR_BYTES:
        raise ValueError("qualified debugger byte count mismatch")
    ranges.sort()
    if any(a < z for (_, z), (a, _) in zip(ranges, ranges[1:])):
        raise ValueError("qualified payload overlap")
    return rows


def pack(base, out, recover=False):
    receipt = out/"receipt"
    receipt.mkdir()
    result = {"status": "INCOMPLETE", "profile": PROFILE, "arm_enabled": False,
              "physical_release": False, "boot_authorized": False, "bitstream_created": False}
    try:
        rev = snapshot_inputs(receipt, INPUTS)
        result["stage"] = "VERIFY_ROUTE"
        dcp = route_checkpoint(base, rev, receipt)
        result["stage"] = "VERIFY_PRIOR_PACK"
        _, prior = archive(base, PRIOR)
        write(receipt, "original_" + RUNNER, prior["receipt/" + RUNNER])
        write(receipt, "prior_manifest.json", prior["receipt/manifest.json"])
        old, old_addresses, old_bit_bytes = prior_payloads(prior)
        result["stage"] = "VERIFY_QUALIFIED_BL31"
        elf, segments = new_bl31(base, rev)
        payloads, addresses = dict(old), dict(old_addresses)
        for i, (a, data, _) in enumerate(segments):
            name = "bl31_load%d.bin" % i
            payloads[name], addresses[name] = data, a
        rows = payload_rows(payloads, addresses)
        raw = prior["receipt/" + RUNNER]
        gate = (receipt/"inputs"/GATE).read_text()
        # Preflight all exact substitutions before using Vivado. The dummy
        # bytes never leave memory, are not exported, and cannot form a pack.
        result["stage"] = "RUNNER_PREFLIGHT"
        update_runner(raw, old, old_addresses, old_bit_bytes, payloads, addresses, b"anchor preflight", gate)
        if recover:
            result["stage"] = "RECOVER_REVIEWED_EXPORT"
            bit = recover_export(base, receipt, rev)
        else:
            result["stage"] = "OFFLINE_EXPORT"
            bit = export_bit(out, receipt, dcp)
        result["stage"] = "FINAL_PACKAGE"
        runner = update_runner(raw, old, old_addresses, old_bit_bytes, payloads, addresses, bit, gate)
        write(receipt, RUNNER, runner)
        write(receipt, "bl31.elf", elf)
        for name, data in payloads.items():
            write(receipt, "payloads/" + name, data)
        manifest = {"profile": PROFILE, "owner_revision": rev, "native_owner_revision": OWNER_REV,
                    "route_receipt_sha256": ROUTE[1], "tfa_receipt_sha256": TFA[1],
                    "checkpoint_path": DCP_REL, "checkpoint_bytes": DCP_BYTES, "checkpoint_sha256": DCP_SHA,
                    "prior_probe_pack_sha256": PRIOR[1], "prior_manifest_sha256": OLD_MANIFEST,
                    "original_runner_sha256": OLD_RUNNER, "runner_sha256": sha(runner),
                    "bl31_sha256": ELF_SHA, "bitstream_sha256": sha(bit), "bitstream_bytes": len(bit),
                    "bitstream_header": parse_bit(bit), "payloads": rows,
                    "debugger_staging_bytes": DDR_BYTES,
                    "arm_enabled": False, "physical_release": False, "boot_authorized": False}
        if recover:
            manifest["reviewed_export_sha256"] = RECOVERY[1]
            manifest["reviewed_export_revision"] = RECOVERY_REV
            result["recovered_export"] = True
        write(receipt, "manifest.json", (json.dumps(manifest, indent=2)+"\n").encode())
        result.update(status=PASS, stage="COMPLETE", payloads=8, bitstream_sha256=sha(bit),
                      bl31_sha256=ELF_SHA, debugger_staging_bytes=DDR_BYTES)
    except Exception as exc:
        result["error"] = str(exc)
    finally:
        for name in ("vivado.log", "vivado.jou"):
            if (out/name).is_file():
                shutil.copyfile(out/name, receipt/name)
        result["bitstream_created"] = (receipt/BIT).is_file()
        write(receipt, "result.json", (json.dumps(result, indent=2)+"\n").encode())
        rows = [sha(p.read_bytes())+"  "+p.relative_to(receipt).as_posix()
                for p in sorted(receipt.rglob("*")) if p.is_file()]
        write(receipt, "SHA256SUMS", ("\n".join(rows)+"\n").encode())
        with tarfile.open(out/"original_qualified_probe_pack.tar.gz", "x:gz") as ar:
            ar.add(receipt, arcname="receipt")
    print(json.dumps(result, indent=2))
    print(out/"original_qualified_probe_pack.tar.gz")
    return 0 if result["status"] == PASS else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--evidence-root", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--recover-reviewed-export", action="store_true",
                    help="reuse only the exact reviewed owner bitstream; never invoke Vivado")
    a = ap.parse_args()
    base, out = a.evidence_root.resolve(strict=True), a.out.resolve(strict=True)
    if out.parent != base or not out.is_dir() or any(out.iterdir()) or not out.name.startswith("m08_m085_qualified_probe_pack_"):
        ap.error("fresh qualified pack evidence directory required")
    return pack(base, out, recover=a.recover_reviewed_export)


if __name__ == "__main__":
    raise SystemExit(main())
