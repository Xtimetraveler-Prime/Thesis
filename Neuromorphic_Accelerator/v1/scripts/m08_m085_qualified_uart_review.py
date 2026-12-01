#!/usr/bin/env python3
"""Offline exact qualified deny transcript; no authorization or physical proof."""
import argparse
import json
from pathlib import Path
import re

from m08_m085_deny_uart_review import review_uart, ps_expected, RUNTIME, INIT, UNAVAILABLE, IDLE
from m08_m085_startup_uart_review import decode

STATUS, DIAG, GATE = 0xa4001010, 0xa40010f0, 0xa40010e0
QUAL = "M085_STARTUP_QUALIFY "
PROBE = "M085_CSR_PROBE "
PASS = "QUALIFIED_STARTUP_UART_MATCHES"
FAILURE = re.compile(r"(?i)M085_STARTUP_QUALIFY FAILED|M085_CSR_PROBE [A-Z0-9_]+ FAILED|(?:^|\s)PANIC(?:\s|:|$)|\bSError\b|unhandled exception|M085_CAPTURE_(?:BEGIN|END)|M085_SYSFS_MOUNT_FAILED")
READ = re.compile(r"M085_CSR_READ_(BEGIN|VALUE) ([0-9a-f]{8})(?: ([0-9a-f]{8}))?")
EVENT = re.compile(r"M085_(?:CSR_|STARTUP_QUALIFY)")
BOOT_MARKERS = (RUNTIME, INIT, UNAVAILABLE, IDLE)


def policy():
    """Exact callback order from m085_probe_ps and m085_hp0_policy_matches."""
    return (ps_expected() + [(0xffd80048, 0xffffffff, 0), (0xffca3010, 8, 8)]
            + [(0xfd030000 + a, 0xffffffff, v) for a, v in
               ((0, 8), (0xc, 0x100000), (0x20, 1), (0x10, 0),
                (0x100, 0x7fe), (0x104, 0x7fe), (0x108, 0x03ff0280), (0x10c, 7))]
            + [(0xfd03010c + 16*i, 1, 0) for i in range(1, 16)])


def expected_events():
    """Each read must have its own BEGIN and VALUE; every callback is checked."""
    rows = []
    def marker(s):
        rows.append((s, None, None))
    def read(a, mask, value):
        marker("M085_CSR_READ_BEGIN %08x" % a)
        rows.append(("M085_CSR_READ_VALUE %08x " % a, mask, value))
    def checks():
        for a, m, v in policy():
            read(a, m, v)
    def secure(a, v):
        read(a, 0xffffffff, v)
    marker(RUNTIME)
    marker(QUAL + "BEGIN; ARM disabled")
    checks()
    secure(STATUS, 0x40)
    secure(DIAG, 0x4d080000)
    secure(GATE, 0x4d090001)
    marker(QUAL + "WRITE a40010e0 4d085101")
    secure(GATE, 0x4d090003)
    checks()
    marker(QUAL + "PASS; ARM disabled")
    for phase in ("EL3_BOOT", "LINUX_CLAIM"):
        marker(PROBE + phase + " BEGIN; ARM disabled")
        checks()
        secure(STATUS, 0x40)
        secure(DIAG, 0x4d08c000)
        checks()
        secure(GATE, 0x4d090003)
        marker(PROBE + phase + " PASS status=00000040; ARM disabled")
    for s in (INIT, UNAVAILABLE, IDLE):
        marker(s)
    return rows


def events(s):
    """Preserve all probe events, including malformed/foreign ones, for rejection."""
    for line in s.splitlines():
        matches = list(EVENT.finditer(line))
        if matches:
            yield line[matches[0].start():].strip()
            continue
        for marker in BOOT_MARKERS:
            if marker in line:
                yield marker if line.count(marker) == 1 else line


def review(raw):
    result = {"status": "INCOMPLETE_OR_FAILED", "profile": "VOLATILE_JTAG_QUALIFIED_DIAGNOSTIC",
              "arm_enabled": False, "physical_release": False, "boot_authorized": False,
              "observations": [], "qualifier_writes": []}
    # Preserve partial evidence even if a later byte, decode, or gate is invalid.
    s = raw.decode("ascii", errors="replace")
    actual = list(events(s))
    for line in actual:
        if line.startswith(QUAL + "WRITE"):
            result["qualifier_writes"].append(line)
        m = READ.fullmatch(line)
        if not m or m[1] != "VALUE" or m[3] is None:
            continue
        addr, value = int(m[2], 16), int(m[3], 16)
        if addr not in (STATUS, DIAG, GATE):
            continue
        row = {"address": m[2], "value": m[3]}
        if addr == DIAG:
            try:
                row["diagnostic"] = decode(value)
            except ValueError as exc:
                row["decode_error"] = str(exc)
        if addr == GATE:
            row["gate"] = {"signature_valid": value & 0xfffffffc == 0x4d090000,
                           "ready": bool(value & 1), "committed": bool(value & 2)}
        result["observations"].append(row)
    try:
        raw.decode("ascii")
        if FAILURE.search(s):
            raise ValueError("fault or forbidden marker")
        base = review_uart(raw)
        expected = expected_events()
        for i, (prefix, mask, value) in enumerate(expected):
            if i >= len(actual):
                raise ValueError("missing event %d: %s" % (i, prefix))
            observed = actual[i]
            if mask is None:
                ok = observed == prefix
            else:
                ok = (observed.startswith(prefix) and
                      re.fullmatch(r"[0-9a-f]{8}", observed[len(prefix):]) is not None and
                      int(observed[len(prefix):], 16) & mask == value)
            if not ok:
                raise ValueError("event %d mismatch: expected %s, observed %s" % (i, prefix, observed))
        if len(actual) != len(expected):
            raise ValueError("extra probe or qualification event")
        result.update(status=PASS, boot=base, callback_reads_verified=6*len(policy()),
                      limitations="UART transcript only; no ARM, HP0 traffic, physical release or isolation proof")
    except (ValueError, UnicodeError) as exc:
        result["error"] = str(exc)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--uart-log", required=True, type=Path)
    try:
        r = review(ap.parse_args().uart_log.read_bytes())
    except OSError as exc:
        r = {"status": "INCOMPLETE_OR_FAILED", "error": str(exc), "physical_release": False,
             "arm_enabled": False, "boot_authorized": False}
    print(json.dumps(r, indent=2))
    return 0 if r["status"] == PASS else 1


if __name__ == "__main__":
    raise SystemExit(main())
