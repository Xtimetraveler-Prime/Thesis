# M08.5.5 — Full1024 native package acceptance and exact cold physical gate

2026-12-14 | PR #95 | native and pack owner revision `698d830180c3afc797343d2b8ce351ab2d2a5ec1` (18/18 CI PASS, M08 job 152092906164: 1267 tests, 1264 PASS/3 skipped, all nine new tests PASS).

Original native `~/Thesis_Evidence/M08/m08_track_b_full1024_tfa_native_cTTYjP35/original_application_track_b_full1024_tfa_native.tar.gz`, 72978616 B SHA `04ac62218d342a04860dda0c0ddc5d8670364dd5a91a86b349472f6676cd41d0`, 210/210 ledger, 244 safe unique members. Original pack `~/Thesis_Evidence/M08/m08_track_b_full1024_native_pack_rlLEe1vF/original_application_track_b_full1024_native_pack.tar.gz`, 77809810 B SHA `d2947c0227eeb33d93032bafaa42d672f62533acd85ab2ec0307c322ee46c901`, 163/163 ledger, 175 safe unique members. Exact nested native, Linux and physical originals verified; 135 overlapping Linux inputs match native, 137 native inputs match pack; four new path-specific Git blobs match exact owner revision. Actual native compile exit0, 96/96 witness positions PASS. Independent actual ELF extraction reconstructed both LOADs and 10584/10584 instruction words, unique binding descriptor offset45856 and boot table offset45616. ELF655192 B SHA `45e0cb92455e10525059d1ad4f8febe8ad694828f09561932e41f5374a81ac86`, inventory SHA `3dfa3a1c3bf697e1037187b36aa57cdc17e9b3fe67db2b244c3116e358a47a95`. All eight payloads verified; bound DT plus two zero bytes; actual loader diff from accepted pilot restricted to header, payload pins, frame/hex extent and UART timeout. Runner `25f75c6e980c1f932a035cd5b02c952a1442a430f8bf2fd7b86e508f06c3ab1e`, manifest `d0d71a134955ef3307071d859a0e8d473e733ce7106f9e5218258ae24cc3fdca`. Exact 104-byte XSDB smoke. No new native build needed.

[Full1024 physical gate](../scripts/m08_application_track_b_full1024_physical.py) replays exact pack/native and prior eleven guards, validates original scalar oracle SHA and pixel/order rows before release, stages only accepted device payloads. Existing one-shot cold JTAG flow, quiet exclusive UART and guard before XSDB, all six DDR readbacks, no post-release debugger access. UART limit 2MiB, timeout5400000ms, host backstop6000s, unchanged 5s/image and 96 exchanges/LIVE. [Population reviewer](../scripts/m08_application_track_b_full1024_uart_review.py) compares all 10240 counts and 1024 predictions against pinned independent original scalar rows, validates every frame ID, per-image 27/6984/3429/2665728 counters, trace0, monotonic nonoverlap and deadline. Capture 86016 B, 1344 hex lines. First1023 timing summary separate from untraced ordinal1023; original oracle copied only into host evidence after capture, never staged in device bundle. No TEST. Five focused regressions; new CI and owner local offline gate pending. Full physical acceptance separate; then selected ordinal1023 trace-enabled session.

## Owner-local commands

Board off, correct branch, fresh exact new CI and five tests:
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_full1024_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
ORACLE="$HOME/Thesis_Evidence/p08_b4_1_full1024_scalar_20261102T143900Z.json"
python3 scripts/m08_application_track_b_full1024_physical.py --verify-only --oracle "$ORACLE"
```
Expected M08_TRACK_B_FULL1024_EXACT_PACKAGE_OFFLINE_PASS, eleven prior guards and 9474692 staging bytes. Only after tests, exact CI, offline PASS: unpowered JTAG mode setup, functioning cooling, JTAG/UART connected, no competing UART clients, cold power-on and continuous supervision. One attempt:
```bash
PHYS_FULL="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_full1024_physical_XXXXXXXX")"
python3 scripts/m08_application_track_b_full1024_physical.py --run-full1024 --approve-cold-nps1 --oracle "$ORACLE" --out "$PHYS_FULL"
```
Power off on capture completion, fault, timeout or cooling issue. No retry. Preserve original and twelfth guard. Expected M08_TRACK_B_FULL1024_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED; send original archive and population_timing_summary.json, application_session_result.json. No physical operation by assistant, no merge or frozen twin change.
