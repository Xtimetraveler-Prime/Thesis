#!/usr/bin/env bash
# Offline PC only: merge reservation fragment into a COPY of exact boot DTB.
# Never access or change a board or boot filesystem. No runtime overlay.
set -euo pipefail
[[ $# -eq 1 ]] || { echo "Usage: $0 /path/to/copied-original-boot.dtb" >&2; exit 2; }
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/../kernel/m08_m085_boot_pool_candidate.dts"
BASE="$HOME/Thesis_Evidence/M08"
[[ -d "$BASE" && ! -L "$BASE" && -f "$1" && ! -L "$1" ]] || exit 2
for tool in dtc fdtget fdtoverlay sha256sum; do command -v "$tool" >/dev/null; done
D="$(mktemp -d "$BASE/m08_m085_boot_pool_offline_$(date -u +%Y%m%dT%H%M%SZ)_XXXXXXXX")"
chmod 700 "$D"
echo "M085_BOOT_POOL_OFFLINE_DIR=$D"
cp -- "$1" "$D/00_original_boot.dtb"
cp -- "$SRC" "$D/01_reservation_source.dts"
cp -- "$HERE/run_m08_m085_boot_pool_offline_pc.sh" "$D/02_builder.sh"
B="$D/00_original_boot.dtb"
# Exact reviewed boot-map shape; any discrepancy must be investigated.
[[ "$(fdtget -t x "$B" / '#address-cells')" == 2 ]]
[[ "$(fdtget -t x "$B" / '#size-cells')" == 2 ]]
[[ "$(fdtget -t x "$B" /reserved-memory '#address-cells')" == 2 ]]
[[ "$(fdtget -t x "$B" /reserved-memory '#size-cells')" == 2 ]]
[[ "$(fdtget -t x "$B" /reserved-memory ranges)" == "" ]]
[[ "$(fdtget -t x "$B" /memory@0 reg)" == '0 0 0 80000000 8 0 0 80000000' ]]
[[ "$(fdtget -t x "$B" /reserved-memory/pmu@7ff00000 reg)" == '0 7ff00000 0 100000' ]]
[[ "$(fdtget -t s "$B" / compatible)" == *kv260* ]]
[[ "$(fdtget -l "$B" /reserved-memory | LC_ALL=C sort)" == 'pmu@7ff00000' ]] ||
    { echo "Boot DTB reserved map differs from owner live map" >&2; exit 2; }
dtc -@ -I dts -O dtb -o "$D/03_offline_fragment.dtbo" "$D/01_reservation_source.dts"
fdtoverlay -i "$B" -o "$D/04_candidate_NOT_DEPLOYED.dtb" "$D/03_offline_fragment.dtbo"
C="$D/04_candidate_NOT_DEPLOYED.dtb"
P=/reserved-memory/m085-ddr-pool
[[ "$(fdtget -t s "$C" "$P" compatible)" == shared-dma-pool ]]
[[ "$(fdtget -t x "$C" "$P" size)" == '0 10000' ]]
[[ "$(fdtget -t x "$C" "$P" alignment)" == '0 10000' ]]
[[ "$(fdtget -t x "$C" "$P" alloc-ranges)" == '0 1000000 0 7ef00000' ]]
fdtget "$C" "$P" no-map >/dev/null
for prop in reg reusable linux,cma-default linux,dma-default; do
    if fdtget "$C" "$P" "$prop" >/dev/null 2>&1; then echo "Unexpected pool property $prop" >&2; exit 3; fi
done
[[ "$(fdtget -t x "$C" /reserved-memory/pmu@7ff00000 reg)" == '0 7ff00000 0 100000' ]]
dtc -I dtb -O dts -o "$D/05_original_boot.dts" "$B" 2>"$D/06_original_dtc_stderr.txt"
dtc -I dtb -O dts -o "$D/07_candidate.dts" "$C" 2>"$D/08_candidate_dtc_stderr.txt"
# Human review of exact structural diff is still required.
set +e
diff -u "$D/05_original_boot.dts" "$D/07_candidate.dts" >"$D/09_candidate.diff"
rc=$?
set -e
[[ $rc -eq 1 ]] || { echo "Expected a candidate change" >&2; exit 3; }
printf 'scope=OFFLINE_BOOT_RESERVATION_ONLY\nphysical_programming_authorized=NO\nboot_deployment_authorized=NO\n' >"$D/10_result.txt"
(cd "$D" && find . -type f ! -name '99_evidence_sha256.txt' -print0 |
    LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt)
echo 'M085_OFFLINE_BOOT_RESERVATION_CANDIDATE_NOT_DEPLOYED'
