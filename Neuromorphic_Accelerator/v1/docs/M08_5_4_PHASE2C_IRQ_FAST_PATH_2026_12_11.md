# M08.5.4 — Phase 2C exact PMU source capture and singleton IPI0 optimization

2026-12-11. Continues [Phase 2C qualification](M08_5_4_PHASE2C_LIFETIME_QUALIFICATION_2026_12_11.md) and the [accepted exact-read physical baseline](M08_5_4_PHASE2B_PMU_PHYSICAL_ACCEPTANCE_2026_12_11.md). No native or physical operation by assistant.

## Independent owner source-capture review

Uploaded original phase2c_pmu_source_capture.tar.gz: 302566 B, SHA256 347aa7bfaf8efadd9743169644bf93cd634c4ad885a42770cb341e66c3e360eb. Independently read 160/160 unique regular safe members, 159/159 exact ledger hashes and complete file set; ledger SHA 7aaba22f31ff30a3106e57d7e65c1568985b6654461ba2d6cc0f52e9019bdf97. All 155 source members match complete captured manifest, manifest SHA 0219a83cd63519897b9c32ca8aa86959646f77b7ed6fddf74aaf7c64c1737dc3. Metadata references accepted native original b4f837b1a064eb7d6f398d8faef0c883cd2e255eb6f52724bd84fa41fdc1cb42 and optimized PMU ELF c6b37f2fd0fb144dae9cb44e6d6abf0ac64d8f8835da33b93eb19ea5c3ee860b. Original native archive and ELF not included in this capture, so independently verified capture consistency, not newly verified executable or equality of captured manifest to separately reopened native original. New native gate requires that exact byte equality before touching the idle workspace. Private source archive retained by owner, not committed.

Actual pm_config.c SHA 11d40d80beb2932d67e4bc49d639ffde4ef7cb5b43172f5bb7221d713f883cc0: lines 127–142 private initialized pmConfig and loaded-bit test; lines 641–727 PmConfigLoadObject, including set/clear at 717/722 (set precedes PmNodeInit, so loaded flag alone is not successful final initialization). Only direct call in captured C files is pm_core.c:1645, within the protected reviewed-config path; 2486/2538–2550 enforce one initial APU configuration attempt, deny other mutable PM APIs. EM-ready assignment xpfw_mod_em.c:144, common-ready xpfw_mod_common.c:142, overtemp registration xpfw_mod_overtemp.c:227. These establish restricted captured application writers, not immunity to PMU reset, memory corruption or external PS agents. Overtemperature readiness at lines 51–56 still evaluates three AMS registers; runtime mutation path present in conditional source, not enabled in accepted profile. Common task updates GGS5 at line 135; GGS6 and OCM fixed record remain live checks. No complete external PS/FSBL/TF-A/BSP writer or reset proof. Do not cache success. Captured xpfw_interrupts.c:221–243 table places IPI0 second, before later IRQs; :265–286 samples pending once, dispatches then ACKs each in order and pulses errors. xpfw_core.c:247–253 may exit before observer on failed read; xpfw_ipi_manager.c:140–147 replaces read-failure status with failure-response write status. Do not infer that every invalid input/loss becomes a sticky witness before authorization. That behavior is unchanged here, not newly accepted as universal safety. No 49-exchange deployment.

## Exact singleton IPI0 optimization

Selected narrow semantics-preserving optimization because removal of observations remains unsupported. [Source generator](../scripts/m08_application_control_phase2c_irq.py) requires exact archive and source hashes, inserts a single branch immediately after the existing IRQ_PENDING read. If and only if the snapshot is exactly IPI0, call the same XPfw_Ipi0Handler, write the same ACK mask, pulse the same XPfw_PulseErrorInt, and return. Original table and all mixed/unknown, zero-pending, not-ready and other interrupt paths unchanged. No altered handler, read count, acknowledgement, event order, readiness checks, protocol, timeout, or safety action. All 22 actual table masks are distinct single bits. This avoids generic table traversal on singleton snapshots (22 table tests replaced by one equality test; other cases gain one equality). No guarantee of singleton prevalence or faster native code; native LTO may already optimize some traversal. Incoming events after snapshot retain the original pulse/retrigger semantics, not proof of identical physical scheduling or atomicity.

