# M08.7.2C — guarded baseline boot acceptance and protected FSBL

2026-12-21 America/Denver. Original guarded boot-input archive 22850739 B SHA256 8ecaf3cf63d348f09d5e3e78f463671fb8f5ca8710bf0269e42f5cd994b8952c; owner revision 9ab97219ae517968da2d00ca5bda5377d0dd5d74. Independently checked 196 unique safe members, 141 files and 140/140 ledger entries. All71 source Git blob identities match revision via sorted path/blob FNV64 54d043bbd7c46981. Prior exact export48f0b3ad CI17/17 PASS; boot-input a240248a CI14/17 success, PR M08 50809805106 and real RTL50809805177, push real RTL50809792787 still running at inspection; no observed failures. No transfer to new revision.

Nested export76/76, Linux124/124 and accepted PMU35/35 ledgers exact; all seven copied Linux payloads and both exported hardware payloads byte identical. Baseline actual Vitis link and exit0, FSBL421024 B SHA b43a80306cecc5b3051decd18fe7add297c030aa901002cb90bfbc66c47b5957, both copies exact. AArch64 ELF entry0xfffc0000; independently extracted XPm_ConfigObject at0xfffcc300, 1772 B SHA3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4, equal archived config and previously accepted protected PMU config. PMU original SHA7e55ff7cf536f42c5fc261ddf3ea48ebbeb94e32a7cec6941fb13dfb41c5fdec; ELF SHA8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f, copied exact. Twelve BSP PS init files byte exact (one exact known header wrapper), five APU IPI definitions exact. Independent FDT parse: delta only UART, chosen, two fixed clocks and fan; owner remains disabled; memory/reservation bytes unchanged. Console DT46314 B SHAe932dc3fa5e500bb07a584f4679cdcaf0682a4f3aa769e87009742124f458c43. Original config/header and admitted workload1024 trace-off retained. Vitis reported macro redefinition and LTO serial warnings, link succeeded. Accept offline baseline/BSP only. PMU reuse supported; new baseline FSBL differs from older baseline binary so choose fresh protected FSBL rather than claim interchangeable old protected binary.

Functional revision fedd812f111ceca0583035022ecd507a7e4a59ea: [guarded protected FSBL](../scripts/m08_option_b_guarded_protected_fsbl.py), [tests](../tests/test_m08_option_b_guarded_protected_fsbl.py). Distinct prior reviewed protected FSBL flow, exact new baseline pins, nested accepted Linux/export comparison and new workload extent. Reuses prior exact protection patch functions unchanged. Independently executed actual archived vendor-source PMU-required patch and intermediate handoff patch: SHAdec390be4a779ead4b321aa6da4a948717ce355e2ebc4e65de72cd8a574586c6 and cabeae1d63dcb02336d36fc967eb53586b977c2537d1f1b66c8466c0bd846cbf respectively; latter matches volatile patch input pin. Final volatile patch and full focused tests/native Vitis rebuild not executed in scratch (no complete checkout/vendor environment). New CI pending. Replays disabled console DT and boot layout, rechecks exact accepted PMU, verifies original live generated workspace before the same reviewed narrowly scoped native FSBL patch (two sources and two headers), records before/effective bytes and observed ELF, checks compiled changed sources, handoff symbol and unchanged linked PM config. Original archive preserved; only new guarded baseline live workspace is patched; no rerun against already patched workspace. No BL31 or board, owner disabled. All18 consumed guards, frozen twin, TRAIN order/weights, TEST seal/full96 LIVE unchanged; no warm rearm/free/merge.

Owner local:
```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
BASE="$HOME/Thesis_Evidence/M08"
export M08_GUARDED_BOOT_ARCHIVE="$BASE/m08_option_b_guarded_boot_inputs_a_bOAVmYeD/original_option_b_guarded_boot_inputs.tar.gz"
test -f "$M08_GUARDED_BOOT_ARCHIVE"
sha256sum "$M08_GUARDED_BOOT_ARCHIVE"
test -f tests/test_m08_option_b_guarded_protected_fsbl.py
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_protected_fsbl.py' -v
```
Expect six tests OK no local skips and M08_OPTION_B_GUARDED_PROTECTED_FSBL_ORIGINALS_PASS. After tests and relevant CI verification, in existing Vitis2025.2 environment:
```bash
command -v vitis
command -v fdtput
command -v aarch64-linux-gnu-readelf
PROTECTED_A=$(mktemp -d "$BASE/m08_option_b_guarded_protected_fsbl_a_XXXXXXXX")
python3 scripts/m08_option_b_guarded_protected_fsbl.py --baseline "$M08_GUARDED_BOOT_ARCHIVE" --out "$PROTECTED_A"
cat "$PROTECTED_A/receipt/result.json"
echo "$PROTECTED_A/original_option_b_guarded_protected_fsbl.tar.gz"
```
Expected M08_OPTION_B_GUARDED_PROTECTED_FSBL_REVIEW_ONLY; protected_fsbl_built, pmu_config_compatible true; pmu_rebuilt, physical_authorized, board_access false. Requires existing new baseline Vitis workspace at original archive directory (absolute CMake paths); preserve archive, no manual modification, no repeat on a patched workspace. Return original receipt even on failure. Next native TF-A with exact guarded payload binding, structural UART capture/reviewer, offline package and separate one-shot physical release qualification. No board yet; user requests physical testing once ready. Track B separate.
