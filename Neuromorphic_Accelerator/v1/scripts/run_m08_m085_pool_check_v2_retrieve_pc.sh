#!/usr/bin/env bash
# Read-only retrieval from existing build output, not transferred source directory.
set -euo pipefail
[[ $# == 2 && "$1" == ubuntu@10.42.0.135 && "$2" =~ ^/home/ubuntu/m085_pool_check_v2_compile_[A-Za-z0-9]{8}$ ]] ||
    { echo "Usage: $0 ubuntu@10.42.0.135 /home/ubuntu/m085_pool_check_v2_compile_XXXXXXXX" >&2; exit 2; }
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BASE="$HOME/Thesis_Evidence/M08"
[[ -d "$BASE" && ! -L "$BASE" ]] || exit 2
B="$2"
D="$(mktemp -d "$BASE/m08_m085_pool_check_v2_retrieved_$(date -u +%Y%m%dT%H%M%SZ)_XXXXXXXX")"
chmod 700 "$D"
echo "M085_POOL_V2_RETRIEVED_DIR=$D"
# Explicit filenames, no large intermediate build directory. Preserve remote
# failure receipts too: a failed build may lack the module/ELF/modinfo.
ssh -T -o StrictHostKeyChecking=yes "$1" "cd '$B' && test -f 99_evidence_sha256.txt && sha256sum -c 99_evidence_sha256.txt >&2 && tar -czf - --exclude='./build' -C '$B' ." >"$D/original_compile.tar.gz"
mkdir "$D/receipt"
python3 -B - "$D" <<'PY'
from pathlib import Path
import sys,tarfile
d=Path(sys.argv[1])
with tarfile.open(d/"original_compile.tar.gz") as t:
    members=t.getmembers()
    if len(members)>32 or sum(m.size for m in members)>16*1024*1024:
        raise SystemExit("Unexpected archive limits")
    for m in members:
        n=Path(m.name)
        if n.is_absolute() or ".." in n.parts or not (m.isdir() or m.isfile()):
            raise SystemExit("Unsafe receipt archive")
    t.extractall(d/"receipt",members=members,filter="data")
PY
python3 -B "$HERE/m08_m085_pool_check_v2_compile_review.py" "$D/receipt" | tee "$D/review.json"
echo M085_POOL_V2_COMPILE_RETRIEVED_NOT_LOADED
