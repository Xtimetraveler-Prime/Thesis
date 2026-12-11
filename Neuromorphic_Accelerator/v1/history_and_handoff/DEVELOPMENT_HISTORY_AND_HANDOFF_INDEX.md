# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-11, America/Denver.  
**Session mode:** Physical evidence review and documentation/handoff only; completed, no next functional task begun. Next conversation normal development if owner uses continuation prompt.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; preserve #93/#94. Owner worktree not observable.  
**Inspected pre-handoff HEAD / physical owner:** `f229f5e81916f009549363f6773d1501c4c5c0d2`  
**Last functional revision:** `47f28be060fd0b05e2125bdcc1d063bd1a880cc9`  
**Current milestone:** M08.5.4, six accepted full1024 physical Track A controls; Phase 2B exact-read optimization accepted. Track B not begun.  
**Next milestone:** Not authorized; continue M08.5.4 Phase 2C.

### Objective and completed work

[Phase 2B physical acceptance and matched measurements](../docs/M08_5_4_PHASE2B_PMU_PHYSICAL_ACCEPTANCE_2026_12_11.md): actual uploaded original 49246118 B, 203/203 ledger, eight exact payloads and six actual readbacks, independent signed64 reference and previous physical capture exact all 10240 counts/1024 predictions, all 1024 matched images faster, no RCU/lockup warnings. Mean 247.623 ms vs 286.067, median 247.604 vs 286.049 (-13.44%), P95 247.929 vs 286.338, throughput 4.038 vs 3.496 images/s (+15.53%), 1.155x speedup. Exchange mean 22.899 vs 26.572 us, pending 19.215 vs 22.827 us; 98.34% of saved mean latency in pending. Same 96 exchanges/LIVE, 109 LIVE/frame, 10715136 exchanges/service population, unchanged checks and FPGA. New optimized baseline still 96.77% service in IPI exchanges. Source evidence and all original hashes/guard identities in technical record; original pre-review flags retained.

### Verification and acceptance

| Boundary | Actual status |
| --- | --- |
| Exact physical owner | 18/18 CI PASS, [push RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48842697360/job/150186657041), [PR RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48842708367/job/150186697529), each 1113 PASS + one inherited skip, three physical gate tests PASS |
| Native optimized PMU/package | ACCEPTED offline at earlier revisions; actual direct-read native change, exact retained config, zero changed BL31 instructions; see linked native records |
| New physical | ACCEPTED for exact Track A population and matched host/EL3 timing; actual original independently read, old diagnostic original reopened; no separate owner local preflight transcript |
| Further optimization | NOT RUN; 49-exchange study source-only, transient readiness counterexample unresolved |
| This handoff | Documentation only, no code/native/physical work initiated |

### Outstanding issues and do-not-repeat constraints

- All six full1024 physical attempts accepted and consumed. Preserve originals, guard files and workspaces; no repeat to resume, no old PMU/BL31/Linux/PL rebuild, no automatic retry or new release inferred from this checkpoint. Current optimized physical original `~/Thesis_Evidence/M08/m08_control_phase2_pmu_physical_kSnepk15/original_control_phase2_pmu_physical.tar.gz` SHA 6827596600cb8ccb09c49673eca313d8267bd895fca8dac41fd31494222966e1; new consumed guard SHA 4a3b14f18d86420b141b185a1cea644c8b9c414f6b84e250c0fcb71d20f8a4c7. Prior exact artifacts/paths linked in technical records.
- Pending includes PMU processing, notification and local polling; not isolated PMU compute. Single matched run per configuration, no repeatability or independent profiler overhead claim, no global drain or generic reuse proof.
- No cached success or omitted observations without proof. Existing sticky invalidation for delivered PMU events does not prove every readiness transition detected before later authorization. Vendor writer/reset evidence incomplete (pm_config.c and external writers not established). Retain original thermal/error/watchdog actions, owner/bounds/deadlines/tokens/barriers/publication rules. Coalescing remains TEST ONLY. No TEST partition access, frozen twin changes or merge.

### Next concrete development task

**Goal:** Phase 2C, implement a source-only initialization-qualified lifetime/invalidation model and audit every observation proposed for elimination, using accepted exact-read PMU as baseline.  
**Relevant files:** [Phase 1A session contract](../docs/M08_5_4_CONTROL_PATH_AUDIT_AND_SESSION_CONTRACT_2026_12_11.md), [Phase 2A study](../docs/M08_5_4_CONTROL_SNAPSHOT_PHYSICAL_ACCEPTANCE_AND_PHASE2A_2026_12_11.md), [PMU readiness audit](../docs/M08_5_4_PHASE2B_PMU_READINESS_AUDIT_AND_NATIVE_GATE_2026_12_11.md), `firmware/boot/m085_test3_lifetime.h`, `firmware/tfa2025_2/m08_application_provider.h`, `scripts/m08_application_control_phase2.py`, `tests/m08_application_control_phase2_test.c`, actual retained optimized PMU and vendor sources, PS route/XMPU/PL authority paths.  
**Sequence:** inspect exact sources and accepted workspace evidence, classify static vs dynamic fields and writer/reset/IRQ ordering; request only missing read-only evidence from owner when required. Implement and test candidate qualification/invalidation with explicit transient fault, reset/lifetime loss, event ordering, transport/protocol, owner and publication boundary regressions. Do not assume prior 49-exchange model proves protection equivalence. Use exact current CI and relevant source tests, no vendor or physical work until justified by verified proof.  
**Acceptance / stop:** establish persistent ordered invalidation covering every omitted observation, or explicitly reject that reduction and keep full checks. No deployment of unproved study. Hypothetical 49 exchanges 130.309 ms (1.90x vs optimized baseline) is a sensitivity model only. Preserve all accepted results.

### Owner-local verification

Documentation-only checkpoint; pull and inspect, no new tests/builds required solely for this handoff:

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
```

Stop on branch divergence or uncommitted conflict, do not discard owner changes. Future source work uses the new increment's exact verification commands. No physical launch command in current handoff because the accepted attempt is consumed.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [architecture/comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [optimized physical acceptance](../docs/M08_5_4_PHASE2B_PMU_PHYSICAL_ACCEPTANCE_2026_12_11.md), [native PMU](../docs/M08_5_4_PHASE2B_PMU_NATIVE_ACCEPTANCE_AND_BOUND_PACKAGE_2026_12_11.md), [bound package](../docs/M08_5_4_PHASE2B_PMU_BOUND_PACKAGE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_11.md), [Phase 2A study and baseline](../docs/M08_5_4_CONTROL_SNAPSHOT_PHYSICAL_ACCEPTANCE_AND_PHASE2A_2026_12_11.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), [stable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). Previous checkpoint preserved in Git; no duplicate historical snapshot required.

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
