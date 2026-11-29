#!/usr/bin/env bash
# Explicit owner CPU-only experiment. No accelerator MMIO, programming or PL.
# Run on KV260 as ubuntu after retrieving the exact successful build receipt.
set -euo pipefail
[[ $# == 3 && "$1" == --owner-confirmed-cpu-only-v2 && $EUID != 0 &&
   "$2" =~ ^/home/ubuntu/m085_pool_check_v2_compile_[A-Za-z0-9]{8}$ && "$3" =~ ^[a-f0-9]{64}$ ]] ||
    { echo "Usage: $0 --owner-confirmed-cpu-only-v2 /home/ubuntu/m085_pool_check_v2_compile_XXXXXXXX PC_REVIEWED_MODULE_SHA256" >&2; exit 2; }
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
B="$2"
PC_HASH="$3"
V1=/home/ubuntu/m085_pool_check_run_4qqRWv8z
DEV=/sys/bus/platform/devices/a4000000.m085
MOD=m08_m085_pool_check_v2
EXPECTED_BOOT=46865bd2-87e5-4bee-b228-2bc961225d2e
[[ "$(cat /proc/sys/kernel/random/boot_id)" == "$EXPECTED_BOOT" ]] ||
    { echo "Different boot; re-review live reservation before test" >&2; exit 2; }
[[ -d "$B" && ! -L "$B" && ! -e /sys/module/$MOD ]] || exit 2
for tool in readelf insmod rmmod sha256sum python3 sudo; do command -v "$tool" >/dev/null || exit 2; done
D="$(mktemp -d "$HOME/m085_pool_check_v2_run_XXXXXXXX")"
chmod 700 "$D"
echo "M085_POOL_V2_RUN_DIR=$D"
# Keep an immutable receipt even when a pre-insertion gate fails.
ledger() { (cd "$D" && find . -maxdepth 1 -type f ! -name 99_evidence_sha256.txt -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt); }
trap ledger EXIT
cp "$HERE/run_m08_m085_pool_check_v2_board.sh" "$HERE/m08_m085_pool_check_v2_compile_review.py" \
   "$HERE/m08_m085_static_pool_board.sh" "$HERE/m08_m085_static_pool_review.py" \
   "$HERE/m08_m085_override_diff.py" "$HERE/m08_m085_pool_check_v2_prior.py" \
   "$HERE/m08_m085_pool_check_run_review.py" "$D/"
printf 'scope=CPU_ONLY_NO_MMIO_NO_PL_DMA\nboot_id=%s\ncompile_dir=%s\n' "$EXPECTED_BOOT" "$B" >"$D/00_context.txt"
# No load unless exact native source/ledger/ELF and current static boot pass.
python3 -B "$HERE/m08_m085_pool_check_v2_compile_review.py" "$B" >"$D/01_compile_review.json"
sudo bash "$HERE/m08_m085_static_pool_board.sh" --observe >"$D/02_preflight.txt"
[[ "$(tail -n1 "$D/02_preflight.txt")" == M085_STATIC_POOL_BOOT_VERIFIED_NOT_DMA_READY ]]
cp "$B/$MOD.ko" "$D/$MOD.ko"
H="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["module_sha256"])' "$D/01_compile_review.json")"
[[ "$H" == "$PC_HASH" ]] || { echo "PC-reviewed hash mismatch" >&2; exit 2; }
printf '%s  %s\n' "$H" "$D/$MOD.ko" | sha256sum -c -
sudo dmesg --color=never >"$D/03_dmesg_before.txt"
# Permit ONLY the exact independently verified v1 failure, same boot, intact logs.
python3 -B "$HERE/m08_m085_pool_check_v2_prior.py" "$V1" "$D/03_dmesg_before.txt" >"$D/18_prior_review.txt" 2>"$D/18_prior_stderr.txt"
[[ ! -e /sys/module/m08_m085_pool_check ]]
sudo cat /proc/iomem >"$D/04_iomem_before.txt"
[[ ! -e "$DEV/driver" && ! -e /sys/module/$MOD && ! -e /sys/module/m08_m085_pool_check ]]
# The only active operation: load the reviewed CPU allocation-test module.
# It never exposes the DMA address to PL; cleanup of that allocation is safe.
# The explicit owner action is required; no automatic reboot/retry.
# Persistent atomic same-boot attempt latch; never remove or retry.
[[ "$(cat /proc/sys/kernel/random/boot_id)" == "$EXPECTED_BOOT" ]]
mkdir "$HOME/.m085_pool_v2_attempt_$EXPECTED_BOOT"
printf '%s\n' "$D" >"$HOME/.m085_pool_v2_attempt_$EXPECTED_BOOT/run_dir"
printf '%s\n' "$PC_HASH" >"$D/19_pc_reviewed_module_sha256.txt"
[[ ! -e "$DEV/driver" && ! -e /sys/module/$MOD && ! -e /sys/module/m08_m085_pool_check ]]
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
python3 -B "$HERE/m08_m085_pool_check_v2_run_review.py" "$D" >"$D/16_result.json" 2>"$D/17_review_stderr.txt" || true
cp "$HERE/m08_m085_pool_check_v2_run_review.py" "$D/"
(cd "$D" && find . -maxdepth 1 -type f ! -name 99_evidence_sha256.txt -print0 |
    LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt)
cat "$D/16_result.json" "$D/17_review_stderr.txt"
if [[ ! -s "$D/16_result.json" ]]; then echo "CPU-only probe not accepted; preserve $D" >&2; exit 3; fi
echo M085_POOL_V2_RUN_COMPLETE_CPU_ONLY_NO_PL
