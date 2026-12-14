# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-14, America/Denver.  
**Session mode:** Development; Phase 2C singleton IRQ native accepted offline, matched package gate implemented.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; preserve #93/#94.  
**Inspected last functional revision:** `c23082837c2c5e09ad4e630bed800070a4cb5a69`  
**Current milestone:** M08.5.4 Phase 2C; six accepted full1024 Track A controls, Phase 2B exact-read PMU still physical baseline.  
**Next milestone:** Not authorized.

### Objective and completed work

[Phase 2C IRQ native acceptance and matched offline package](../docs/M08_5_4_PHASE2C_IRQ_NATIVE_ACCEPTANCE_AND_BOUND_PACKAGE_2026_12_11.md): owner native original SHA d701751716fd4a2b0a55e3b52069f613534d3fddbf1269eda8b89ba23cc6113a, 27/27 ledger; independently verified nested optimized native and full source capture, exact one-source delta, replayed C differential PASS, actual Vitis compile/link and all listed instruction words against ELF. Singleton path skips 22-entry loop; retains mixed fallback, ACK and pulse. New PMU SHA 4148ed6a52f5ff7d8b1843cce5c6c6b9e0f81808edb4d47cf4fd61ff082839c7, 879420 B, same entry and configuration. Accepted for offline binding only. New matched builder replays exact Phase 2B original/package and six consumed guards, changes only PMU and bound descriptor, requires zero BL31 instruction delta. No new native TF-A result yet.

### Verification and acceptance

| Boundary | Actual status |
| --- | --- |
| Owner exact revision `9cd8955899ec9bbe409dd9b92ec46e7bc4dae3ed` | 18/18 CI success; [PR real C/RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48850330031/job/150213719633) 1124 pass/1 inherited skip, all five IRQ tests |
| New native PMU | Actual Vitis build and independent evidence PASS, static path benefit; no measured latency gain |
| Current functional revision `09aa61779057e920cb9833ad190d4ba4069f7598` | New package tests/CI require exact revision verification; no native package build yet |
| Physical | Prior [Phase 2B acceptance](../docs/M08_5_4_PHASE2B_PMU_PHYSICAL_ACCEPTANCE_2026_12_11.md) unchanged; median 247.604 ms, 4.038 images/s; six consumed controls |

### Package preflight repair (2026-12-14)

Owner's valid 686-byte refusal archive (SHA256 f64c95ba0066636cc03031c1a4b5481565d9a58059f040c4d423f0fd7541b34b) stopped on `package source drift tests/m08_application_control_phase2_test.c` before build. Restored both exact historical pinned test blobs and moved expanded transient regression into new paths; no validator weakening. See [repair record](../docs/M08_5_4_PHASE2C_IRQ_NATIVE_ACCEPTANCE_AND_BOUND_PACKAGE_2026_12_11.md#2026-12-14--package-preflight-refusal-and-provenance-repair). Verify repair CI and expanded plus original tests before retry in a fresh directory. Preserve failed original; no PMU rebuild or physical replay.

### Outstanding issues and do-not-repeat constraints

- Preserve originals and all six guards; no accepted PMU build repeat, physical replay, new hardware access or guard consumption. Prior accepted Phase 2B original and guard identities in linked acceptance record. Prior package/physical bytes unavailable to assistant in current upload; owner gate requires exact replay. New binding/header hashes not yet observed.
- 96 exchanges remain mandatory; no 49-exchange deployment or cached success. No full external writer/reset proof, universal sticky invalidation, global drain or warm reuse. Singleton frequency and speedup unknown. Keep frozen workloads, TEST sealed, twin unchanged, no merge.

### Next concrete development task

**Goal:** verify matched offline package for the already accepted native IRQ PMU.  
**Relevant files:** [technical record and exact commands](../docs/M08_5_4_PHASE2C_IRQ_NATIVE_ACCEPTANCE_AND_BOUND_PACKAGE_2026_12_11.md), [offline package builder](../scripts/m08_application_control_phase2c_irq_pack.py), [tests](../tests/test_m08_application_control_phase2c_irq_pack.py).  
**Sequence:** verify exact new CI and local focused tests; one distinct TF-A binding-only native build, no new PMU build. Independently audit new original (actual binding, header, instruction/RX/RW delta, unchanged payloads/bit and guard replay). Then decide on distinct matched cold one-shot physical gate, not before.  
**Acceptance / stop:** review-only marker; preserve refusal evidence, no automatic retry or physical authorization. No speedup claim until matched measurement.

### Owner-local verification

Board off; exact branch fast-forward, no discarded owner changes. [Technical record commands](../docs/M08_5_4_PHASE2C_IRQ_NATIVE_ACCEPTANCE_AND_BOUND_PACKAGE_2026_12_11.md#owner-local-verification) include focused tests, fresh offline output, archive ledger and expected marker. Run the additional `python3 -m unittest discover -s tests -p 'test_m08_application_control_phase2*.py' -v` to exercise restored and expanded tests; expected nine IRQ-focused tests OK; M08_PHASE2C_IRQ_BOUND_PACKAGE_REVIEW_ONLY only on actual success. Upload original_control_phase2c_irq_pack.tar.gz even if refused.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [IRQ native acceptance/package](../docs/M08_5_4_PHASE2C_IRQ_NATIVE_ACCEPTANCE_AND_BOUND_PACKAGE_2026_12_11.md), [IRQ source optimization](../docs/M08_5_4_PHASE2C_IRQ_FAST_PATH_2026_12_11.md), [lifetime study](../docs/M08_5_4_PHASE2C_LIFETIME_QUALIFICATION_2026_12_11.md), [accepted physical baseline](../docs/M08_5_4_PHASE2B_PMU_PHYSICAL_ACCEPTANCE_2026_12_11.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Previous checkpoint preserved in Git.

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
