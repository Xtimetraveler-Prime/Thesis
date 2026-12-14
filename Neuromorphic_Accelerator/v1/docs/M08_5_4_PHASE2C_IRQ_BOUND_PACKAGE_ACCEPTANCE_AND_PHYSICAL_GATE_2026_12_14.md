# M08.5.4 — Phase 2C singleton IPI0 bound package acceptance and physical gate

2026-12-14. Continuation of [native acceptance and package builder](M08_5_4_PHASE2C_IRQ_NATIVE_ACCEPTANCE_AND_BOUND_PACKAGE_2026_12_11.md) and the [accepted Phase 2B full1024 physical control](M08_5_4_PHASE2B_PMU_PHYSICAL_ACCEPTANCE_2026_12_11.md). The pinned-test provenance repair worked; preserve the earlier refused original.

## Independent package acceptance

Owner original `original_control_phase2c_irq_pack.tar.gz`, 76713262 B, SHA256 b2fc5b9a54e8c779c1d9ae9a52c275bcd7d0fdeac3478a712eb5b8cd98f31c0b. Safe tar scan 282 unique members, 248/248 ledger hashes verified. Owner revision b43ec1a8b3da6f65fbcbac39f83a8dbd8202b12a: 18/18 workflows passed; actual [PR C/RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49296224376/job/151676234762) 1131 tests, 1130 pass, one inherited skip; all four package tests, both expanded transient/immutable regression tests and actual 47/0 markers passed. Nested accepted Phase 2B package (SHA 146b6ca14dbbccc8a259fcbdcdf114f7338772f99b86cdeecd3e405dd5d07348) 240/240 ledger, nested IRQ native (SHA d701751716fd4a2b0a55e3b52069f613534d3fddbf1269eda8b89ba23cc6113a) 27/27 ledger. All 156 prior package source inputs byte-identical; all seven additional archived Git blobs matched exact owner tree independently. Total 163 inputs. Owner local build log actual compile/link exit=0; no PMU, FSBL, Linux or PL rebuild. Complete historical and current source checks re-executed locally by new physical gate; prior physical archive itself not uploaded this turn.

Binding SHA 8c188cb3bf3aaad572fcbd43927b59b46df8df369bfab848d15c7255f716a9dd independently reproduced by replacing only outer PMU SHA in canonical prior binding JSON. Header SHA b2a32b2dc7fdd1771fc753ee5523d8c31fb9833cdfa1a09ae0051188e388da53 exact substitution. Upstream source set unchanged; exactly one effective source file differs (binding header). Actual BL31 ELF 666112 B SHA 77c00389a5503f9b25609bdccf9007ee25e15a697e072d198fdc561f99578720, independent ELF64 AArch64 LOAD review: RX 0x1000/61440/flags5 SHA b5a4e37f8e4c8562c8789ef9ed73f428e1fbd0ec14d892b806c44ff7244ef8c3; RW 0x10000/126976/flags6 byte-identical prior. Both listings 10915 unique instruction words independently matched to file-backed/zero-filled ELF LOAD bytes, zero address/word differences. Exact 38 changed RX bytes, normalized full RX equals prior after descriptor at 0xd320 and same-size build timestamp; 192-byte boot table at 0xd230 identical. Only PMU ELF and BL31 RX payloads differ; PMU equals nested native candidate 879420 B SHA 4148ed6a52f5ff7d8b1843cce5c6c6b9e0f81808edb4d47cf4fd61ff082839c7. All eight payload hashes and sizes match manifest; bit and bound DT byte-identical. Six direct staging extents totaling 6595204 B unchanged. Runner SHA 6ca4e73a3c0c141471e4a193df194cb5c4ac599764528bdcaf1c135639682505, manifest SHA a00073bfc80013b6b4538e2e5de8d63d48515a86e321a6f35bb3f399c44d8570. Independently reproduced loader title and exactly two payload row substitutions; archived definitions-only Tcl and local tclsh execution PASS (no target access). All six archived guard digests match earlier recorded identities, including last Phase 2B guard 4a3b14f18d86420b141b185a1cea644c8b9c414f6b84e250c0fcb71d20f8a4c7. Accept exact package offline; no native rebuild. Physical timing not yet measured.

## Distinct matched physical gate

[New launcher](../scripts/m08_application_control_phase2c_irq_physical.py) pins reviewed original and exact Phase 2B physical baseline and six consumed guards, nested native/previous package, current/historical input bytes, full linked code/RX/RW, header, loader and all payloads. Distinct seventh guard keyed to package SHA, exclusive creation after quiet UART before first XSDB launch; same host flow as prior accepted Phase 2B, same UART-only after release, six DDR readbacks, full1024 numerical reference and timing review. Four [focused tests](../tests/test_m08_application_control_phase2c_irq_physical.py) cover wrong archive, exclusive distinct guard, input extent refusal, all six prior guard replay including missing/changed last guard. Initial functional revision dd780529bf5e5b55e93eb2029a437d9dd574839f: actual [push M08 host job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49297172873/job/151679547369) reported one new guard-replay fixture error (1135 tests, one error, two skips), because the returned prior guard dictionary was mutated on a successful validation before the next negative test. Fixed at c394b8652f45183b15b8613fcb8bad7fab8a89b9 by copying the prior mapping, requiring exactly five preceding guards and explicitly testing that the prior mapping is unchanged. No package, old source or guard changes. Verify exact corrected revision CI before physical operation. No board operation by assistant. Owner verification and explicit cold operator approval still required. No previous experiment replay or new build.

Matched Phase 2B baseline mean 247.622866 ms, median 247.603802 ms, P95 247.929210 ms, throughput 4.038368 images/s, 96 lifetime exchanges/LIVE, 109 LIVE/frame, population 10715136, IPI inclusive share 96.768% of service. Same frame order, frozen TRAIN validation data, numerical reference, workload and instrumentation; require exact 10240 counts and 1024 predictions and no RCU/lockup warning. Compare internal pending and inclusive IPI as well as service timing; do not attribute all pending time to PMU alone. Singleton prevalence and speedup not measured; single paired population per condition, not repeatability estimate. No 49-exchange deployment; no broader reuse or continuous invalidation claim.

## Owner local commands

Board off; clean/conflict-free branch, exact new functional CI green. No new native builds.
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase2c_irq_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
python3 scripts/m08_m085_startup_physical_session.py --check-xsdb
python3 scripts/m08_application_control_phase2c_irq_physical.py --verify-only
```
Expected four tests OK, offline XSDB smoke PASS and NPS1_TRACK_A_FULL1024_PHASE2C_IRQ_EXACT_PACKAGE_OFFLINE_PASS. Stop on any refusal. Only after all pass: cold JTAG mode (jumper changes unpowered), exclusive UART, functioning cooling, supervision; power on only for distinct run.
```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_control_phase2c_irq_physical_XXXXXXXX")"
python3 scripts/m08_application_control_phase2c_irq_physical.py --run-phase2c-irq-full1024 --approve-cold-nps1 --out "$OUT" --uart /dev/ttyUSB1
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_control_phase2c_irq_physical.tar.gz"
cat "$OUT/receipt/application_session_result.json"
cat "$OUT/receipt/control_snapshot_review.json"
echo "$OUT"
```
Expected NPS1_TRACK_A_FULL1024_PHASE2C_IRQ_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Power off on completion/fault/hang/cooling issue; no debugger after release, retry, guard removal or old test repeat. Upload original_control_phase2c_irq_physical.tar.gz even on failure; if refused before receipt exists share terminal refusal. Next independently audit numerical and timing results and decide subsequent optimization from measured costs.
