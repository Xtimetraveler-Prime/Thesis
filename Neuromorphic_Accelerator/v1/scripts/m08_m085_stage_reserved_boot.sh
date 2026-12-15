#!/usr/bin/env bash
# Explicit OWNER action on KV260: stage reservation-only DTB, never reboot.
# Physical SD recovery and serial console must be confirmed by owner first.
set -euo pipefail
[[ $# -eq 2 && "$1" == --owner-confirmed-sd-recovery && $EUID == 0 ]] ||
    { echo "Usage: sudo bash $0 --owner-confirmed-sd-recovery /path/to/user-override.NOT_DEPLOYED.dtb" >&2; exit 2; }
SRC="$2"
BOOT=/boot/firmware
DEST="$BOOT/user-override.dtb"
[[ -f "$SRC" && ! -L "$SRC" ]] || exit 2
[[ "$(uname -m)" == aarch64 && "$(uname -r)" == 6.8.0-1036-xilinx ]] || exit 2
[[ "$(tr -d '\000' </proc/device-tree/model)" == 'ZynqMP KV260 revB' ]] || exit 2
[[ "$(findmnt -n -o SOURCE,FSTYPE -T "$BOOT")" == '/dev/mmcblk1p1 vfat' ]] || exit 2
[[ "$(findmnt -n -o TARGET -T "$BOOT")" == "$BOOT" ]] || exit 2
[[ ! -e "$DEST" && ! -L "$DEST" ]] || { echo "Existing override: STOP" >&2; exit 2; }
[[ ! -e /proc/device-tree/reserved-memory/m085-ddr-pool ]] || { echo "Already reserved: STOP" >&2; exit 2; }
[[ -z "$(grep -E '^m08_m085_' /proc/modules || true)" ]] || exit 2
(cd "$BOOT" && printf '%s  %s\n' \
 d4f41de22ea412b6c93dee0de2531c29f7a9157d21d56db8eb738a12ab2ccbcb image.fit \
 6621ca9ad17539e303d9675e9dba26d9d02c4570bea1a08a900999305926e1be boot.scr.uimg | sha256sum -c -)
printf '%s  %s\n' 6726c34d89d8da4466c0216644c4e2919db2ac3dd0c5219af1d87fb62d263da0 "$SRC" | sha256sum -c -
echo "PRE_BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
tmp="$(mktemp "$BOOT/.m085-reservation-XXXXXXXX")"
trap 'rm -f -- "$tmp"' EXIT
cp -- "$SRC" "$tmp"
printf '%s  %s\n' 6726c34d89d8da4466c0216644c4e2919db2ac3dd0c5219af1d87fb62d263da0 "$tmp" | sha256sum -c -
sync -f "$tmp"
# Do not overwrite an existing override, even if it appeared after checks.
mv -nT -- "$tmp" "$DEST"
[[ ! -e "$tmp" ]] || { echo "Override appeared concurrently; STOP" >&2; exit 3; }
sync -f "$BOOT"
printf '%s  %s\n' 6726c34d89d8da4466c0216644c4e2919db2ac3dd0c5219af1d87fb62d263da0 "$DEST" | sha256sum -c -
(cd "$BOOT" && printf '%s  %s\n' \
 d4f41de22ea412b6c93dee0de2531c29f7a9157d21d56db8eb738a12ab2ccbcb image.fit \
 6621ca9ad17539e303d9675e9dba26d9d02c4570bea1a08a900999305926e1be boot.scr.uimg | sha256sum -c -)
echo 'M085_RESERVATION_OVERRIDE_STAGED_NO_REBOOT_NO_DMA'
