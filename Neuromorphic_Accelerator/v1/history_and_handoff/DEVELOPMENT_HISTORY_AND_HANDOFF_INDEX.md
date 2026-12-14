# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-14, America/Denver.  
**Session mode:** Development; source-only Track B increment, no vendor/physical operation.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), verified open/draft/unmerged; preserve stacked #93/#94.  
**Inspected pre-handoff HEAD / last functional revision:** `31b94ab8d76563c1ec13c0176015da2bbf98aa0b` (session-start HEAD `d04b4940d1905d735d60347a581663879ee75d8d`; checkpoint-only successor)  
**Current milestone:** M08.5.5 ACTIVE — Option A Track B scaled C/RTL synthetic regression previously passed; frozen weight digest serializer corrected; new exact-head CI and exact trained owner parity pending; no physical admission. M08.5.4 ACCEPTED/closed.  
**Next milestone:** Phase 3 hardware-assisted lifetime study after scaled baseline, then M08.6, per approved sequence.

### Objective and completed work

[New technical record and exact owner commands](../docs/M08_5_5_TRACK_B_SOURCE_ADMISSION_2026_12_14.md): original B2.4 checkpoint/freeze, 1024 TRAIN-derived pixel pool and comparison-only oracle pinned; signed24/full-decay admission, actual exported weight digest, signed64 sum bounds, general eight-lane NAP1 source geometry (127 groups, last group two, window 97536 B), scaled actual C/RTL regression and sticky-fault backend cases, separate owner-only one/three-image parity. Chose general paged path because original compact packed format cannot scale directly. Original two-file source increment left RTL and physical artifacts unchanged. Follow-up audit found the accelerator's B2.1 digest omitted the actual dimension/label tag bytes. Corrected the accelerator serializer and added fixed known-answer, reshape and sign regression; original pins and frozen reference unchanged. See the follow-up section of the same technical record.

### Verification and acceptance

| Boundary | Revision / evidence | Actual status / outstanding |
| --- | --- | --- |
| Previous compact PC/C/RTL | Functional `2c646443cfd6691bab6ba81c2c53244b02a9754a`; physical owner `6af99283fa195599b36e3d7632f21706874f8e1a` | Previously accepted 18/18 push/PR each; [owner real C/RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49311348781/job/151729443661) 1156 passed/1 skip; not repeated for resumption |
| New source and actual RTL | `615a7d170fd1a30075148cf12fba7467d1882908`; [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49319506186), [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49319536724) | Both real C/RTL jobs PASS, actual logs each 1161 passed/2 skips (including owner-only), all five new runnable tests passed, 78 ticks/78780 updates; final functional-SHA CI 18/18 success. Assistant local checkout/simulator unavailable |
| Digest serialization correction | `31b94ab8d76563c1ec13c0176015da2bbf98aa0b` | Isolated Python old/new known-answer and reshape checks PASS; repository regression and exact published-head CI not yet observed; no trained weights accessed |
| Exact original Track B | [source admission](../docs/M08_5_5_TRACK_B_SOURCE_ADMISSION_2026_12_14.md) | Original assets owner-local; admission and trained parity NOT RUN; synthetic tests do not prove trained parity |
| Native and physical Track B | distinct geometry required | NOT RUN / NOT AUTHORIZED; no inherited compact binding or timing |
| Prior physical baseline | [Phase 2D.2 acceptance](../docs/M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md) | Ninth compact full1024 control accepted: mean239.938720 ms, median239.877284 ms, P95 240.522856 ms, 4.167698 images/s; 10240 counts/1024 predictions, six DDR readbacks. Keep all nine consumed guards |
| Phase 3 | [qualification study](../docs/M08_5_4_PHASE2C_LIFETIME_QUALIFICATION_2026_12_11.md) | source study only; no replacement proof, 49 exchanges remains test-only |

### Outstanding issues and do-not-repeat constraints

- Preserve original nine compact controls and guards; do not invoke Phase 2D.2 launcher again or repeat accepted native builds. Keep 96 lifetime exchanges; no warm reuse or 49-exchange deployment. No TEST access, frozen twin changes or merge.
- General paged layout is source-only, not native geometry/route admission. Exact binding, DDR/image bounds, deadlines, protection, timing/DRC and new physical gates still required. No speedup inferred from compact measurements.
- Original frozen B2.4 assets/full1024 pool/oracle were not accessible to assistant; owner exact-source and C/RTL verification pending. The previous serializer would reject the frozen weight digest; pull the correction before owner admission. Owner checkout dirtiness unknown. If missing, locate originals or stop; never substitute synthetic data or regenerate an accepted original.

