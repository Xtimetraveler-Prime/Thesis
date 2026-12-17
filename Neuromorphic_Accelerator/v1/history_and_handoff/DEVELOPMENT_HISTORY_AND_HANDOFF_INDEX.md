# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [native TF-A acceptance and capture oracle](../docs/M08_6_3C6_TRACK_A_TFA_ACCEPTANCE_AND_CAPTURE_ORACLE_2026_12_15.md), [capture acceptance and offline loader](../docs/M08_6_3C6_TRACK_A_CAPTURE_ACCEPTANCE_AND_LOADER_2026_12_15.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-17 America/Denver  
**Session mode:** M08.7.1 PC-only evidence/source audit; no source implementation, native build or physical release  
**Repository:** `Xtimetraveler-Prime/Thesis`  
**Project:** `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-phase3-lifetime`; [PR #96](https://github.com/Xtimetraveler-Prime/Thesis/pull/96) open/draft/unmerged; preserve #93–95  
**Inspected pre-audit HEAD:** `11502fa15eaebe67132888fb44d7c6df2e746a84`  
**Last physical release:** `566404127ba9186c86b0cca2873c95dfacfa81f5`  
**Last routed RTL revision:** `1e0d8cbe45bc350ab7446f461c94ce68bf738132`  
**Current milestone:** M08.7.1 ACTIVE — six-cell committed-record audit complete, raw ordinal reconciliation outstanding  
**Next milestone:** M08.7.2 attribution after audit disposition; M08.7.3–5, then M09

### Objective and completed work

[Matched evidence and timing boundary audit](../docs/M08_7_1_MATCHED_EVIDENCE_AND_TIMING_BOUNDARY_AUDIT_2026_12_17.md) pins models/pixels, six-cell service matrix, actual timer source cuts, trace/security/clock differences, resources/traffic, parameter couplings, recomputed descriptive summary ratios and a prioritized attribution/measurement plan. No new source, tests, build or hardware work. Existing Option A/B populations remain accepted. Compact A ordinary1023 and scaled A full1024 statistics and cross-option/twin ordinal pairs require the original raw captures; no inferred distributions or equal-security speedup. Original twin compact six-session evidence remains user-attested; scaled auth-once owner-attested synthesis. No raw archives mounted or located by project/library title search.

### Verification and acceptance

| Boundary | Status / outstanding |
| --- | --- |
| PC / source | Actual timing source, overlays, relevant tests/RTL and CI inspected at parent; aggregate arithmetic recomputed; no fresh raw reanalysis |
| CI | Parent 17/17 completed success (8 push/9 PR); [actual M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49940114232/job/153925656061) full discovery 2359 tests / 2356 pass / 3 skipped. New documentation commit CI must be checked separately |
| Native / physical | Unchanged accepted [Option B closeout](../docs/M08_6_4_TRACK_B_FULL1024_PHYSICAL_ACCEPTANCE_AND_CLOSEOUT_2026_12_16.md); vendor integrated simulation skipped by owner, not pass; no repeat |
| Owner local | Existing raw captures/sidecars and exact utilization receipts not accessible; see audit section 5 for exact identities |
| Measurement | Single-session descriptive ratios, unequal protection/trace and no new PL-only, bandwidth, energy or repeatability measurement |

### Outstanding issues and do-not-repeat

Preserve all 18 guards and original failures, frozen twin, weights, original TRAIN order and sealed TEST. No repeat of accepted runs/builds, no release/warm rearm/allocation free, retain96 LIVE exchanges. No merge/branch transition without owner direction. No parameterization or physical sweep in .1. Missing original data remain unavailable rather than zero.

### Next concrete development task

**Goal:** Finish M08.7.1 offline raw ordinal reconciliation using existing originals only, or explicitly record unavailable scope with owner acceptance. See [audit §5](../docs/M08_7_1_MATCHED_EVIDENCE_AND_TIMING_BOUNDARY_AUDIT_2026_12_17.md#5-missing-raw-records-and-smallest-next-evidence-action) for exact archive and sidecar pins. Check actual clocks, trace flags, numerical/ordinal identity, ordinary1023 vs full1024 nearest-rank summaries, span and descriptive paired differences. If original unavailable, retain matrix NA. Then M08.7.2 source-first protected Option B attribution following [audit §6](../docs/M08_7_1_MATCHED_EVIDENCE_AND_TIMING_BOUNDARY_AUDIT_2026_12_17.md#6-prioritized-proposed-m0872-increment-not-implemented), with exclusive/nested accounting, perturbation assessment and negative cases; no native or physical work until justified and exact gates. Keep all established safety and numerical boundaries.

### Owner-local verification

Documentation-only; no tests/builds/board operation needed to pull. From a clean/conflict-free checkout:

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
# If clean and not already on the verified branch:
git switch agent/neuromorphic-accelerator-v1-phase3-lifetime
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
git diff --check 11502fa15eaebe67132888fb44d7c6df2e746a84 HEAD
git diff --name-only 11502fa15eaebe67132888fb44d7c6df2e746a84 HEAD
# Read-only locate existing evidence, never create or consume a guard:
find "$HOME/Thesis_Evidence" -maxdepth 3 -type f \( -name 'original_control_phase2d2_physical.tar.gz' -o -name 'original_application_track_b_full1024_physical.tar.gz' -o -name 'original_option_b_population_physical.tar.gz' -o -name 'original_option_b_scaled_population_physical.tar.gz' -o -name 'p08_a3_2_pair*.json' -o -name 'p08_b45_perf_once_full1024_V2_verified_20261106T005213Z.json' \) -print
find "$HOME/Thesis_Evidence" -maxdepth 1 -type d -name 'p08_b45_perf_once_full1024_V2_physical_*' -print
```

Expected three documentation paths and no whitespace errors; stop on divergence/local conflicts or identity mismatch. Hash existing originals against the audit; supply existing pinned captures/reports or original archives if available, not fresh board outputs. See [stable continuation prompt](../development/templates/CONTINUATION_PROMPT.md).

### References for resumption

[Roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [M08.7.1 audit](../docs/M08_7_1_MATCHED_EVIDENCE_AND_TIMING_BOUNDARY_AUDIT_2026_12_17.md), [M08.7.4 plan](../docs/M08_7_DESIGN_SPACE_EXPERIMENT_PLAN_2026_12_16.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md).

## Accepted engineering foundations

| Stage | Canonical documents |
| --- | --- |
| M01–M03 model, residency and oracle | [M01 options](../docs/M01_ARCHITECTURE_OPTIONS.md), [M02 LIF contract](../docs/M02_PROVISIONAL_LIF_CONTRACT.md), [M03 workload/measurement contract](../docs/M03_WORKLOAD_AND_MEASUREMENT_CONTRACT.md) |
| M04–M06 HLS/RTL and state residency | [M04 engine audit](../docs/M04_HLS_ENGINE_AUDIT.md), [M05 acceptance](../docs/M05_ACCEPTANCE_REVIEW_2026_11_09.md), [M06 acceptance](../docs/M06_ACCEPTANCE_REVIEW_2026_11_10.md), [G4 fault closure](../docs/M06_G4_DISCARD_RESTORE_ACCEPTED_CLOSEOUT_GATE_2026_11_10.md) |
| M07 cache/scheduler and model controls | [Acceptance](../docs/M07_ACCEPTANCE_REVIEW_2026_11_10.md), [prior-art configurations](../docs/M07_PRIOR_ART_CONFIGURATION_COMPARISON.md) |
| M08.1–4 physical bring-up and host paging | [Phased plan](../docs/M08_PHASED_HARDWARE_PLAN.md), [successful bitstream methods](../docs/M08_KV260_SUCCESSFUL_BITSTREAM_METHODS_2026_11_20.md), [raw FIFO physical](../docs/M08_D3D2E_OWNER_PHYSICAL_ACCEPTANCE_2026_11_20.md), [M08.4 accepted original](../docs/M08_4_FIRST_OWNER_PAGED_NEURAL_PHYSICAL_2026_11_20.md) |
| M08.5 protected real DDR | [Kernel ownership strategy](../docs/M08_5_KERNEL_DMA_OWNERSHIP_STRATEGY_2026_11_20.md), [secure authority](../docs/M08_5_SECURE_AUTHORITY_2026_11_30.md), [volatile boot and route acceptance](../docs/M08_5_VOLATILE_BOOT_AND_ROUTE_ACCEPTANCE_2026_11_30.md), [Test2 and provider](../docs/M08_5_PHYSICAL_TEST2_ACCEPTANCE_AND_TEST3_PROVIDER_2026_12_01.md), [Test3 accepted](../docs/M08_5_TEST3_PASS_TEST4_FULL_INFERENCE_2026_12_02.md), [Test4 full original acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) |
| M08.5.4 physical MNIST | [One-image full trace](../docs/M08_5_4_TRACK_A_PHYSICAL_ACCEPTANCE_2026_12_10.md), [four-image full trace](../docs/M08_5_4_TRACK_A_POPULATION_2026_12_10.md), [accepted full1024 timed baseline](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md) |
| M08.5.5 scaled Track B | [Trace-one physical acceptance](../docs/M08_5_5_TRACK_B_TRACE1_PHYSICAL_ACCEPTANCE_2026_12_14.md), [distinct source/native geometry](../docs/M08_5_5_TRACK_B_NATIVE_GEOMETRY_SOURCE_2026_12_14.md) — one- and three-image scoped acceptance; full1024 pending |
| M08.6 Option B | [Compact full1024](../docs/M08_6_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_16.md), [scaled full1024 and closeout](../docs/M08_6_4_TRACK_B_FULL1024_PHYSICAL_ACCEPTANCE_AND_CLOSEOUT_2026_12_16.md) — both physically accepted |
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

Maintain the branch and PR identified in the Current handoff, preserve frozen v3 and prior draft PRs #93/#94/#95; no merge without owner approval. Use actual source reads and exact HEAD CI, report real results and give reproducible VS Code commands. Keep existing original owner files under `~/Thesis_Evidence/M08/` immutable, including failed receipts and consumed one-attempt guards. Only new, changed components require fresh native builds; do not rebuild or rerun accepted artifacts by default. For a changed application image, validate exact build inputs, native source/route/DRC/timing and payload compatibility before any board launch. Retain exact archive gate, one cold approved CLI attempt, exclusive UART/PTY, actual fan cooling and supervision, no post-release debugger access, power off on completion or failure. Do not require a free-text cooling observation or a repeated chat approval for already authorized future physical tests. No automatic retry, warm rearm, allocation free, flash or unproven DMA ownership. Existing single-use correctness does not prove global drain or general release. Changed memory geometry/protection must be separately reviewed. Historical specifics: [protected HP0 and cooling](../docs/M08_5_HP0_PROTECTION_AND_COOLING_2026_11_30.md), [Test4 native pack](../docs/M08_5_TEST4_FULL_NATIVE_PACK_2026_12_02.md), [physical authorization history](../docs/M08_5_TEST4_FULL_PHYSICAL_AUTHORIZATION_2026_12_02.md).

## Historical handoffs and archive

- [Pre-Nov 20 full chronology](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_11_20.md) — original chronology preserved, with relative links repaired during relocation; exact original revision linked.
- [Nov 20–Dec 2 pre-cleanup roadmap snapshot](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_12_02.md) — entire displaced roadmap, including native reports, chronology, SHA records and old pending instructions; link destinations rebased, original Git revision linked.
- [Consolidated Nov 20 handoff](M08_NEXT_CHAT_HANDOFF_CONSOLIDATED_2026_11_20.md), [Nov 21](M08_5_NEXT_CHAT_HANDOFF_2026_11_21.md), [Nov 29](M08_5_NEXT_CHAT_HANDOFF_2026_11_29.md), [Nov 30 boot](M08_5_NEXT_CHAT_HANDOFF_BOOT_INTEGRATION_2026_11_30.md), [Nov 30 physical CSR](M08_5_NEXT_CHAT_HANDOFF_PHYSICAL_CSR_2026_11_30.md), [Dec 1 qualification](M08_5_NEXT_CHAT_HANDOFF_QUALIFIED_COMMISSIONING_2026_12_01.md), [Dec 1 first fault](M08_5_NEXT_CHAT_HANDOFF_TEST3_FIRST_FAULT_2026_12_01.md) — historical context only.
- [Previous README snapshot](archive/README_CHRONICLE_THROUGH_2026_12_02.md) — preserved complete pre-cleanup introduction, old task/status banners, links and verification instructions. The [current README](../README.md) is now a human-facing project introduction; the roadmap remains the current status authority.

The index is selective, not an exhaustive replacement for the hundreds of detailed documents. All existing documents and original evidence remain unchanged. The archive retains any older unique context not captured in this navigation table.
