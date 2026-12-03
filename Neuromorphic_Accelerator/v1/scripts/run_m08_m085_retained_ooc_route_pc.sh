#!/usr/bin/env bash
# Owner PC enabled OOC route only; original inputs read-only, no bitstream.
set -euo pipefail
[[ $# -eq 0 ]] || { echo "No arguments: original receipts pinned" >&2; exit 2; }
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
BASE="$HOME/Thesis_Evidence/M08"
[[ -d "$BASE" && ! -L "$BASE" ]] || exit 2
for tool in vivado sha256sum git python3; do command -v "$tool" >/dev/null; done
VER="$(vivado -version 2>&1)"
[[ "$VER" == *2025.2* ]] || { echo "Vivado 2025.2 required" >&2; exit 2; }
[[ -z "$(git -C "$ROOT" status --porcelain --untracked-files=no)" ]] ||
    { echo "Tracked source dirty" >&2; exit 2; }
D="$(mktemp -d "$BASE/m08_m085_retained_route_$(date -u +%Y%m%dT%H%M%SZ)_XXXXXXXX")"
chmod 700 "$D"
echo "M085_ENABLED_OOC_ROUTE_EVIDENCE_DIR=$D"
REVIEW="$HERE/m08_m085_retained_ooc_route_review.py"
BUILDER="$HERE/m08_m085_retained_ooc_route.tcl"
digest="$(python3 "$REVIEW" --prepare "$D")"
[[ "$digest" =~ ^[0-9a-f]{64}$ ]] || exit 2
set +e
vivado -mode batch -source "$BUILDER" -log "$D/00_vivado.log" \
    -journal "$D/01_vivado.jou" -tclargs "$D" "$digest" >"$D/04_stdout.txt" 2>"$D/05_stderr.txt"
rc=$?
set -e
printf 'vivado_exit_status=%s\n' "$rc" >"$D/02_vivado_exit_status.txt"
cp -- "$BUILDER" "$D/03_builder_source.tcl"
cp -- "$HERE/run_m08_m085_retained_ooc_route_pc.sh" "$D/07_runner_source.sh"
cp -- "$REVIEW" "$D/08_reviewer_source.py"
(
    cd "$D"
    find . -type f ! -name '99_evidence_sha256.txt' -print0 |
      LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt
)
if (( rc != 0 )); then
    echo "Native route failed; preserve original: $D" >&2
    exit 3
fi
python3 "$REVIEW" --review "$D"
