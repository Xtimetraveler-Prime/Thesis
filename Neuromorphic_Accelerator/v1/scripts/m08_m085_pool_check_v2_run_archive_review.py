#!/usr/bin/env python3
"""Read-only v2 run archive review. Preserve failed original archives."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile
import tempfile
from m08_m085_override_diff import need
from m08_m085_pool_check_v2_run_review import review
from m08_m085_pool_check_v2_compile_review import SOURCE_BLOBS

def review_archive(archive, compile_json):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with tarfile.open(archive, "r:gz") as tar:
            members = tar.getmembers()
            need(len(members) <= 64 and sum(m.size for m in members) <= 32 * 1024 * 1024,
                 "unexpected run archive size")
            names = set()
            for m in members:
                n = PurePosixPath(m.name)
                need(not n.is_absolute() and ".." not in n.parts and
                     (m.isfile() or m.isdir()) and n not in names,
                     "unsafe or duplicate run archive member")
                need((m.isdir() and n == PurePosixPath(".")) or
                     (m.isfile() and len(n.parts) == 1), "unexpected nested run archive")
                names.add(n)
            tar.extractall(root, members=members, filter="data")
        ledger = {}
        for line in (root / "99_evidence_sha256.txt").read_text().splitlines():
            match = re.fullmatch(r"([0-9a-f]{64})  (?:\./)?([A-Za-z0-9_.-]+)", line)
            need(match is not None, "bad run ledger line")
            h, n = match.groups()
            p = root / n
            need(n not in ledger and p.is_file() and not p.is_symlink() and
                 hashlib.sha256(p.read_bytes()).hexdigest() == h, "changed or missing run file")
            ledger[n] = h
        need(set(ledger) == {p.name for p in root.iterdir() if p.name != "99_evidence_sha256.txt"},
             "incomplete or unexpected run ledger")
        pc = json.loads(compile_json.read_text())
        board = json.loads((root / "01_compile_review.json").read_text())
        need(pc == board and pc.get("source_blobs") == SOURCE_BLOBS,
             "run does not match independently retrieved v2 build")
        here = Path(__file__).resolve().parent
        for n in ("run_m08_m085_pool_check_v2_board.sh", "m08_m085_pool_check_v2_compile_review.py",
                  "m08_m085_pool_check_v2_run_review.py", "m08_m085_pool_check_v2_prior.py",
                  "m08_m085_pool_check_run_review.py", "m08_m085_override_diff.py",
                  "m08_m085_static_pool_board.sh", "m08_m085_static_pool_review.py"):
            need((root / n).read_bytes() == (here / n).read_bytes(), "run script mismatch " + n)
        result = review(root)
        need(result == json.loads((root / "16_result.json").read_text()),
             "board and independent run result differ")
        return dict(result, verified_files=len(ledger))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("pc_compile_review_json", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(review_archive(args.archive, args.pc_compile_review_json), indent=2, sort_keys=True))
    except (ValueError, OSError, KeyError, IndexError, tarfile.TarError) as e:
        print("V2_RUN_ARCHIVE_REJECTED: " + str(e), file=sys.stderr)
        sys.exit(2)