### Next concrete development task

**Goal:** Complete exact trained source and C/RTL admission, then qualify distinct scaled native geometry at source level before any vendor build or board operation.  
**Relevant files:** [new admission tool](../scripts/m08_application_track_b_source.py), [new tests](../tests/test_m08_application_track_b_source.py), [native runtime](../kernel/m08_application_native.h), [static owner](../kernel/m08_application_static_owner.c), [provider](../firmware/tfa2025_2/m08_application_provider.h), [general bulk transport](../rtl/m08/m08_application_bulk_transport.v), [native top](../rtl/m08/m08_application_native_pspl_top.v).  
**Sequence:** check corrected exact-head CI/logs and targeted digest regression; run owner admission and one trace-on/three trace-off original validation frames, compare actual C/RTL against independent scalar plus original counts/predictions. After acceptance, implement distinct scaled top/binding and source audit of exact DDR allocation, image sizes, deadlines and protection; do not edit pinned Track A accepted sources.  
**Acceptance / stop:** no native or physical release from this checkpoint. On missing originals, mismatch or failure, stop and diagnose that boundary. Later one/few-image physical before full1024; compare first1023 ordinary ordinal timing frames against twin authenticate-once median7225.137459 ms, separately report final trace and all1024 numerical frames; disclose timer/security boundaries. Phase 3 and M08.6 follow scaled baseline.

### Owner-local verification

