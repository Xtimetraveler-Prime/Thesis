# Phase 3B — retained PMU source and IRQ ordering audit

2026-12-15 | Phase 3A parent `c6e069d6486e88e2550ecc870a1c4b2012653469` | source-only; no hardware operation, no removed lifetime observations.

Owner pasted Phase 3A report truncated at the beginning (no local test transcript or differential summary); all 91 visible retain=true rows and final 43/48 counts, source identities, zero removals and source-only marker agree. Exact PR [M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49573740256/job/152645981758) PASS: six Phase 3A tests, 1294/1297 M08 and 2180/2183 full discovery (three skipped each), inherited M07 40 PASS. At inspection eight push and nine PR workflows successful; ninth push M08 run not returned.

The earlier [Phase 2C source capture review](M08_5_4_PHASE2C_IRQ_FAST_PATH_2026_12_11.md) and [native acceptance](M08_5_4_PHASE2C_IRQ_NATIVE_ACCEPTANCE_AND_BOUND_PACKAGE_2026_12_11.md) already collected exact 155 files and verified native IRQ delta. No recapture or rebuild. Existing 28,843,386-byte original `original_control_phase2c_irq_native.tar.gz`, SHA256 `d701751716fd4a2b0a55e3b52069f613534d3fddbf1269eda8b89ba23cc6113a`, contains the 302566-byte source capture, exact-read native original and nested Test3 original. This original is owner-local, not among current uploads. Previous source review established configuration loaded flag set before node init, EM/common/overtemp assignments, three live AMS reads, GGS5 writer and GGS6/OCM checks; IPI0 second in table, later pending callbacks, and payload read failure before observer. Previous review facts, not newly reopened vendor bytes.

[New audit](../scripts/m08_application_control_phase3_pmu_audit.py) reuses exact native admission to authenticate source capture/ELF/config/build records, reconstructs all three 155-source inventories for Track B retained Test3, intermediate exact-read, and Track A IRQ PMU. It admits only one source delta at each step (xpfw_mod_pm.c, xpfw_interrupts.c), verifies every manifest hash, then indexes candidate writer/read/reset/IRQ/AMS/GGS/OCM references with paths and line numbers. Lexical hits include declarations, reads, comments and macros; no exhaustive call graph or writer exclusion claim. Separate variant indices prevent line-number conflation. Actual mixed IRQ table order must agree across all three variants. Enumerate 21 mixed IPI0/other-bit cases (1 earlier callback, 20 later); hypothetical invalidation ordering, not 20 actual fault types. No guarantee of event timing, relevant fault classification, pending read-failure coverage, CDC, reset retention or atomic cut. All 96 exchanges retained.

Five new focused tests: bad-original refusal, full manifests/deltas, mixed IRQ order and rejection, lexical references, source drift refusal. Actual original replay and new CI pending. Next independently inspect existing native original and emitted source index; identify actual writer/clear/reset paths. If external paths remain unprovable, retain checks and prototype only bounded PL-local interlock with explicit clock/reset assumptions.

## Local verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase3*.py' -v
BASE="$HOME/Thesis_Evidence/M08"
NATIVE="$(find "$BASE" -maxdepth 2 -type f -name original_control_phase2c_irq_native.tar.gz -exec sha256sum {} + | awk '$1=="d701751716fd4a2b0a55e3b52069f613534d3fddbf1269eda8b89ba23cc6113a" {print substr($0,67)}')"
test -f "$NATIVE" && sha256sum "$NATIVE"
OUT="$(mktemp -d "$BASE/m08_control_phase3b_pmu_audit_XXXXXXXX")"
python3 scripts/m08_application_control_phase3_pmu_audit.py --native "$NATIVE" > "$OUT/report.json"
python3 -c 'import json,sys; r=json.load(open(sys.argv[1])); print(r["status"],r["source_files_each"],r["irq_order"]["earlier_callbacks"],r["irq_order"]["later_callbacks"],r["removed_observations_authorized"])' "$OUT/report.json"
echo "$NATIVE"
echo "$OUT/report.json"
```

Expected 11 tests OK, M08_PHASE3B_PMU_SOURCE_AUDIT_ONLY_KEEP_96 155 1 20 0. Upload existing IRQ native original (not a new build) and report.json, or refusal output. Preserve thirteen physical guards, frozen twin and sealed TEST.
