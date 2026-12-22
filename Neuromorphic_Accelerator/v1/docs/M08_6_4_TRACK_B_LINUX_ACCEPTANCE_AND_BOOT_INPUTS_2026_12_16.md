# M08.6.4 — scaled disabled Linux ACCEPTED; baseline boot-input candidate

2026-12-16 | original Linux build revision `23d014aaabd7d08e12b481b45ddf8d890a3dbdde` | PR #96. Offline only.

## Original Linux evidence

Owner `~/Thesis_Evidence/M08/m08_option_b_linux_b_q0oYDkRc/original_option_b_linux_build.tar.gz`, 10257744 bytes SHA256 `8eda2c1d16ec10325bc0735e0ba4db3e6a5e89ddf94cb901894a16ed99180a98`. 107 safe unique members, 83 files, 82/82 full ledger SHA `28d867ab8989035fc601053784e559b7db399b51b32958cccb6b86f2ce5d66bd`. All 19 captured input Git blob identities match exact original revision. Actual kernel owner compile/link markers and successful build. Effective runtime/helper/owner bytes match captured sources. Accepted config vs resolved config only observed Ubuntu GCC package string .1 to .2; no compiler binary equivalence claim.

Independent manual ELF64 LE AArch64 symbol/section audit of owner.o and vmlinux: app_weight_image806656, app_pixels784, capture630308, trace_rows630240. Both actual linked weight/pixel arrays match exact generated header and pinned SHA (weight `de18977dcb438f0696a67868c8c183f36660af073bea125f10a945aa30019c90`, pixel `5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3`). Independently split payload at offsets 0 and790528: 790336/16064 byte NWB1 images match original pins, zero alignment padding. Reconstructed file-backed allocatable sections using ELF PT_LOAD LMA exactly match 6156296 B Image SHA `079dbb315a5a9687701afc666e24493089bd725850cfba41cc8ece4c02cb63a1`; 7929856 B zero-padded Image SHA `72afe80529333dcf7120fcc2713aa8fd537269e9d595d118fb386ad24b1d550e`. Actual init.elf AArch64 exact member of initramfs.cpio; BL33 ELF AArch64. Binary FDT independently decoded: owner at a4000000 disabled, sole phandle consumer of 7fe00000–7ff00000 exact no-map pool; CPUs1–3 and firmware disabled, BL31 reserved. Boot spans in original kernel 0x02000000+7929856, DT0x06000000+46070, initrd0x06200000+3356, BL33 0x08000000+4096. Offline Linux accepted only.

## Export and next source increment

Reopened prior original scaled XSA from [export recovery](M08_6_4_TRACK_B_EXPORT_RECOVERY_2026_12_16.md). All three XSA PS init bytes exactly match the corresponding accepted scaled route files AND compact accepted PS init pins: psu_init.c `81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a`, psu_init.h `f4f546b1c971a06443518c0d131524f1ddc528b42b6a1ac94eaa5793ccb3a281`, psu_init.tcl `71935b6863ab26358a56fe98d54591e43c00d723ba7fc0906f49ca15b99a54dd`. Actual scaled HWH UART1 MIO36–37, GPO3 only, 128-bit HPM0/HP0, UART1/LPD/PL0 realized rates 99999001 Hz same as accepted compact. No assumption that FSBL/BSP linked config is identical: require fresh baseline compile/link from scaled XSA and exact matching linked PM configuration before protected PMU reuse.

[New scaled boot-input runner](../scripts/m08_option_b_track_b_boot_inputs.py) reuses compact tested console-only disabled DT, workspace/BSP init, Vitis 2025.2 baseline, PMU artifact verifier and exact config comparison. Pins actual accepted Linux original and payload/geometry/symbol/source identity, replays existing export recovery directly against the untouched original export archive before any native action and records recovery identity plus both original archives. Standalone recovery receipt not required or repeated; preserve if already produced. No Vivado or Linux rebuild. Baseline only, separate protected FSBL and TF-A binding after review. No boot, owner enable, physical permission, PMU rebuild or new RTL. [Tests](../tests/test_m08_option_b_track_b_boot_inputs.py) cover wrong archives, metadata denial, wrong PS pins/clock/interface and native boundary. Scratch tools Vitis/fdtput/dtc unavailable; no new local vendor claim. Parent CI 16/17 PASS and final host in progress at inspection; new CI pending.

## Owner verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_export*.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_boot_inputs.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_a_boot_inputs.py' -v
```

Expected 8 export/recovery tests, 4 new scaled boot-input tests, 5 existing compact boot-input tests; no skips or failures. After exact CI and focused tests pass, run:

```bash
BASE="$HOME/Thesis_Evidence/M08"
EXPORT_B="$BASE/m08_option_b_track_b_export_Npx7ysVn"
LINUX_B="$BASE/m08_option_b_linux_b_q0oYDkRc"
command -v vitis
command -v fdtput
command -v dtc
command -v aarch64-linux-gnu-readelf
BOOT_B=$(mktemp -d "$BASE/m08_option_b_track_b_boot_inputs_XXXXXXXX")
python3 scripts/m08_option_b_track_b_boot_inputs.py --export-archive "$EXPORT_B/original_option_b_track_b_export.tar.gz" --linux-archive "$LINUX_B/original_option_b_linux_build.tar.gz" --out "$BOOT_B"
cat "$BOOT_B/receipt/result.json"
sha256sum "$BOOT_B/original_option_b_track_b_boot_inputs.tar.gz"
```

Expected `M08_OPTION_B_TRACK_B_BOOT_INPUTS_BASELINE_REVIEW_ONLY`, export_recovered, baseline_fsbl_built/linked, pmu_config_compatible true, owner/dt/boot/physical false. Reuse the existing protected PMU archive and its companion MicroBlaze objdump as before. Submit original baseline boot-input archive even on failure. If standalone export recovery was already run, keep its original and optionally supply; no need to regenerate it. Preserve accepted compact artifacts and fifteen guards, all96 exchanges/LIVE, all three failed scaled routes and accepted fourth, frozen twin and sealed TEST. No reroute, bitgen, Linux rebuild, merge, board access, allocation release, flash or warm rearm. M08.6.4 ACTIVE; M08.7 after scaled physical pilot/population.
