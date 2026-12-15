#!/usr/bin/env python3
"""V2 same-boot, single-attempt prior evidence and fresh-log gate."""
import argparse
import hashlib
from pathlib import Path
import re
from m08_m085_override_diff import need
from m08_m085_pool_check_run_review import new_lines, BOOT

V1_LEDGER = "c68aa896a04e9cc06f911de2e7d03357d87acbb5f5fe9e1614a86bb29f0cead2"
V1_MODULE = "eb3a12c5eca71b7fcfe7b8bfbed228fa4e23d93872596beb700d061c5081f0dd"
ACTIVITY = re.compile(r"M085_POOL|m08[-_]m085[-_]pool[-_]check", re.I)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def checked_file(root, name):
    p = root / name
    need(p.is_file() and not p.is_symlink() and p.resolve().parent == root.resolve(),
         "unsafe prior receipt file " + name)
    return p

def review_prior(root, current):
    need(root.is_dir() and not root.is_symlink(), "missing original v1 directory")
    ledger = checked_file(root, "99_evidence_sha256.txt")
    need(sha(ledger) == V1_LEDGER, "not the independently verified original v1 ledger")
    entries = {}
    for line in ledger.read_text().splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (?:\./)?([A-Za-z0-9_.-]+)", line)
        need(match is not None, "unsafe prior ledger record")
        digest, name = match.groups()
        need(name not in entries and sha(checked_file(root, name)) == digest,
             "duplicate or changed prior evidence")
        entries[name] = digest
    need(len(entries) == 22 and entries.get("m08_m085_pool_check.ko") == V1_MODULE,
         "wrong prior module or receipt length")
    def t(name):
        return checked_file(root, name).read_text()
    need(t("07_load_exit.txt").strip() == "insmod_exit_status=1" and
         t("12_unload_exit.txt").strip() == "rmmod_not_attempted=1" and
         t("15_final_state.txt").splitlines() ==
         ["module_present=0", "driver_bound=0", "boot_id=" + BOOT],
         "v1 did not end in the exact failed unbound state")
    before, after = t("03_dmesg_before.txt"), t("13_dmesg_after_unload.txt")
    delta = new_lines(before, after)
    need(not ACTIVITY.search(before) and
         "probe of a4000000.m085 failed with error -5" in delta and
         "observed_dma_handle" not in delta and "PASS_CPU_ONLY" not in delta,
         "prior exposure or unexpected failure")
    need(not ACTIVITY.search(new_lines(after, current)),
         "unknown prior pool activity or v2 attempt")
    return V1_LEDGER

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("v1_dir", type=Path)
    ap.add_argument("current_dmesg", type=Path)
    args = ap.parse_args()
    print("M085_POOL_V2_PRIOR_FAILURE_VERIFIED ledger=" +
          review_prior(args.v1_dir, args.current_dmesg.read_text()))
