#!/usr/bin/env bash
# Read-only board file capture; local FIT inventory. Never edit boot files.
set -euo pipefail
[[ $# -eq 1 && "$1" == ubuntu@10.42.0.135 ]] || { echo "Historical KV260 target required" >&2; exit 2; }
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BASE="$HOME/Thesis_Evidence/M08"
[[ -d "$BASE" && ! -L "$BASE" ]] || exit 2
for tool in ssh scp sha256sum dumpimage fdtget python3; do command -v "$tool" >/dev/null; done
D="$(mktemp -d "$BASE/m08_m085_fit_inventory_$(date -u +%Y%m%dT%H%M%SZ)_XXXXXXXX")"
chmod 700 "$D"
echo "M085_FIT_EVIDENCE_DIR=$D"
cp -- "$HERE/m08_m085_fit_inventory.py" "$D/00_inventory_source.py"
cp -- "$HERE/run_m08_m085_fit_inventory_pc.sh" "$D/01_runner_source.sh"
printf 'source_revision=%s\nscope=READ_ONLY_BOOT_COPY_OFFLINE_INVENTORY\n' "$(git -C "$HERE/.." rev-parse HEAD)" >"$D/02_context.txt"
REMOTE='cd /boot/firmware && sha256sum image.fit boot.scr.uimg'
ssh -T -o StrictHostKeyChecking=yes "$1" "$REMOTE" >"$D/03_remote_before.txt"
scp -o StrictHostKeyChecking=yes "$1:/boot/firmware/image.fit" "$D/image.fit"
scp -o StrictHostKeyChecking=yes "$1:/boot/firmware/boot.scr.uimg" "$D/boot.scr.uimg"
ssh -T -o StrictHostKeyChecking=yes "$1" "$REMOTE" >"$D/04_remote_after.txt"
cmp "$D/03_remote_before.txt" "$D/04_remote_after.txt"
(cd "$D" && sha256sum -c 03_remote_before.txt)
mkdir "$D/extracted"
set +e
python3 "$D/00_inventory_source.py" --fit "$D/image.fit" --boot-script "$D/boot.scr.uimg" --output "$D/extracted" >"$D/05_stdout.json" 2>"$D/06_stderr.txt"
rc=$?
set -e
printf 'inventory_exit_status=%s\n' "$rc" >"$D/07_exit.txt"
(cd "$D" && find . -type f ! -name '99_evidence_sha256.txt' -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt)
if ((rc!=0)); then echo "Inventory failed; preserve $D" >&2; exit 3; fi
echo 'M085_FIT_INVENTORY_COMPLETE_NOT_BOOT_RELEASE'
