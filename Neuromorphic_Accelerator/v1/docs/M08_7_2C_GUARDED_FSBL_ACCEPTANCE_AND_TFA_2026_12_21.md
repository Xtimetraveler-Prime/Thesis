# M08.7.2C — guarded protected FSBL acceptance and exact native TF-A binding

2026-12-21 America/Denver. Original guarded protected FSBL archive 29804232 B SHA256 14af95e8664fa6f2a3da1e4fd4d798388ddd84c4c4006b0315bffbbfe24d6292, owner revision 9e2a53def793f3414986c3e971db7249e9be10d1. Inspected 153 members, 139 files, 138/138 ledger entries; no duplicate member names, regular files/directories only. All112 source Git blob identities compared by sorted path/blob FNV64 485925f09c626f88 against exact tree. Nested baseline140/140, PMU35/35, export76/76, Linux124/124 ledger checks; nested baseline byte-identical to previous uploaded original. Prior boot-input a240248a CI17/17 success; protected FSBL fedd812f CI12/17 success, five running at inspection (PR M07 50813167896, M08 50813167786, real RTL50813167805; push real RTL50813160633 and M07 50813160390). No observed failure or transfer to new revision.

Actual changed native FSBL link exit0, M085_VOLATILE_FSBL_BUILD_RETURNED; LTO serial warning. Protected and observed ELF identical, 417472 B SHA256 9661759b6db2e565b31b323de1e1528f572067857f40df33e2d873cee031135f. Independently parsed ELF64 little-endian sections/symbols: machine183 AArch64, entry0xfffc0000, ATFHandoffParams0xfffe9e00 size136; XPm_ConfigObject0xfffcbe80 size1772 (baseline0xfffcc300) exact archived words SHA3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4 and nested protected PMU configuration. Actual PMU ELF exact both nested copies SHA8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f. Compiled markers M085 JTAG STAGING ONLY, M085 JTAG FINAL DENY HANDOFF, M085: required PMU firmware absent present. Independently executed the three archived exact patch functions (AST-extracted functions/constants with normal Python hashing helpers): both final projected sources byte-identical to receipt, misc SHAdec390be4a779ead4b321aa6da4a948717ce355e2ebc4e65de72cd8a574586c6, handoff SHAc19388b073d9da7c3dd4aef907ec367e06e4920df29b2974c2c4ebe17a5574ac. Accept protected FSBL offline only; no FSBL/PMU rebuild needed. No physical authority.

Functional revision 6993917ad0d5a2cca5ec6815843dd1049bdd1d98: [guarded native TF-A](../scripts/m08_option_b_guarded_tfa_native.py), [tests](../tests/test_m08_option_b_guarded_tfa_native.py). Distinct prior compact native TF-A flow with exact guarded original pins, nested replay of accepted baseline/export/Linux/PMU and protected source/ELF identities, exact binding of four boot payloads plus outer bit/PMU/FSBL and workload header. Offline owner-only DT enable delta and page-rounded reservation/overlap checks; same 32/16/trace-cap1 descriptor, runtime trace mode0. Verified actual archived projected secure authority is unchanged from original RTL, SHA6f58394770a3b9087b9ffa47eb051d620c4b6daa19300d0320a9ba66ab4c7e4d; secure descriptor0xa4001030 returns0x10000. Guarded frame CSR SHA c14cf68eb933acfe17b5a40e1e4e61f5e622915f9f7a4cc4ab68326af2d45c23, application offset4 returns0x20000. New builder checks both; no change to provider ABI/FID/SMC service, pinned provider/service blobs5077c84e608e9d71f5f95299ecf54600c0e2cc14 and39b99c0ac2b24dab3c2c7223532b1e01d558ae8d, full96 LIVE, no coalescing. Native build requires existing accepted vendor TF-A Git object, fresh clone, portable lifetime C test, native AArch64 link, linked four payload descriptors and binding, exact offline inventory. Guarded scope recorded separately: frames1024, 344 B/frame, capture352256 B, trace cap1/mode0, no physical authority. New seven tests and complete native TF-A not executed in assistant scratch (no complete checkout, cross GCC, device-tree tools or accepted vendor workspace). New CI pending. Preserve all18 consumed guards, frozen twin, TRAIN order/weights, TEST seal; no warm rearm/free/merge or board.

Owner-local:
```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
BASE="$HOME/Thesis_Evidence/M08"
export M08_GUARDED_PROTECTED_ARCHIVE="$(find "$BASE" -type f -name original_option_b_guarded_protected_fsbl.tar.gz -exec sha256sum {} + | awk '$1=="14af95e8664fa6f2a3da1e4fd4d798388ddd84c4c4006b0315bffbbfe24d6292" {print substr($0,67);exit}')"
test -f "$M08_GUARDED_PROTECTED_ARCHIVE"
test -f tests/test_m08_option_b_guarded_tfa_native.py
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_tfa_native.py' -v
```
Seven tests OK without local skips, markers M08_OPTION_B_LIFETIME_PASS live=96 fault_positions=96 and M08_OPTION_B_GUARDED_TFA_ORIGINALS_PASS. Stop on any failure. After source gate and relevant CI:
```bash
command -v aarch64-linux-gnu-gcc
command -v aarch64-linux-gnu-readelf
command -v aarch64-linux-gnu-objdump
command -v fdtput
command -v cc
TFA_A=$(mktemp -d "$BASE/m08_option_b_guarded_tfa_native_a_XXXXXXXX")
python3 scripts/m08_option_b_guarded_tfa_native.py --protected "$M08_GUARDED_PROTECTED_ARCHIVE" --out "$TFA_A"
cat "$TFA_A/receipt/result.json"
echo "$TFA_A/original_option_b_guarded_tfa_native.tar.gz"
```
Expect M08_OPTION_B_GUARDED_BL31_NATIVE_PAYLOAD_REVIEW_ONLY, bl31_built/inventory_created/binding_created/dt_candidate_created/offline_owner_enabled true, physical_authorized/board_access/boot_authorized/arm_authorized false. Existing accepted TF-A vendor checkout/evidence required. No Vivado/Vitis or physical board needed. Return original archive even on failure. Next audit native BL31/payload inventory, implement guarded UART/counter capture gate and original reference parity, offline pack/completion and separate cold release qualification. No physical attempt until those gates close; Track B separate.
