#!/usr/bin/env bash
# Run as normal user on KV260. Compile only; never load or bind.
# Caller transfers the exact source list below plus this script into a new folder.
set -euo pipefail
[[ $# -eq 0 && $EUID -ne 0 ]] || { echo "Compile only as normal user, no arguments" >&2; exit 2; }
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
[[ "$(uname -m)" == aarch64 && "$(uname -r)" == 6.8.0-1036-xilinx ]] ||
    { echo "Unexpected board/kernel" >&2; exit 2; }
[[ "$(tr -d '\000' </proc/device-tree/model)" == *KV260* ]] || exit 2
KDIR="/lib/modules/$(uname -r)/build"
for tool in make gcc readelf sha256sum; do
    command -v "$tool" >/dev/null || { echo "Missing build tool: $tool" >&2; exit 2; }
done
for file in Makefile .config Module.symvers; do [[ -s "$KDIR/$file" ]] || exit 2; done
[[ "$(getconf PAGESIZE)" == 4096 ]] || exit 2
for opt in CONFIG_MODULES CONFIG_OF CONFIG_OF_RESERVED_MEM CONFIG_DMA_DECLARE_COHERENT; do
    grep -Fxq "$opt=y" "$KDIR/.config" || { echo "Missing kernel config: $opt" >&2; exit 2; }
done
OUT="$(mktemp -d "$HOME/m085_powered_compile_XXXXXXXX")"
chmod 700 "$OUT"
mkdir "$OUT/input" "$OUT/build"
for file in Kbuild.powered m08_m085_powered_build_only.c m08_m085_reserved_pool_contract.h m08_m085_dma_contract.h m08_m085_inference_session.h m08_m085_commission_session.h m08_m085_commission_adapter.h m08_m085_powered_owner.h m08_m085_powered_commission.h m08_m085_powered_linux_backend.h; do
    [[ -f "$HERE/$file" && ! -L "$HERE/$file" ]] || exit 2
    cp -- "$HERE/$file" "$OUT/input/$file"
done
cp -- "$HERE/compile_m08_m085_powered_board.sh" "$OUT/input/"
cp -- "$OUT/input/Kbuild.powered" "$OUT/build/Kbuild"
cp -- "$OUT/input/"*.c "$OUT/input/"*.h "$OUT/build/"
printf 'kernel=%s\narchitecture=%s\npage_size=%s\nscope=POWERED_COMPILE_ONLY_LOAD_REFUSED\n' "$(uname -r)" "$(uname -m)" "$(getconf PAGESIZE)" >"$OUT/00_context.txt"
gcc --version >"$OUT/01_compiler.txt"
sha256sum "$KDIR/.config" "$KDIR/Module.symvers" >"$OUT/02_kernel_inputs_sha256.txt"
grep -E '^CONFIG_(MODULES|MODVERSIONS|OF|OF_RESERVED_MEM|DMA_DECLARE_COHERENT|DMA_CMA|IOMMU_API|ARM_SMMU|MODULE_SIG_FORCE)=' "$KDIR/.config" >"$OUT/03_kernel_config.txt"
echo "M085_POWERED_COMPILE_EVIDENCE_DIR=$OUT"
set +e
make -j1 -C "$KDIR" M="$OUT/build" modules >"$OUT/04_build_stdout.txt" 2>"$OUT/05_build_stderr.txt"
rc=$?
set -e
printf 'make_exit_status=%s\n' "$rc" >"$OUT/06_exit.txt"
if ((rc == 0)); then
    KO="$OUT/build/m08_m085_powered_build_only.ko"
    [[ -s "$KO" ]] || exit 3
    cp -- "$KO" "$OUT/m08_m085_powered_build_only.ko"
    readelf -h -s -W "$KO" >"$OUT/07_elf.txt"
    readelf -p .modinfo "$KO" >"$OUT/08_modinfo.txt"
fi
(cd "$OUT" && find . -path './build' -prune -o -type f ! -name '99_evidence_sha256.txt' -print0 |
    LC_ALL=C sort -z | xargs -0 -r sha256sum -- >99_evidence_sha256.txt)
if ((rc != 0)); then echo "Build failed; preserve $OUT" >&2; exit 3; fi
grep -q 'AArch64' "$OUT/07_elf.txt" || exit 3
grep -q 'vermagic=6.8.0-1036-xilinx' "$OUT/08_modinfo.txt" || exit 3
grep -q 'm085_compile_powered' "$OUT/07_elf.txt" || exit 3
if grep -Eq '(^|[[:space:]])alias=' "$OUT/08_modinfo.txt"; then exit 3; fi
echo 'M085_POWERED_KERNEL_BUILD_ONLY_COMPLETE_NO_LOAD'
