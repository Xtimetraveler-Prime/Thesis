#!/usr/bin/env bash
# Exact-kernel build of CPU-only pool check; no load, no MMIO.
set -euo pipefail
[[ $# == 0 && $EUID != 0 ]] || exit 2
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
[[ "$(uname -m)" == aarch64 && "$(uname -r)" == 6.8.0-1036-xilinx ]]
[[ "$(tr -d '\000' </proc/device-tree/model)" == 'ZynqMP KV260 revB' ]]
K="/lib/modules/$(uname -r)/build"
for file in Makefile .config Module.symvers; do [[ -s "$K/$file" ]]; done
for tool in gcc make readelf sha256sum; do command -v "$tool" >/dev/null; done
grep -Fxq CONFIG_DMA_DECLARE_COHERENT=y "$K/.config"
printf '%s  %s\n' \
    d0937ab5ab55818252854b3b91d291148c89011e4e5d9f4e2cc134e4c3d9610f "$K/.config" \
    860c5609e229079a4836ec694447b89c9aa8ac42c26c0f1f5672d859f8cd1de1 "$K/Module.symvers" | sha256sum -c -
D="$(mktemp -d "$HOME/m085_pool_check_v2_compile_XXXXXXXX")"
chmod 700 "$D"
echo "M085_POOL_V2_BUILD_DIR=$D"
mkdir "$D/input" "$D/build"
for file in Kbuild.pool_check_v2 m08_m085_pool_check_v2.c m08_m085_reserved_pool_contract.h m08_m085_dma_contract.h compile_m08_m085_pool_check_v2_board.sh; do
    cp "$HERE/$file" "$D/input/$file"
done
cp "$D/input/Kbuild.pool_check_v2" "$D/build/Kbuild"
cp "$D/input/"*.c "$D/input/"*.h "$D/build/"
printf 'kernel=%s\narchitecture=%s\nscope=CPU_ONLY_POOL_V2_BUILD_NO_LOAD\n' "$(uname -r)" "$(uname -m)" >"$D/00_context.txt"
gcc --version >"$D/01_compiler.txt"
sha256sum "$K/.config" "$K/Module.symvers" >"$D/02_kernel_inputs_sha256.txt"
set +e
make -C "$K" M="$D/build" modules >"$D/03_stdout.txt" 2>"$D/04_stderr.txt"
rc=$?
set -e
printf 'make_exit_status=%s\n' "$rc" >"$D/05_exit.txt"
if ((rc == 0)); then
    cp "$D/build/m08_m085_pool_check_v2.ko" "$D/"
    readelf -h -s -W "$D/m08_m085_pool_check_v2.ko" >"$D/06_elf.txt"
    readelf -p .modinfo "$D/m08_m085_pool_check_v2.ko" >"$D/07_modinfo.txt"
fi
(cd "$D" && find . -path './build' -prune -o -type f ! -name 99_evidence_sha256.txt -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt)
if ((rc != 0)); then cat "$D/04_stderr.txt" >&2; exit 3; fi
printf '%s  %s\n' \
    d0937ab5ab55818252854b3b91d291148c89011e4e5d9f4e2cc134e4c3d9610f "$K/.config" \
    860c5609e229079a4836ec694447b89c9aa8ac42c26c0f1f5672d859f8cd1de1 "$K/Module.symvers" | sha256sum -c -
grep -q AArch64 "$D/06_elf.txt"
grep -q 'vermagic=6.8.0-1036-xilinx' "$D/07_modinfo.txt"
echo M085_POOL_V2_COMPILED_NO_LOAD
