# M08.5 — changed FSBL build accepted; PMU recovery and fixed EL3 boot handoff

Original owner original_boot_firmware_review.tar.gz 609763 bytes SHA256 d81553f34370fa3c077ef5e3668efa60099b6ef111c449c4178a6577e882c06e; 56 unique safe members, exact 40/40 SHA ledger and 11/11 input Git blobs at c161f535eb8ebca999fc21f379f78a4019d19cb4. Actual Vitis 2025.2 FSBL changed compile/link succeeded, AArch64 EXEC 420184 bytes SHA ac48544bf4af29455aa63bdfd63099b2cdc1ded75c539306731e7575a7a4e934. Independently extracted 1772-byte XPm_ConfigObject at 0xfffcc280 (prior 0xfffcc2c0), SHA 3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4, exact reviewed words. LOAD ranges FFFC0000..FFFD8A00, FFFD8A00..FFFD97C8, FFFE9E00..FFFE9E88 (handoff params 136 bytes), FFFF0040..FFFFFC40 (bitstream buffer). Accepted changed FSBL BUILD ONLY. No repeat. PMU failed on declarations hidden in ENABLE_WDT conditional, previous 826848-byte PMU ELF unchanged. Vitis app.build returned despite failure; shell exit0 is not build evidence. Original failure receipt preserved.

## Targeted PMU repair

Move new config declarations outside vendor watchdog conditional without enabling/disabling watchdog or modifying other previously prepared patches. New runner m08_m085_boot_firmware_resume.py verifies exact failure archive, prior accepted PMU archive and complete expected app source hashes with failed patch overlay, exact accepted unchanged PMU ELF and FSBL config; changes only pm_core.c. Require actual native compile/link success and explicit success log, reject error lines even exit0. Verify exact 443 words in one file-backed PMU LOAD (not debug data), capture linked handler and readiness symbol observations for independent review. Native compile pending. On failure preserve fresh receipt and do not retry. No repeat FSBL/console/route/Linux builds.

## Concrete EL3 boot path

Pinned TF-A setup 65616e59927f6b83d409157a42ac93403be35fab, common plat_startup.c 5246a55158a1b0bd52652a3f6e2416b9fff30ab2 and header 5270e13016dca7a349dce2db2e0bb61255669721; actual FSBL xfsbl_image_header.c 11f18ea7d8681a922990de913f4aecd1622f7437 constructs XLNX handoff with partition flags, stores its OCM pointer in PMU GGS6. Old vendor path accepts JTAG defaults and silently skips entries then uses last applicable NS image. New BL31 patch rejects JTAG/default, requires exact linked FSBL handoff symbol 0xfffe9e00 and 136-byte ABI, XLNX magic, one nonsecure A53_0 AArch64 LE EL2 entry 0x08000000 flags0x10, optionally one exact secure EL3 BL31 entry 0x1000 flags0x1c (depending partition ordering). No BL32, duplicate/alternate target or arbitrary pointer. Set BL33 entry and SPSR directly, preserving initialized security/parameter attributes. Switch TF-A console from default UART0 to explicit cadence1 runtime/boot. No DTB mutation or U-Boot. Actual final boot partition headers/order and loader cache cleaning remain to verify; no boot image.

New boot-stage PS readback table uses actual owner console psu_init.c SHA 81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a from accepted boot integration archive. Before NS handoff, read exact ten PS-side register masks: PMU-present, UART1/LPD clocks, MIO36/37, PL0, AFI reset and HPM0/HP0 widths (FD615000, FD380000, FD380014). Print values/masks, panic on mismatch. No PL aperture, no write or runtime SMC exposure; candidate requires separate safe physical review of register accessibility/clock/reset dependencies before powered execution. These are actual expected PS values, NOT XPPU/XMPU lock, master identity or bus drain proof. Existing custom SMC ARM refuses, no mapping of accelerator. TF-A native compile required only for changed code; original baseline preserved.

Actual generated console psu_protection_lock_data, all six DDR XMPU, OCM/FPD XMPU routines have no writes. XPPU aperture list alone does not establish policy. Need actual secure/nonsecure aperture and DDR master rules, exact lock/readback and safety preservation; do not lock broad ranges or claim authority until reviewed. PMU thermal/error native link, physical cooling/watchdog, power kill wiring and warm reset safety pending. No final active route until these topology dependencies resolved. M08.5 active, PR95 draft unmerged, physical_release=false, arm_enabled=false.

## Next consolidated owner verification

Run targeted and full tests, then fresh PMU-only resume and changed TF-A builds on PC:
```bash
cd "$HOME/Git/Thesis/Neuromorphic_Accelerator/v1"
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
if [[ -f "$HOME/Vivado/2025.2/Vitis/settings64.sh" ]]; then source "$HOME/Vivado/2025.2/Vitis/settings64.sh"; fi
BASE="$HOME/Thesis_Evidence/M08"
PMU_OUT=$(mktemp -d "$BASE/m08_m085_boot_firmware_resume_XXXXXXXX")
python3 scripts/m08_m085_boot_firmware_resume.py --evidence-root "$BASE" --out "$PMU_OUT"
TFA_OUT=$(mktemp -d "$BASE/m08_m085_tfa_review_XXXXXXXX")
python3 scripts/m08_m085_build_tfa_review.py --out "$TFA_OUT"
ls -lh "$PMU_OUT/original_boot_firmware_resume.tar.gz" "$TFA_OUT/original_tfa_build_receipt.tar.gz"
```
Both offline independent; upload both original archives even if one fails. No board commands, BOOT.BIN, programming, install or physical inference.
