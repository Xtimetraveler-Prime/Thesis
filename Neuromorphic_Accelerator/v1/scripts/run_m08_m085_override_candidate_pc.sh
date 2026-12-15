#!/usr/bin/env bash
# Exact owner FIT receipt -> local standalone override CANDIDATE only.
set -euo pipefail
[[ $# -eq 1 && -d "$1" && ! -L "$1" ]] || { echo "Supply original FIT evidence directory" >&2; exit 2; }
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
I="$(cd "$1" && pwd)"
BASE="$HOME/Thesis_Evidence/M08"
[[ "$I" == "$BASE"/m08_m085_fit_inventory_* && -d "$BASE" && ! -L "$BASE" ]] || exit 2
(cd "$I" && sha256sum -c 99_evidence_sha256.txt)
DTB="$I/extracted/fit/006_fdt-smk-k26-revA-sck-kv-g-revB.dtb.dtb"
printf '%s  %s\n' \
  d4f41de22ea412b6c93dee0de2531c29f7a9157d21d56db8eb738a12ab2ccbcb "$I/image.fit" \
  6621ca9ad17539e303d9675e9dba26d9d02c4570bea1a08a900999305926e1be "$I/boot.scr.uimg" \
  878dc8a98cf04ba45449721a7c1f948b0e7d161d535cebf6b11a1ca661cf889b "$DTB" | sha256sum -c -
D="$(mktemp -d "$BASE/m08_m085_override_candidate_$(date -u +%Y%m%dT%H%M%SZ)_XXXXXXXX")"
chmod 700 "$D"
echo "M085_OVERRIDE_CANDIDATE_DIR=$D"
cp -- "$DTB" "$D/00_stock_revb.dtb"
cp -- "$HERE/../kernel/m08_m085_boot_pool_candidate.dts" "$D/01_reservation.dts"
cp -- "$HERE/m08_m085_override_diff.py" "$D/02_diff_validator.py"
cp -- "$HERE/run_m08_m085_override_candidate_pc.sh" "$D/03_runner.sh"
dtc -@ -I dts -O dtb -o "$D/04_fragment.dtbo" "$D/01_reservation.dts"
fdtoverlay -i "$D/00_stock_revb.dtb" -o "$D/user-override.NOT_DEPLOYED.dtb" "$D/04_fragment.dtbo"
python3 "$D/02_diff_validator.py" "$D/00_stock_revb.dtb" "$D/user-override.NOT_DEPLOYED.dtb" | tee "$D/05_result.json"
dtc -I dtb -O dts -o "$D/06_stock.dts" "$D/00_stock_revb.dtb" 2>"$D/07_stock_dtc_stderr.txt"
dtc -I dtb -O dts -o "$D/08_candidate.dts" "$D/user-override.NOT_DEPLOYED.dtb" 2>"$D/09_candidate_dtc_stderr.txt"
set +e
diff -u "$D/06_stock.dts" "$D/08_candidate.dts" >"$D/10_candidate.diff"
rc=$?
set -e
[[ $rc == 1 ]] || exit 3
printf 'source_revision=%s\nfit_evidence_dir=%s\nscope=OFFLINE_ONLY\n' "$(git -C "$HERE/.." rev-parse HEAD)" "$I" >"$D/11_context.txt"
(cd "$D" && find . -type f ! -name '99_evidence_sha256.txt' -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt)
echo 'M085_OVERRIDE_CANDIDATE_COMPLETE_NOT_DEPLOYED'
