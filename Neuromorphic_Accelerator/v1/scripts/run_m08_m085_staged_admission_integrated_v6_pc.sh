#!/usr/bin/env bash
# Offline enabled integrated route diagnostic. Never create/program a bit.
set -euo pipefail
[[ $# == 0 ]] || exit 2
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
BASE="$HOME/Thesis_Evidence/M08"
[[ -d "$BASE" && ! -L "$BASE" ]] || exit 2
[[ -z "$(git -C "$ROOT" status --porcelain --untracked-files=no)" ]] || exit 2
[[ "$(vivado -version 2>&1)" == *2025.2* ]] || exit 2
REV="$(git -C "$ROOT" rev-parse HEAD)"
D="$(mktemp -d "$BASE/m08_m085_staged_admission_integrated_v6_$(date -u +%Y%m%dT%H%M%SZ)_XXXXXXXX")"
chmod 700 "$D"
echo "M085_STAGED_ADMISSION_INTEGRATED_V6_EVIDENCE_DIR=$D"
set +e
vivado -mode batch -source "$HERE/m08_m085_staged_admission_integrated_v6_bd.tcl" -log "$D/00_vivado.log" -journal "$D/01_vivado.jou" -tclargs "$D" >"$D/04_stdout.txt" 2>"$D/05_stderr.txt"
rc=$?
set -e
printf 'vivado_exit_status=%s\n' "$rc" >"$D/02_vivado_exit_status.txt"
cp "$HERE/m08_m085_staged_admission_integrated_v6_bd.tcl" "$D/03_builder_source.tcl"
cp "$HERE/run_m08_m085_staged_admission_integrated_v6_pc.sh" "$D/07_runner_source.sh"
printf 'source_revision=%s\nscope=ENABLED_STAGED_ADMISSION_INTEGRATED_V6_ROUTE_ONLY_SYMBOLIC_AUTHORITY\nphysical_programming_authorized=NO\n' "$REV" >"$D/06_context.txt"
(cd "$D" && find . -path './project' -prune -o -type f ! -name 99_evidence_sha256.txt -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt)
if ((rc != 0)); then echo "NATIVE_ROUTE_DIAGNOSTIC_FAILED_PRESERVE=$D" >&2; exit 3; fi
grep -Fxq M085_STAGED_ADMISSION_INTEGRATED_V6_ROUTE_DIAGNOSTIC_NO_BITSTREAM_NO_BOARD "$D/04_stdout.txt"
(cd "$D" && sha256sum -c 99_evidence_sha256.txt)
python3 -B "$HERE/m08_m085_staged_admission_integrated_v6_review.py" "$D"
echo M085_STAGED_ADMISSION_INTEGRATED_V6_RECEIPT_READY_NOT_PHYSICAL_SIGNOFF
