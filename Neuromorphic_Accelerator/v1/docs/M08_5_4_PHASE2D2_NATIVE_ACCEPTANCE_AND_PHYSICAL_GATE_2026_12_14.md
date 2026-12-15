# M08.5.4 — Phase 2D.2 native acceptance and physical gate

2026-12-14. Continues [OBR-only source study](M08_5_4_PHASE2D2_OBR_ONLY_SOURCE_AND_NATIVE_GATE_2026_12_14.md) and [Phase 2D.1 physical baseline](M08_5_4_PHASE2D1_PHYSICAL_ACCEPTANCE_2026_12_14.md).

## Independent native review

Original `original_control_phase2d2_bl31.tar.gz`, 79143200 B SHA256 88ccf513e7fbcc0bb0feb3c6ab0be41723e37df8ada14b5175fe00189a34e92c; safe archive 297 members, 252/252 ledger entries SHA d0462fc1aff5101c6e2df64be5de850b32787cb467f49ca84c764220c57e6627. Owner bd8e498d35d9cca4c58b4bf2f77e353b89c57944, 18/18 CI passed. Nested Phase 2D.1 native 245/245 and IRQ package 248/248 ledgers verified; 169 prior source bytes unchanged, six additional Git blobs matched owner tree, 175 inputs total. Seven older guard bytes identical; eighth guard 7d7797ea91d3d356022f4b099d1f8ec006188df744f934ab5fe8119727e67390. The separate prior physical archive was not reopened in this turn; the owner-local gate rechecks it and all historical inputs and persistent guards.

Actual upstream unchanged, exactly one effective file changes: pm_ipi.c SHA 38b1b4a050ed549bb7626a6cca05fdc064be722898231d1b77c208c59df6d5f0 -> 67b71450e4be401a4911423b9da69c1330ede3985e4f262407055112560b8715 (one deleted ISR read and explanatory comment). Independently executed archived actual transform and compiled both helpers using host GCC; M08_PHASE2D2_POLL_DIFFERENTIAL_PASS cases=69634 reads=2_to_1. MMIO header unchanged. Native GCC13.3.0 build log compile/link success exit0. Actual ELF64 AArch64 666616 B SHA e34b67eef6f6e85b06caf1a54b4850d7467b20e73e93437fe46466f92ab0862f, entry0x1000. Actual RX 0x1000 flags5 61440 B SHA d63501d539406155fe4d09abd2df5bd50cb651515ab4652a14f0f6a0e12ba17e, RW 0x10000 flags6 13595 file /126976 memory B SHA c7ba02ef535065fa195c5d274cf22b00c3b23cfa7c62553fdee5fd35264e4fc0 unchanged. Independently verified all listed 10919 old /10915 new instruction words against ELF and 3016 address-keyed changes against archived delta; relocation contributes to the count. Exact binding descriptor at 0xd320 and boot table at 0xd230 unchanged.

Actual exchange function at 0x898c: pre-send constructs 0xff300004 at 0x8a90..0x8a94, OBR read 0x8a98, bit16 test 0x8a9c; polling loop constructs same address 0x8b2c..0x8b30, OBR read 0x8b38, bit16 test 0x8b3c. No ISR read in either path. Pending branch 0x8be4..0x8bf0 checks elapsed counter against freq/10 and loops, or takes panic path. Lock get 0x8a8c, send 0x8ad0, dsb sy at 0x8ac0/0x8ae4/0x8b7c, response loads and release 0x8bb0 retained. All 96 lifetime exchanges and request/response checks retained. This is scoped to documented non-destructive receiver ISR read and nonfaulting MMIO: omitted transaction cannot detect its own possible bus fault; asynchronous timing can change. No formal binary equivalence or general fault-coverage claim. Accept for the distinct supervised matched experiment only, not warm reuse or reduced observation count.

## Exact derived physical gate

Only BL31 RX changes among eight transported payloads. Reconstructed exact Phase 2D.1 loader and manifest hashes from nested IRQ package and accepted native receipt; then independently derived new title and one payload row substitution. New runner SHA 78f0dc7d1ef930b2bd1c4d5d4db3d65c23ca29bce3c49c8717e74b21d2edd20b, manifest SHA b0a8b0ab426217bc1a1c6599b7befed7d854253b92d08ebae40adf3290a0361a. Local definitions-only tclsh PASS, no target operation. Same six staging spans 6595204 B, same seven other payloads/bit/DT and binding. [Launcher](../scripts/m08_application_control_phase2d2_physical.py) pins exact native original, source/instruction/LOAD/manifest identities, prior physical original, eight consumed guards and all historical sources; exclusive ninth guard keyed to native hash, shared cold UART/PTY/readback/numeric timing flow. Five new [tests](../tests/test_m08_application_control_phase2d2_physical.py) cover wrong original, separate guard, source extent, single RX delta, missing/changed prior guard. Functional revision 2c646443cfd6691bab6ba81c2c53244b02a9754a; exact CI required. No additional native rebuild or separate packaging step. No physical access by assistant.

## Owner commands

Board off. Preserve all eight guards/originals, clean/conflict-free branch and exact functional CI green.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase2d2*.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
python3 scripts/m08_m085_startup_physical_session.py --check-xsdb
python3 scripts/m08_application_control_phase2d2_physical.py --verify-only
```

Expected eleven focused tests, offline XSDB smoke and NPS1_TRACK_A_FULL1024_PHASE2D2_OBR_ONLY_EXACT_PACKAGE_OFFLINE_PASS. Stop on refusal. Only after all pass, cold JTAG mode with jumper changes unpowered, exclusive UART, functioning cooling and supervision; explicit approval for new one-shot only.

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_control_phase2d2_physical_XXXXXXXX")"
python3 scripts/m08_application_control_phase2d2_physical.py --run-phase2d2-full1024 --approve-cold-nps1 --out "$OUT" --uart /dev/ttyUSB1
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_control_phase2d2_physical.tar.gz"
cat "$OUT/receipt/application_session_result.json"
cat "$OUT/receipt/control_snapshot_review.json"
echo "$OUT"
```

Expected NPS1_TRACK_A_FULL1024_PHASE2D2_OBR_ONLY_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Power off at completion/fault/hang/cooling issue. No automatic retry, guard removal or post-release debugger. Upload original even if failed, or terminal refusal if no receipt. Independently review result, then prioritize [scaled Track B baseline and Phase 3 sequence](M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md) over more speculative micro-optimization. No milestone transition or Track B hardware release yet.
