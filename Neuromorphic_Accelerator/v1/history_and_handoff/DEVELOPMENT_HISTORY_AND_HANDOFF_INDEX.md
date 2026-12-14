# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-14, America/Denver.  
**Session mode:** Acceptance/documentation and handoff only in closing session; next chat resumes development.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; preserve stacked #93/#94.  
**Inspected pre-handoff HEAD:** `6af99283fa195599b36e3d7632f21706874f8e1a`  
**Last functional revision:** `2c646443cfd6691bab6ba81c2c53244b02a9754a`  
**Current milestone:** M08.5.5 active next objective (Option A Track B); source admission not started. M08.5.4 accepted/closed.  
**Next milestone:** Phase 3 source-level hardware-assisted lifetime study after scaled baseline, then M08.6; see approved sequence. No change of branch authorized in closing session.

### Objective and completed work

[Phase 2D.2 physical acceptance](../docs/M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md): ninth distinct full1024 compact Track A control, exact independent 10240 counts/1024 predictions, six DDR readbacks, same PL, no warnings; mean239.938720 ms, median239.877284 ms, P95 240.522856 ms, throughput4.167698 images/s; mean 2.232% lower vs Phase 2D.1, ~16.125% lower vs matched diagnostic baseline. IPI still 96.654% of service, 96 exchanges/LIVE. Original SHA ca269805dcfb4ca6d714ae9375549a2da80917fdb65048512603a46f5f77fd8e, 225/225 ledger. Ninth guard SHA 3b824a00ffc901a18d1ea0aff556356e75e34eaaf2200950d21c8ebc8ef3ef5a. Owner approves [scaled Track B / Phase 3 order](../docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md): establish Option A scaled baseline, compare against optimized frozen twin (median7225.137459 ms), investigate safe hardware-assisted lifetime enforcement, then move accumulation/routing into PL. No scaled implementation in closing chat.

### Verification and acceptance

| Boundary | Revision / evidence | Actual status / outstanding |
| --- | --- | --- |
| PC/source and real C/RTL | Functional `2c646443cfd6691bab6ba81c2c53244b02a9754a`; physical owner `6af99283fa195599b36e3d7632f21706874f8e1a` | 18/18 push/PR CI each; [owner actual real C/RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49311348781/job/151729443661) 1156 passed/1 inherited skip; all five newest gate tests pass |
| Native | [Phase 2D.2 native acceptance](../docs/M08_5_4_PHASE2D2_NATIVE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_14.md) | ACCEPTED scoped OBR-only BL31, exact binding/geometry/RW |
| Physical and application | [original Phase 2D.2 physical review](../docs/M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md) | ACCEPTED exact counts/predictions and matched timing; nine consumed controls, single run per configuration |
| M08.5.5 Track B | [source readiness audit and approved order](../docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md) | NOT IMPLEMENTED / NOT MEASURED; actual model assets owner-local, exact geometry/transport/native admission pending |
| Phase 3 | [lifetime qualification study](../docs/M08_5_4_PHASE2C_LIFETIME_QUALIFICATION_2026_12_11.md) | source study only; no replacement proof, 49 exchange experiment remains test-only |

### Outstanding issues and do-not-repeat constraints

- Preserve all nine consumed guards and originals; no old native or physical repeat, no modifying pinned accepted sources. Do not invoke the Phase 2D.2 launcher again. Prior Phase 2D.1 physical original not reopened in closing chat; comparison uses accepted aggregates. Owner checkout dirtiness unknown. No new functional source changes.
- 96 exchanges remain; no 49-exchange deployment or warm reuse. OBR-only admission is scoped to nonfaulting MMIO/documented ISR semantics; omitted ISR transaction cannot observe its own possible fault. Pending includes remote and local polling; no isolated PMU speed or across-run statistics. No frozen twin/TEST change or merge.
- General runtime/provider admit 1000 hidden but deployed 32/8 packed format and binding do not. General 8-lane 127-group geometry window97536 B; one packed page cannot hold 1010 result bytes. No scaled speedup inferred from compact results. Actual frozen B2.4 assets and full1024 input/oracle evidence must be identified and validated on owner PC; not supplied in closing chat. Native route, exact binding, DDR/image bounds, timing/deadlines and fresh physical gates required.

### Next concrete development task

**Goal:** M08.5.5 first coherent source-level Track B admission and parity increment, before any vendor build or board operation.  
**Relevant files:** [approved sequence](../docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [frozen B2.4 assets](../../../Loihi_Digital_Twin/v3/docs/P06_B2_4_FROZEN_TRAINED_CHECKPOINT_AND_DDR.md), [twin quantitative closeout](../../../Loihi_Digital_Twin/v3/docs/P08_B45_FULL1024_QUANTITATIVE_CLOSEOUT_AND_B46_HANDOFF_2026_11_05.md), [native runtime](../kernel/m08_application_native.h), [static owner](../kernel/m08_application_static_owner.c), [provider](../firmware/tfa2025_2/m08_application_provider.h), [bulk transport](../rtl/m08/m08_application_bulk_transport.v), [native top](../rtl/m08/m08_application_native_pspl_top.v), [input preparation](../scripts/m08_application_prepare_inputs.py), [Track A packed overlay](../scripts/m08_application_track_a_packed_live.py), [real C/RTL native tests](../tests/test_m08_application_native.py).  
**Implementation/verification sequence:** inspect original frozen Track B manifest/assets and full1024 TRAIN-derived pool and scalar oracle contract; implement exact source admission for hidden1000 with proven signed24/full-decay bounds, independently checkable 26-tick causal parity and general paged trace-off baseline (or justified independently tested multi-page transport). Start one then several frozen validation images; verify partial last group, reset, header/identity, invalid inputs, sticky fault/no publication, exact counts/predictions and selected full per-tick trace. Add real C/RTL and negative regression tests; do not rewrite pinned Track A sources. If owner-only frozen assets unavailable, implement and test source contract, report pending real-trained parity and provide exact owner commands, never substitute synthetic parity for original model.  
**Acceptance / stop:** new source-level tests and real C/RTL evidence plus original model admission/owner-local parity gate explicitly distinguished. No native or board release until separate geometry, timing/DRC, memory/deadline, protection and package review; no previous replay. Later scale one/few-image physical then full1024. Use same first1023 ordinary ordinal timing population as frozen twin and separately report final trace, all1024 numerical frames; report timer/security boundaries. Phase 3 and M08.6 follow scaled baseline.

### Owner-local verification

Closing increment is documentation only; no repeat tests, native rebuild or physical experiment. Pull/inspect if desired; next session provides exact new source tests after implementation.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
```

Confirm current branch and preserve any local changes. Keep KV260 off for source work. Original Phase 2D.2 archive path and hashes in [acceptance record](../docs/M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md); no re-upload needed solely for resumption.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [Phase 2D.2 acceptance](../docs/M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md), [approved scaled/Phase 3 sequence](../docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md), [Phase 2D.2 native](../docs/M08_5_4_PHASE2D2_NATIVE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_14.md), [lifetime study](../docs/M08_5_4_PHASE2C_LIFETIME_QUALIFICATION_2026_12_11.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Previous checkpoint is preserved in Git history; its operational commands are superseded.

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
