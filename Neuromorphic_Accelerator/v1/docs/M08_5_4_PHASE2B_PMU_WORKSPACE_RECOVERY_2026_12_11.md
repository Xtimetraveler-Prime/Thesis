# M08.5.4 — Phase 2B native workspace provenance refusal and recovery

2026-12-11. Continues [Phase 2B PMU readiness audit and native gate](M08_5_4_PHASE2B_PMU_READINESS_AUDIT_AND_NATIVE_GATE_2026_12_11.md). No new native compilation or physical operation performed by assistant.

## Original failure, not a failed compile

Owner uploaded original_control_phase2_pmu_native.tar.gz, 4153786 B SHA256 66675d470d35dddf902b623a7b85f3cf93a026530a50ea0d1075b40e0fe8216f. Independent safe tar scan: 8 unique members, 6/6 ledger entries verified (ledger SHA 254fcb95a9e0fe53eb04e6b3eafe1bb43dc0872ba250fe3d8bd254396a7a651d). Exact owner revision 5d1a7c9a9fbc54b0f805592e587f8a5de0c09b9b, 18/18 exact CI workflows PASS. Result INCOMPLETE, pmu_built=false, workspace_modified=false and all release/ARM/boot/loader/coalescing flags false. Error: PMU application sources differ: src/m085_test3_first_fault.h, src/xpfw_error_manager.c, src/xpfw_mod_pm.c, src/xpfw_xpu.c. Only six receipt files: owner revision, accepted original PMU, accepted PMU ELF, original disassembly, accepted input identities, result. No candidate compile log or executable; do not claim performance or a failed compiler. Original nested accepted PMU 35/35 ledger, nested earlier failure 48/48, exact accepted 876036 B ELF SHA 8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f rechecked. Actual accepted ELF LOAD alignment and entry checked independently, within accepted local RAM.

## Cause and recovery decision

The exact four reported source differences match the later [accepted first-fault diagnostic PMU native build](M08_5_TEST3_FIRST_FAULT_NATIVE_ACCEPTANCE_2026_12_01.md), which intentionally advanced the same retained Vitis workspace. This is a strong provenance match, not verification of the current owner-local files: the failed receipt lacks their actual hashes and current ELF. Prior accepted first-fault original is owner-local at ~/Thesis_Evidence/M08/m08_m085_test3_first_fault_pmu_native_ri2kN93u/original_test3_first_fault_pmu_native.tar.gz, 17631553 B SHA f8446829550b2941efa90d79d25166ba2d1a828ea39624cd27a7ce9d1207243b, accepted first-fault ELF SHA a375af1a00b7df200492ff831d7c54db05d347eac39885c6512da1923ef2534e. Not reuploaded or re-opened by assistant in this turn; full exact archive and workspace check must occur locally. Actual current Git first-fault patch script and header blobs match original owner 9b4c238e5a65ced711e3bd586f51b60c1e405c76 (88c1807e63d5590fcdf698a9614bee1429121ba2, fffb01b4f6f723134543650dfccc6a31f534d711).

Implemented explicit opt-in --allow-accepted-first-fault-workspace and read-only --verify-only in [native gate](../scripts/m08_application_control_phase2_pmu_native.py). Default original exact admission unchanged. Recovery permits only exact accepted 156-file first-fault manifest, exact first-fault ELF, complete pinned original ledger and identity, source transformation replay from original three C files, added header and unchanged build DB/cache/config; compares every current source hash and ELF. Does not admit arbitrary local changes. Before writes, seal provenance into new receipt: original failed Phase 2 attempt, exact accepted first-fault original, workspace hash manifest, four changed source bytes and first-fault executable. This preserves the diagnostic source/ELF, not an entire copy of the build workspace. Deliberately advances the shared Vitis workspace only with explicit flags; restore the original error manager and XPU source from exact historical bytes, remove only the exact diagnostic header, replace PM source with previously reviewed direct-read candidate. This returns the candidate to exact accepted *application* PMU behavior (not retaining first-fault instrumentation in the application benchmark). No vendor safety handler removed relative to the application baseline. Original 155-file source manifest plus one PM predicate change required after restoration, all three affected C translation units must actually compile and link. No replay of old baseline compile. Existing safety/config/entry/LOAD review retained. No physical operation, no coalescing, no weakened protection.

## Verification and next step

Two new focused tests cover exact baseline and known variant admission, unknown extra files and wrong ELF refusal, no write during admission, wrong archive refusal; existing four native gate and four Phase 2A tests retained. Exact functional revision 2819d0360d21d50eacf6e97a923fb83550c05885; [push RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48838701004) / [PR RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48838710658), initially pending. Full first-fault archive and native workspace available only owner-side, not tested end-to-end here. Existing failed archive retained; no build repeat since no compile began. Board off.

```bash
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase2*.py' -v
python3 scripts/m08_application_control_phase2_pmu_native.py --verify-only --allow-accepted-first-fault-workspace
```

Expected 10 tests OK and M08_PHASE2_PMU_WORKSPACE_OFFLINE_PASS (variant accepted_first_fault if matched; accepted_test3 also supported). If any refusal stop and share text, no changes. After exact CI and preflight PASS, Vitis 2025.2 environment:

```bash
command -v vitis
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_control_phase2_pmu_native_XXXXXXXX")"
python3 scripts/m08_application_control_phase2_pmu_native.py --use-accepted-workspace --allow-accepted-first-fault-workspace --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_control_phase2_pmu_native.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```

Expected M08_PHASE2_PMU_NATIVE_REVIEW_ONLY if actual compilation and review succeeds. Upload new original even if failure; retain both originals and workspace. If current workspace differs from known exact variant, do not hand-edit or auto-retry. Next independent native ELF/code review and decision on distinct package; Phase 2A exchange coalescing still test-only, initialization-qualified proof pending.
