#!/usr/bin/env bash
# Explicit owner CPU-only experiment. No accelerator MMIO, programming or PL.
# Run on KV260 as ubuntu after retrieving the exact successful build receipt.
set -euo pipefail
[[ $# == 2 && "$1" == --owner-confirmed-cpu-only && $EUID != 0 &&
   "$2" =~ ^/home/ubuntu/m085_pool_check_compile_[A-Za-z0-9]{8}$ ]] ||
    { echo "Usage: $0 --owner-confirmed-cpu-only /home/ubuntu/m085_pool_check_compile_XXXXXXXX" >&2; exit 2; }
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
B="$2"
DEV=/sys/bus/platform/devices/a4000000.m085
MOD=m08_m085_pool_check
EXPECTED_BOOT=46865bd2-87e5-4bee-b228-2bc961225d2e
[[ "$(cat /proc/sys/kernel/random/boot_id)" == "$EXPECTED_BOOT" ]] ||
    { echo "Different boot; re-review live reservation before test" >&2; exit 2; }
[[ -d "$B" && ! -L "$B" && ! -e /sys/module/$MOD ]] || exit 2
for tool in readelf insmod rmmod sha256sum python3 sudo; do command -v "$tool" >/dev/null || exit 2; done
D="$(mktemp -d "$HOME/m085_pool_check_run_XXXXXXXX")"
chmod 700 "$D"
echo "M085_POOL_CHECK_RUN_DIR=$D"
cp "$HERE/run_m08_m085_pool_check_board.sh" "$HERE/m08_m085_pool_check_compile_review.py" \
   "$HERE/m08_m085_static_pool_board.sh" "$HERE/m08_m085_static_pool_review.py" \
   "$HERE/m08_m085_override_diff.py" "$D/"
printf 'scope=CPU_ONLY_NO_MMIO_NO_PL_DMA\nboot_id=%s\ncompile_dir=%s\n' "$EXPECTED_BOOT" "$B" >"$D/00_context.txt"
# No load unless exact native source/ledger/ELF and current static boot pass.
python3 -B "$HERE/m08_m085_pool_check_compile_review.py" "$B" >"$D/01_compile_review.json"
sudo bash "$HERE/m08_m085_static_pool_board.sh" --observe >"$D/02_preflight.txt"
[[ "$(tail -n1 "$D/02_preflight.txt")" == M085_STATIC_POOL_BOOT_VERIFIED_NOT_DMA_READY ]]
cp "$B/$MOD.ko" "$D/$MOD.ko"
H="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["module_sha256"])' "$D/01_compile_review.json")"
printf '%s  %s\n' "$H" "$D/$MOD.ko" | sha256sum -c -
sudo dmesg --color=never >"$D/03_dmesg_before.txt"
# Avoid repeating a previous attempt in the accepted powered session.
if grep -Eq 'M085_POOL_CHECK|m08_m085_pool_check' "$D/03_dmesg_before.txt"; then
    echo 'Prior pool-check activity found; preserve logs and stop' >&2; exit 2
fi
sudo cat /proc/iomem >"$D/04_iomem_before.txt"
[[ ! -e "$DEV/driver" && ! -e /sys/module/$MOD ]]
# The only active operation: load the reviewed CPU allocation-test module.
# It never exposes the DMA address to PL; cleanup of that allocation is safe.
# The explicit owner action is required; no automatic reboot/retry.
set +e
sudo insmod "$D/$MOD.ko" >"$D/05_insmod_stdout.txt" 2>"$D/06_insmod_stderr.txt"
load_rc=$?
set -e
printf 'insmod_exit_status=%s\n' "$load_rc" >"$D/07_load_exit.txt"
sudo dmesg --color=never >"$D/08_dmesg_after_load.txt"
if ((load_rc == 0)); then
    readlink -f "$DEV/driver" >"$D/09_bound_driver.txt" || true
    set +e
    sudo rmmod "$MOD" >"$D/10_rmmod_stdout.txt" 2>"$D/11_rmmod_stderr.txt"
    unload_rc=$?
    set -e
    printf 'rmmod_exit_status=%s\n' "$unload_rc" >"$D/12_unload_exit.txt"
else
    printf 'rmmod_not_attempted=1\n' >"$D/12_unload_exit.txt"
fi
sudo dmesg --color=never >"$D/13_dmesg_after_unload.txt"
sudo cat /proc/iomem >"$D/14_iomem_after.txt"
{
    if [[ -e /sys/module/$MOD ]]; then echo module_present=1; else echo module_present=0; fi
    if [[ -e "$DEV/driver" ]]; then echo driver_bound=1; else echo driver_bound=0; fi
    printf 'boot_id=%s\n' "$(cat /proc/sys/kernel/random/boot_id)"
} >"$D/15_final_state.txt"
python3 -B "$HERE/m08_m085_pool_check_run_review.py" "$D" >"$D/16_result.json" 2>"$D/17_review_stderr.txt" || true
cp "$HERE/m08_m085_pool_check_run_review.py" "$D/"
(cd "$D" && find . -maxdepth 1 -type f ! -name 99_evidence_sha256.txt -print0 |
    LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt)
cat "$D/16_result.json" "$D/17_review_stderr.txt"
if [[ ! -s "$D/16_result.json" ]]; then echo "CPU-only probe not accepted; preserve $D" >&2; exit 3; fi
echo M085_POOL_CHECK_RUN_COMPLETE_CPU_ONLY_NO_PL
