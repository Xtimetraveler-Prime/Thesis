#!/usr/bin/env bash
# Owner PC only. Two separate immutable receipts; no board commands.
set -euo pipefail
[[ $# -eq 0 ]] || { echo "Usage: bash scripts/run_m08_m085_retained_native_pc.sh" >&2; exit 2; }
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
BASE="$HOME/Thesis_Evidence/M08"
[[ -d "$BASE" && ! -L "$BASE" ]] || { echo "Missing regular evidence parent: $BASE" >&2; exit 2; }
for tool in vivado sha256sum git python3; do command -v "$tool" >/dev/null; done
VER="$(vivado -version 2>&1)"
[[ "$VER" == *"2025.2"* ]] || { echo "Requires Vivado 2025.2" >&2; exit 2; }
REV="$(git -C "$ROOT" rev-parse HEAD)"
[[ -z "$(git -C "$ROOT" status --porcelain --untracked-files=no)" ]] ||
    { echo "Tracked sources dirty; refusing native evidence" >&2; exit 2; }
run_stage() {
    local stage="$1" builder="$2" marker="$3" D rc
    [[ -f "$builder" && ! -L "$builder" ]] || return 2
    D="$(mktemp -d "$BASE/m08_m085_retained_${stage}_$(date -u +%Y%m%dT%H%M%SZ)_XXXXXXXX")"
    chmod 700 "$D"
    echo "M085_RETAINED_NATIVE_${stage}_EVIDENCE_DIR=$D"
    set +e
    vivado -mode batch -source "$builder" -log "$D/00_vivado.log" \
        -journal "$D/01_vivado.jou" -tclargs "$D" > "$D/04_stdout.txt" 2> "$D/05_stderr.txt"
    rc=$?
    set -e
    printf 'vivado_exit_status=%s\n' "$rc" > "$D/02_vivado_exit_status.txt"
    cp -- "$builder" "$D/03_builder_source.tcl"
    cp -- "$HERE/run_m08_m085_retained_native_pc.sh" "$D/07_runner_source.sh"
    printf 'source_revision=%s\nscope=%s\nphysical_programming_authorized=NO\n' "$REV" "$stage" > "$D/06_context.txt"
    (
        cd "$D"
        find . -path './project' -prune -o -type f ! -name '99_evidence_sha256.txt' \
            -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum -- > 99_evidence_sha256.txt
    )
    if (( rc != 0 )) || ! grep -Fxq "$marker" "$D/04_stdout.txt"; then
        echo "NATIVE_STAGE_FAILED: $stage; original evidence: $D" >&2; return 3
    fi
    python3 "$HERE/m08_m085_retained_native_review.py" --run-dir "$D"
}
run_stage ooc "$HERE/m08_m085_retained_ooc_synth.tcl" M085_RETAINED_ENABLED_OOC_SYNTH_COMPLETE_NO_BITSTREAM
run_stage image "$HERE/m08_m085_retained_quarantine_bd.tcl" M085_RETAINED_QUARANTINE_NATIVE_BITSTREAM_UNRELEASED_NO_BOARD
echo 'M085_NATIVE_OFFLINE_RECEIPTS_COMPLETE_OWNER_REVIEW_REQUIRED_NO_BOARD'
