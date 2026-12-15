#!/usr/bin/env bash
# OWNER board, fixed-reservation experiment only. No PL programming or MMIO.
set -euo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BOOT=/boot/firmware
DYNAMIC_SHA=6726c34d89d8da4466c0216644c4e2919db2ac3dd0c5219af1d87fb62d263da0
STOCK_SHA=878dc8a98cf04ba45449721a7c1f948b0e7d161d535cebf6b11a1ca661cf889b
check_board() {
    [[ "$(uname -m)" == aarch64 && "$(uname -r)" == 6.8.0-1036-xilinx ]]
    [[ "$(tr -d '\000' </proc/device-tree/model)" == 'ZynqMP KV260 revB' ]]
    [[ "$(findmnt -n -o SOURCE,FSTYPE -T "$BOOT")" == '/dev/mmcblk1p1 vfat' ]]
    [[ "$(findmnt -n -o TARGET -T "$BOOT")" == "$BOOT" ]]
    [[ "$(cat /sys/class/fpga_manager/fpga0/state)" == operating ]]
    (cd "$BOOT" && printf '%s  %s\n' \
      d4f41de22ea412b6c93dee0de2531c29f7a9157d21d56db8eb738a12ab2ccbcb image.fit \
      6621ca9ad17539e303d9675e9dba26d9d02c4570bea1a08a900999305926e1be boot.scr.uimg | sha256sum -c -)
    [[ -z "$(grep -E '^m08_m085_' /proc/modules || true)" ]]
}
check_candidate() {
    [[ -f "$HERE/00_stock_revb.dtb" && -f "$HERE/user-override.static.NOT_DEPLOYED.dtb" ]]
    printf '%s  %s\n' "$STOCK_SHA" "$HERE/00_stock_revb.dtb" | sha256sum -c -
    python3 -B "$HERE/m08_m085_static_pool_review.py" "$HERE/00_stock_revb.dtb" "$HERE/user-override.static.NOT_DEPLOYED.dtb"
}
check_live() {
    cmp "$BOOT/user-override.dtb" "$HERE/user-override.static.NOT_DEPLOYED.dtb"
    python3 -B "$HERE/m08_m085_static_pool_review.py" --live /sys/firmware/fdt
    local log
    log="$(dmesg --color=never)"
    grep -Eq 'OF: reserved mem: 0x0*7fef0000\.\.0x0*7fefffff \(64 KiB\) nomap non-reusable m085-ddr-pool@7fef0000' <<<"$log"
    grep -Eq 'OF: reserved mem: initialized node m085-ddr-pool@7fef0000, compatible id shared-dma-pool' <<<"$log"
    python3 -B "$HERE/m08_m085_static_pool_review.py" --iomem /proc/iomem
    grep -Eq 'OF: reserved mem: 0x0*7ff00000\.\.0x0*7fffffff \(1024 KiB\) nomap non-reusable pmu@7ff00000' <<<"$log"
    local dev=/sys/bus/platform/devices/a4000000.m085
    [[ -d "$dev" && ! -e "$dev/driver" ]]
    [[ "$(readlink -f "$dev/of_node")" == /sys/firmware/devicetree/base/axi/m085@a4000000 ]]
    [[ ! -e "$dev/iommu_group" ]]
    # Exact accepted static candidate, not an arbitrary regenerated file.
    printf '%s  %s\n' e62f71b179ffe4da0801876665d477b7bea0b1f7b2fb9a95062f954f9477d67b "$BOOT/user-override.dtb" | sha256sum -c -
    [[ -z "$(find /sys/kernel/iommu_groups -mindepth 1 -maxdepth 1 -type d -print -quit)" ]]
}
case "${1:-}" in
    --stage-owner-confirmed-sd-recovery)
        [[ $# == 1 && $EUID == 0 ]] || exit 2
        check_board
        check_candidate
        [[ -f "$BOOT/user-override.dtb" && ! -L "$BOOT/user-override.dtb" ]]
        printf '%s  %s\n' "$DYNAMIC_SHA" "$BOOT/user-override.dtb" | sha256sum -c -
        [[ -d /proc/device-tree/reserved-memory/m085-ddr-pool && ! -e /proc/device-tree/reserved-memory/m085-ddr-pool@7fef0000 ]]
        # Preserve the prior accepted dynamic DTB outside the boot partition.
        [[ ! -e "$HERE/dynamic-override.backup.dtb" ]] || { echo 'Existing backup: stop' >&2; exit 2; }
        cp "$BOOT/user-override.dtb" "$HERE/dynamic-override.backup.dtb"
        printf '%s  %s\n' "$DYNAMIC_SHA" "$HERE/dynamic-override.backup.dtb" | sha256sum -c -
        tmp="$(mktemp "$BOOT/.m085-static-XXXXXXXX")"
        trap 'rm -f -- "$tmp"' EXIT
        cp "$HERE/user-override.static.NOT_DEPLOYED.dtb" "$tmp"
        cmp "$tmp" "$HERE/user-override.static.NOT_DEPLOYED.dtb"
        sync -f "$tmp"
        printf '%s  %s\n' "$DYNAMIC_SHA" "$BOOT/user-override.dtb" | sha256sum -c -
        mv -T "$tmp" "$BOOT/user-override.dtb"
        sync -f "$BOOT"
        cmp "$BOOT/user-override.dtb" "$HERE/user-override.static.NOT_DEPLOYED.dtb"
        echo "PRE_BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
        echo M085_STATIC_OVERRIDE_STAGED_NO_REBOOT_NO_PL
        ;;
    --observe)
        [[ $# == 1 && $EUID == 0 ]] || exit 2
        check_board
        check_candidate
        check_live
        echo "BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
        echo M085_STATIC_POOL_BOOT_VERIFIED_NOT_DMA_READY
        ;;
    *)
        echo "Usage: $0 --stage-owner-confirmed-sd-recovery | --observe" >&2; exit 2 ;;
esac
