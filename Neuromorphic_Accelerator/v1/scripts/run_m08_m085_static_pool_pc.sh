#!/usr/bin/env bash
# Offline build from original pinned stock; do not touch boot media.
set -euo pipefail
[[ $# == 1 && -d "$1" && ! -L "$1" ]] || exit 2
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
I="$(cd "$1" && pwd)"
BASE="$HOME/Thesis_Evidence/M08"
[[ "$I" == "$BASE"/m08_m085_override_candidate_* ]] || exit 2
(cd "$I" && sha256sum -c 99_evidence_sha256.txt)
printf '%s  %s\n' 6726c34d89d8da4466c0216644c4e2919db2ac3dd0c5219af1d87fb62d263da0 "$I/user-override.NOT_DEPLOYED.dtb" | sha256sum -c -
D="$(mktemp -d "$BASE/m08_m085_static_pool_$(date -u +%Y%m%dT%H%M%SZ)_XXXXXXXX")"
chmod 700 "$D"
echo "M085_STATIC_POOL_DIR=$D"
cp "$I/00_stock_revb.dtb" "$D/"
cp "$HERE/../kernel/m08_m085_static_pool_candidate.dts" "$D/01_static.dts"
cp "$HERE/m08_m085_override_diff.py" "$HERE/m08_m085_static_pool_review.py" "$D/"
dtc -@ -I dts -O dtb -o "$D/02_static.dtbo" "$D/01_static.dts"
fdtoverlay -i "$D/00_stock_revb.dtb" -o "$D/user-override.static.NOT_DEPLOYED.dtb" "$D/02_static.dtbo"
python3 -B "$D/m08_m085_static_pool_review.py" "$D/00_stock_revb.dtb" "$D/user-override.static.NOT_DEPLOYED.dtb" | tee "$D/03_result.json"
dtc -I dtb -O dts -o "$D/04_candidate.dts" "$D/user-override.static.NOT_DEPLOYED.dtb" 2>"$D/05_dtc_stderr.txt"
(cd "$D" && find . -type f ! -name 99_evidence_sha256.txt -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt)
echo M085_STATIC_POOL_CANDIDATE_COMPLETE_NOT_DEPLOYED