Original full xpfw_interrupts.c SHA 87fac5ab29a629b4d5210646e710fe590bdc76ce4260a2a3fb46cdf2fb459323, candidate e263eef7fce766df66a70736e8dc079c2bd4bbde8a572a1cd2676c52b7a07927. Independently transformed actual uploaded bytes and compiled extracted actual old and new dispatcher/table with actual header masks using host cc -std=c11 -Wall -Wextra -Werror -O2; modeled handler/ACK/pulse/register callbacks. Actual run PASS: 8,388,608 ready snapshots (all 2^22 subsets with and without one additional non-table pending bit) plus one not-ready snapshot; identical ordered callback traces. Not a native MicroBlaze execution or proof of asynchronous timing. No benchmark gain yet. Prior 96-exchange and all 35 fixed final record reads remain unchanged.

[Native runner](../scripts/m08_application_control_phase2c_irq_native.py) replays exact source capture differential, accepted optimized native archive, matching complete manifest and compile DB/cache, retained exact PMU ELF and source inventory, verifies tracked runner and source identities. Only changes xpfw_interrupts.c in existing idle native workspace after preserving source and ELF. Uses existing Vitis 2025.2 build wrapper, checks actual changed object compile and link, same configuration and source extent with exactly one changed source, local RAM LOAD bounds and same entry, retained safety symbols, original/new disassembly and SHA-sealed receipt. No platform generation, prior build repeat, BL31 rebuild, loader or board. Native success marker is REVIEW ONLY; independent instruction/section/config/size review and benefit decision before outer binding. If refusal after modification preserve workspace and failure receipt; no retry or restore automatically.

Functional commits 3ad1043a5d37f843d4791a3de162b92a42a77a92 and fff780e134b5a8f0610d6b83ff527008f45da2ef. [Five focused tests](../tests/test_m08_application_control_phase2c_irq.py) cover exact input refusal, unique anchor/no deletion, table geometry, native build-log gate and manifest/build input equality. Actual independent host experiment above passed; no real native build yet. At initial inspection new exact CI pending ([push real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48850007796)). Prior docs HEAD 9f6eefe78ee7785a05ed2eef3fee93872614fa2a all 18 workflows SUCCESS; not inherited for changed source. Owner supplied capture, no separate owner test transcript. Current objective remains M08.5.4 Phase 2C; preserve full protection, no automatic Track B or physical transition.

## Owner-local verification and one distinct offline native build

Board off, retained workspace idle. Use original capture already collected; do not repeat capture or previous PMU build.

```bash
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase2c_irq.py' -v
BASE="$HOME/Thesis_Evidence/M08"
CAP="$(find "$BASE" -maxdepth 2 -type f -name phase2c_pmu_source_capture.tar.gz -exec sha256sum {} + | awk '$1=="347aa7bfaf8efadd9743169644bf93cd634c4ad885a42770cb341e66c3e360eb" {print substr($0,67)}')"
test -f "$CAP" && sha256sum "$CAP"
OUT="$(mktemp -d "$BASE/m08_control_phase2c_irq_source_XXXXXXXX")"
python3 scripts/m08_application_control_phase2c_irq.py --capture "$CAP" --out "$OUT"
cat "$OUT/result.json"
# Only after focused tests and exact functional CI green, source existing Vitis 2025.2 environment.
command -v vitis
NATIVE="$(mktemp -d "$BASE/m08_control_phase2c_irq_native_XXXXXXXX")"
python3 scripts/m08_application_control_phase2c_irq_native.py --capture "$CAP" --use-accepted-workspace --out "$NATIVE"
(cd "$NATIVE/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$NATIVE/original_control_phase2c_irq_native.tar.gz"
cat "$NATIVE/receipt/result.json"
echo "$NATIVE"
```

Expected five tests OK, M08_IRQ_FAST_DIFFERENTIAL_PASS ready_cases=8388608 not_ready_cases=1 and M08_PHASE2C_IRQ_SOURCE_ONLY. Native expected M08_PHASE2C_IRQ_NATIVE_REVIEW_ONLY if build and offline gates succeed. Preserve and share the new native original even if it fails. Stop on failure or drift. No physical authorization from this record. Next independently inspect actual MicroBlaze disassembly for meaningful fast path delta (including retained mixed-event dispatch), size/entry/config, then decide whether distinct matched binding is worthwhile; if no meaningful improvement pursue other exact control-path costs without dropping protection.