Exact shell commands, original paths/pins, prerequisites and success markers are in [new technical record](../docs/M08_5_5_TRACK_B_SOURCE_ADMISSION_2026_12_14.md#owner-local-verification-new-work-only). Pull only the verified current branch, preserve local changes, keep KV260 off. Six runnable tests including the digest known-answer regression plus one expected owner-assets skip; then run the opt-in original asset gate. No accepted physical or native repeat.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [approved sequence](../docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md), [new technical record](../docs/M08_5_5_TRACK_B_SOURCE_ADMISSION_2026_12_14.md), [prior Phase 2D.2 acceptance](../docs/M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Previous checkpoint is preserved in Git history; its task queue is superseded.

## Accepted engineering foundations

| Stage | Canonical documents |
| --- | --- |
| M01–M03 model, residency and oracle | [M01 options](../docs/M01_ARCHITECTURE_OPTIONS.md), [M02 LIF contract](../docs/M02_PROVISIONAL_LIF_CONTRACT.md), [M03 workload/measurement contract](../docs/M03_WORKLOAD_AND_MEASUREMENT_CONTRACT.md) |
| M04–M06 HLS/RTL and state residency | [M04 engine audit](../docs/M04_HLS_ENGINE_AUDIT.md), [M05 acceptance](../docs/M05_ACCEPTANCE_REVIEW_2026_11_09.md), [M06 acceptance](../docs/M06_ACCEPTANCE_REVIEW_2026_11_10.md), [G4 fault closure](../docs/M06_G4_DISCARD_RESTORE_ACCEPTED_CLOSEOUT_GATE_2026_11_10.md) |
| M07 cache/scheduler and model controls | [Acceptance](../docs/M07_ACCEPTANCE_REVIEW_2026_11_10.md), [prior-art configurations](../docs/M07_PRIOR_ART_CONFIGURATION_COMPARISON.md) |
| M08.1–4 physical bring-up and host paging | [Phased plan](../docs/M08_PHASED_HARDWARE_PLAN.md), [successful bitstream methods](../docs/M08_KV260_SUCCESSFUL_BITSTREAM_METHODS_2026_11_20.md), [raw FIFO physical](../docs/M08_D3D2E_OWNER_PHYSICAL_ACCEPTANCE_2026_11_20.md), [M08.4 accepted original](../docs/M08_4_FIRST_OWNER_PAGED_NEURAL_PHYSICAL_2026_11_20.md) |
| M08.5 protected real DDR | [Kernel ownership strategy](../docs/M08_5_KERNEL_DMA_OWNERSHIP_STRATEGY_2026_11_20.md), [secure authority](../docs/M08_5_SECURE_AUTHORITY_2026_11_30.md), [volatile boot and route acceptance](../docs/M08_5_VOLATILE_BOOT_AND_ROUTE_ACCEPTANCE_2026_11_30.md), [Test2 and provider](../docs/M08_5_PHYSICAL_TEST2_ACCEPTANCE_AND_TEST3_PROVIDER_2026_12_01.md), [Test3 accepted](../docs/M08_5_TEST3_PASS_TEST4_FULL_INFERENCE_2026_12_02.md), [Test4 full original acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) |
| M08.5.4 physical MNIST | [One-image full trace](../docs/M08_5_4_TRACK_A_PHYSICAL_ACCEPTANCE_2026_12_10.md), [four-image full trace](../docs/M08_5_4_TRACK_A_POPULATION_2026_12_10.md), [accepted full1024 timed baseline](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md) |
| Measurement candidates | [Original six-cell experiment contract](../docs/M08_5_MATCHED_EXPERIMENT_CONTRACT.md), [activity baseline and passive monitor](../docs/M08_5_MEASUREMENT_BASELINE_2026_12_02.md). Source monitor test repaired at 643c86a, not deployed; detailed measurements deferred to M08.7 |

**Original Test4:** archive path and SHA256, 169/169 ledger, 135/135 source identities, 75 commands/25 captures, 71,936B, 512/512 and 63,744 sentinel checks are in its acceptance document. 128 input-current checks were host-coalesced, 384 neural checks PL-computed. Original recorded false pre-review flags are immutable; independent acceptance scoped to the tested retained single-use workload. Expected 19,200 DDR bytes are not measured traffic; 5,427,972 debugger staging bytes are not workload traffic. No new physical test is needed.

## Troubleshooting and lessons learned

Consult these exact records rather than reconstructing historical fixes from memory. Old commands are not new run authorization.

| Failure or issue | Diagnosis / repair | Detailed record |
| --- | --- | --- |
| Early Vivado topology / IP failures | Preserve actual BD/property/IP and native reports; inspect source graph rather than infer route validity | [M08 Vivado failure ledger](../docs/M08_2_VIVADO_FAILURE_LEDGER_2026_11_11.md), [M06 original SmartConnect functional xsim](../docs/M06_ORIGINAL_SMARTCONNECT_FUNCTIONAL_XSIM_2026_11_09.md) |
| Physical RCU stall / PS-PL problems | Read original exception, decoded overlay and clock/ownership findings before changing runtime path | [First RCU stall](../docs/M08_2B_3_FIRST_IDENTITY_RCU_STALL_INCIDENT_AND_FIX_PLAN_2026_11_12.md), [D2 containment](../docs/M08_D2_PS_PL_FAILURE_CONTAINMENT_DESIGN_REVIEW_2026_11_12.md), [original exception closure](../docs/M08_D2_ORIGINAL_EXCEPTION_CLOSURE_AND_PS_PL_RUNTIME_GAP_2026_11_12.md) |
| M08.4 auditor double-counted echoed Tcl marker | Exact standalone runtime marker match; re-audit same original, not board rerun | [M08.4 physical acceptance](../docs/M08_4_FIRST_OWNER_PAGED_NEURAL_PHYSICAL_2026_11_20.md) |
| Native BD preflight refused its own redirected stdout | Fix precise fresh-directory allowlist, preserve failed receipt | [Quarantined BD source](../docs/M08_5_PSPL_QUARANTINED_BD_SOURCE_2026_11_21.md), [Dec 2 archived roadmap](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_12_02.md) |
| DDR route timing failed | Staged local captures and registered snapshot/admission pipeline; inspect actual timing, not relaxed constraints | [Integrated route failure](../docs/M08_5_INTEGRATED_ROUTE_TIMING_FAILURE_2026_11_29.md), [pipelined refinement](../docs/M08_5_PIPELINED_SNAPSHOT_TIMING_REFINEMENT_2026_11_29.md), [staged admission](../docs/M08_5_STAGED_ADMISSION_TIMING_REFINEMENT_2026_11_29.md), [accepted route](../docs/M08_5_ROUTE_ACCEPT_CONSOLE_2026_11_30.md) |
| Boot ownership / missing PMU / protected startup | Exact native firmware/BSP/DT/route binding, fixed volatile handoff | [Boot firmware hardening](../docs/M08_5_BOOT_FIRMWARE_HARDENING_2026_11_30.md), [PMU resume](../docs/M08_5_PMU_RESUME_2026_11_30.md), [BL31 handoff](../docs/M08_5_FIRMWARE_RESUME_AND_BL31_2026_11_30.md), [startup reset qualification](../docs/M08_5_PHYSICAL_RESET_QUALIFICATION_2026_11_30.md) |
| Empty UART while waiting for stage | Competing readers; exclusive UART ownership and independent stage pointer vs marker diagnostics | [UART ownership](../docs/M08_5_STARTUP_UART_OWNERSHIP_2026_11_30.md) |
| XSDB rlwrap no /dev/tty or zero width | Private controlling PTY and nonzero geometry, offline smoke | [XSDB terminal correction](../docs/M08_5_STARTUP_XSDB_TERMINAL_2026_11_30.md) |
| Test3 fault before full DDR inference | First-fault diagnostic PMU/BL31; captured XMPU3 read permission violation; correct address register field placement (same intended region, no permission relaxation) | [Diagnostic original](../docs/M08_5_TEST3_DIAGNOSTIC_PHYSICAL_RESULT_2026_12_02.md), [XMPU correction](../docs/M08_5_TEST3_XMPU_ADDRESS_CORRECTION_2026_12_02.md), [physical pass](../docs/M08_5_TEST3_PASS_TEST4_FULL_INFERENCE_2026_12_02.md) |
| Test4 smoke/environment gate refused before reservation | Raw PTY log included ANSI/CRLF; pin actual byte digest and distinguish executable path, do not consume retry guard | [Test4 launcher and pre-reservation repair](../docs/M08_5_TEST4_FULL_PHYSICAL_AUTHORIZATION_2026_12_02.md) |
| Measurement test failed after STOP | Check snapshot before STOP; prior actual numerical path passed. Later CI passed. No physical instrumentation deployment | [Measurement baseline](../docs/M08_5_MEASUREMENT_BASELINE_2026_12_02.md), [application pivot](../docs/M08_APPLICATION_PIVOT_2026_12_02.md) |

## Development and physical workflow

Maintain the current branch and PR #95, preserve frozen v3 and prior draft PRs #93/#94; no merge without owner approval. Use actual source reads and exact HEAD CI, report real results and give reproducible VS Code commands. Keep existing original owner files under `~/Thesis_Evidence/M08/` immutable, including failed receipts and consumed one-attempt guards. Only new, changed components require fresh native builds; do not rebuild or rerun accepted artifacts by default. For a changed application image, validate exact build inputs, native source/route/DRC/timing and payload compatibility before any board launch. Retain exact archive gate, one cold approved CLI attempt, exclusive UART/PTY, actual fan cooling and supervision, no post-release debugger access, power off on completion or failure. Do not require a free-text cooling observation or a repeated chat approval for already authorized future physical tests. No automatic retry, warm rearm, allocation free, flash or unproven DMA ownership. Existing single-use correctness does not prove global drain or general release. Changed memory geometry/protection must be separately reviewed. Historical specifics: [protected HP0 and cooling](../docs/M08_5_HP0_PROTECTION_AND_COOLING_2026_11_30.md), [Test4 native pack](../docs/M08_5_TEST4_FULL_NATIVE_PACK_2026_12_02.md), [physical authorization history](../docs/M08_5_TEST4_FULL_PHYSICAL_AUTHORIZATION_2026_12_02.md).

## Historical handoffs and archive

- [Pre-Nov 20 full chronology](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_11_20.md) — original chronology preserved, with relative links repaired during relocation; exact original revision linked.
- [Nov 20–Dec 2 pre-cleanup roadmap snapshot](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_12_02.md) — entire displaced roadmap, including native reports, chronology, SHA records and old pending instructions; link destinations rebased, original Git revision linked.
- [Consolidated Nov 20 handoff](M08_NEXT_CHAT_HANDOFF_CONSOLIDATED_2026_11_20.md), [Nov 21](M08_5_NEXT_CHAT_HANDOFF_2026_11_21.md), [Nov 29](M08_5_NEXT_CHAT_HANDOFF_2026_11_29.md), [Nov 30 boot](M08_5_NEXT_CHAT_HANDOFF_BOOT_INTEGRATION_2026_11_30.md), [Nov 30 physical CSR](M08_5_NEXT_CHAT_HANDOFF_PHYSICAL_CSR_2026_11_30.md), [Dec 1 qualification](M08_5_NEXT_CHAT_HANDOFF_QUALIFIED_COMMISSIONING_2026_12_01.md), [Dec 1 first fault](M08_5_NEXT_CHAT_HANDOFF_TEST3_FIRST_FAULT_2026_12_01.md) — historical context only.
- [Previous README snapshot](archive/README_CHRONICLE_THROUGH_2026_12_02.md) — preserved complete pre-cleanup introduction, old task/status banners, links and verification instructions. The [current README](../README.md) is now a human-facing project introduction; the roadmap remains the current status authority.

The index is selective, not an exhaustive replacement for the hundreds of detailed documents. All existing documents and original evidence remain unchanged. The archive retains any older unique context not captured in this navigation table.
