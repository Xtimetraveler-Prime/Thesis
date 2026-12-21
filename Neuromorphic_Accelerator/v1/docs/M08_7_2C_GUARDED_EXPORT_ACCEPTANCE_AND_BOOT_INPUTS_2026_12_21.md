# M08.7.2C — guarded compact export acceptance and offline boot inputs

2026-12-21 America/Denver. Actual owner original original_option_b_guarded_export.tar.gz, 2742322 B SHA256 217404582f207ec3093cc5dc0966d9e6b122db0bbdd3dbafce3c62c4399d77e8, owner revision 0ce1d9a04fa0fad0797d0699d631b932caca9aa9. 88 safe unique members, 77 files, 76/76 ledger. All60 input Git blob IDs compared by independently reconstructed sorted path/blob FNV64 e529f1aaf54d1515 against exact tree. Nested accepted route and separately supplied Linux originals reopen with 133/133 and124/124 ledgers; embedded route and Linux result bytes identical. Prior Linux functional31c9c1e1 CI17/17 success; export48f0b3ad CI13/17 success, four pending (PR M08 50806201559, real RTL50806201666, push real RTL50806189027 and M0750806188881); no observed failures. No transfer to new revision.

Actual Vivado exit0, unique completion marker, bitgen success, hardware platform created. Export report18546 fully routed of18546 routable, zero errors, DRC/methodology0, setup+0.973 and hold+0.011 ns, pulse width+3.500 ns, endpoints38720/38720/11786 and zero failing. GND OBUF A12. Bit7797839 B SHA5ca6474a4fc5abec6cbc9c578e27a308cbe52723da33ba8df942d4890decc8da; independently verified header offset147 and payload7797692 B SHA b656906a36d869dacd9000a91433250ef235f0344790e3fddc7b88053fd95876, design nbo1_option_b_route_wrapper, device xck26-sfvc784-2LV-c. XSA1545035 B SHA bd35a5aba2e07c1b0dab9f86e294d7b618107b61b3ac7acad1c6390249c60c7f; CRC clean, 13 members, embedded bit byte exact. HWH187946 B SHA3b389917d780c104396d1b95b634e0c7daaf62ba0f06c6bd993285ab0829518a and all three PS init files equal archived route bytes; PS init digests equal previously accepted compact PS sources. Parsed actual PS params UART1 MIO36..37, GPO3 enabled GPO4/5 disabled, GP0/GP2 and 128-bit widths, UART/LPD/PL0 99.999001 MHz. Accept exact offline export only, not firmware compatibility or physical release. Original routed project remains owner-local.

Functional revision a240248ac61f9a523b3cc2e27ca1e6c32a29f10e: [guarded boot inputs](../scripts/m08_option_b_guarded_boot_inputs.py), [tests](../tests/test_m08_option_b_guarded_boot_inputs.py). Distinct copy of prior accepted compact boot-input builder, pins new export and Linux originals and nested source closure, bit/XSA/HWH/PS init/actual report identity. Retains reviewed console-only DT change, fixed UART clocks, disables Linux fan driver (PL fan remains fixed active-low), preserves disabled owner/CPU/firmware and memory reservations. New Linux Image padded6356992 B, initrd3340 B, BL33 152 B; preserve boot address ranges. Stores both original archives. Builds only baseline FSBL/BSP in fresh Vitis2025.2 workspace, verifies generated PS init including known FSBL-local header wrapper and linked PM configuration against accepted protected PMU. No protected FSBL change/build, BL31, boot image or board access. Six focused tests including actual FDT semantic delta and optional exact owner-local originals; not executed in assistant environment (no dtc/fdtput/Vitis or live checkout). Independent archive audit as above performed in scratch. New CI pending.

Owner commands:
```bash
cd ~/Git/Thesis
git status --short
git switch agent/neuromorphic-accelerator-v1-phase3-lifetime
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
BASE="$HOME/Thesis_Evidence/M08"
export M08_GUARDED_EXPORT_ARCHIVE="$BASE/m08_option_b_guarded_export_a_57hldHW0/original_option_b_guarded_export.tar.gz"
export M08_GUARDED_LINUX_ARCHIVE="$(find "$BASE" -type f -name original_option_b_guarded_linux_build.tar.gz -exec sha256sum {} + | awk '$1=="f4b3c288e525674d6cef42b601d6c0e5f95f9ec20c3fc7fbf0d00b24259e7a53" {print substr($0,67);exit}')"
test -f "$M08_GUARDED_EXPORT_ARCHIVE" && test -f "$M08_GUARDED_LINUX_ARCHIVE"
sha256sum "$M08_GUARDED_EXPORT_ARCHIVE" "$M08_GUARDED_LINUX_ARCHIVE"
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_boot_inputs.py' -v
```
Six tests OK without local skips, marker M08_OPTION_B_GUARDED_BOOT_INPUTS_ORIGINALS_PASS. Stop on failure. CI may skip only exact owner-local originals. After source gate and relevant CI, activate existing Vitis2025.2 environment:
```bash
command -v vitis
command -v fdtput
command -v dtc
command -v aarch64-linux-gnu-readelf
BOOT_A=$(mktemp -d "$BASE/m08_option_b_guarded_boot_inputs_a_XXXXXXXX")
python3 scripts/m08_option_b_guarded_boot_inputs.py --export-archive "$M08_GUARDED_EXPORT_ARCHIVE" --linux-archive "$M08_GUARDED_LINUX_ARCHIVE" --out "$BOOT_A"
cat "$BOOT_A/receipt/result.json"
echo "$BOOT_A/original_option_b_guarded_boot_inputs.tar.gz"
```
Expected M08_OPTION_B_GUARDED_BOOT_INPUTS_BASELINE_REVIEW_ONLY, baseline_fsbl_built/pmu_config_compatible true, owner_enabled/dt_enabled/protected_firmware_built/physical_authorized false. Requires previously accepted protected PMU archive already in BASE; return new original even on failure. Next audit actual generated BSP and linked PM config, decide protected FSBL/PMU reuse or new exact build, new TF-A hashes and package, structural UART review and separate cold release gate. All18 consumed guards/frozen twin/TRAIN weights and order/TEST seal/full96 LIVE unchanged; no warm rearm/free or merge. No accepted experiment rerun or board.
