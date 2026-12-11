#!/usr/bin/env bash
# Owner PC read-only capture; no remote files, no sudo, no deployment.
set -euo pipefail
[[ $# -eq 1 && "$1" == ubuntu@10.42.0.135 ]] || {
    echo "Usage: $0 ubuntu@10.42.0.135 (review changed address separately)" >&2; exit 2; }
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BASE="$HOME/Thesis_Evidence/M08"
[[ -d "$BASE" && ! -L "$BASE" ]] || exit 2
D="$(mktemp -d "$BASE/m08_m085_platform_map_$(date -u +%Y%m%dT%H%M%SZ)_XXXXXXXX")"
chmod 700 "$D"
cp -- "$HERE/m08_m085_platform_map_probe.py" "$D/00_probe_source.py"
cp -- "$HERE/run_m08_m085_platform_map_pc.sh" "$D/01_runner_source.sh"
printf 'source_revision=%s\nscope=READ_ONLY_NO_MMIO_NO_DMA\n' "$(git -C "$HERE/.." rev-parse HEAD)" >"$D/02_context.txt"
echo "M085_PLATFORM_MAP_EVIDENCE_DIR=$D"
set +e
timeout --signal=TERM --kill-after=3s 120s ssh -T -o StrictHostKeyChecking=yes \
    -o ConnectTimeout=12 -o NumberOfPasswordPrompts=1 \
    "$1" 'python3 -B -' <"$D/00_probe_source.py" >"$D/03_platform_map.json" 2>"$D/04_stderr.txt"
rc=$?
set -e
printf 'ssh_exit_status=%s\n' "$rc" >"$D/05_exit.txt"
(cd "$D" && sha256sum 00_probe_source.py 01_runner_source.sh 02_context.txt 03_platform_map.json 04_stderr.txt 05_exit.txt >99_evidence_sha256.txt)
if ((rc != 0)); then echo "Capture failed; preserve $D" >&2; exit 3; fi
python3 "$HERE/m08_m085_platform_map_review.py" --run-dir "$D"
