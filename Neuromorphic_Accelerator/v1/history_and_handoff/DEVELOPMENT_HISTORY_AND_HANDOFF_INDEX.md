# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-14, America/Denver.  
**Session mode:** Development; owner clock topology evidence received, exact archived timing coverage review implemented; actual BL31 result still pending; no assistant vendor run or physical operation.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; preserve stacked #93/#94.  
**Inspected session-start HEAD:** `69f1b176892b473ab73f44d01a1d6a750e928309`; **functional revision / pre-handoff HEAD:** `36d724a567982a8304d029091f6c60a0f0f8d4b2`.  
**Current milestone:** M08.5.5 ACTIVE — trained source/C/RTL, scaled source, disabled Linux, route, offline bit/XSA, baseline boot and protected FSBL binding owner PASS; general-ABI BL31 tests pass, actual native result not supplied; exact clock topology/coverage audit implemented. M08.5.4 closed.  
**Next milestone:** Phase 3 lifetime study after scaled baseline, then M08.6.

### Objective and completed work

[Current record](../docs/M08_5_5_TRACK_B_BL31_NATIVE_2026_12_14.md) pins actual protected FSBL/binding, compatibility-first general ABI 0x10000 with original bound PMU (not optimized compact IRQ image), exact 96-callback test and native BL31/payload inventory builder. [Clock review](../docs/M08_5_5_TRACK_B_CLOCK_REVIEW_2026_12_14.md) records reported single active PL0 domain, direct 128-bit AXI, zero failing timed endpoints, CDC scope limitation and new archive-only coverage audit. No prior native repeat or physical release.

### Verification and acceptance

| Boundary | Evidence | Actual status / outstanding |
| --- | --- | --- |
| Trained source/C/RTL and native geometry | [prior record](../docs/M08_5_5_TRACK_B_NATIVE_GEOMETRY_SOURCE_2026_12_14.md) | owner one trace-on/three trace-off PASS; both profiles staged; no replay |
| Scaled Linux | [Linux record](../docs/M08_5_5_TRACK_B_DISABLED_LINUX_2026_12_14.md) | owner disabled native Linux PASS; exact config/footprint checked locally |
| Route/export | [route record](../docs/M08_5_5_TRACK_B_NATIVE_ROUTE_2026_12_14.md), [export record](../docs/M08_5_5_TRACK_B_NATIVE_EXPORT_2026_12_14.md) | owner route +0.373/+0.016 ns, pulse +3.5 ns, zero DRC/methodology/routing errors; exact bit/XSA exported; 16150 LUTs, 9745 FF, zero BRAM/URAM/DSP; owner clock topology evidence consistent with PL0-only timed paths; CDC header only and timing coverage outstanding |
| Baseline boot inputs | [baseline record](../docs/M08_5_5_TRACK_B_BOOT_INPUTS_2026_12_14.md) | owner baseline linked, PS init identical, PM config compatible, DT created, no PMU rebuild |
| Protected FSBL binding | [protected record](../docs/M08_5_5_TRACK_B_PROTECTED_FSBL_2026_12_14.md), [current record](../docs/M08_5_5_TRACK_B_BL31_NATIVE_2026_12_14.md) | exact `a56de23b30a0e3cf185c999c8adcb5167d1cb1c9` CI 18/18, 1192 passed/2 skips; owner protected FSBL and binding PASS, no physical authority, original not opened by assistant |
| Scaled BL31 inventory | `69f1b176892b473ab73f44d01a1d6a750e928309` | actual regression job 1198 passed/2 skips, all six tests PASS; 17/18 workflows passed, one pending at review; no actual native result supplied |
| Clock topology/coverage | `36d724a567982a8304d029091f6c60a0f0f8d4b2`, [record](../docs/M08_5_5_TRACK_B_CLOCK_REVIEW_2026_12_14.md) | owner clock/interaction/interface evidence received, four tests implemented; archive-only review pending |
| Physical Track B | distinct exact native/boot/protection required | NOT AUTHORIZED |
| Prior physical baseline | [Phase 2D.2 acceptance](../docs/M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md) | ninth compact control accepted, nine guards retained |
| Phase 3 | [qualification study](../docs/M08_5_4_PHASE2C_LIFETIME_QUALIFICATION_2026_12_11.md) | source study only; 49 exchanges test-only |

### Outstanding issues and do-not-repeat constraints

- Preserve nine consumed guards, frozen twin, original TRAIN population and 96 lifetime exchanges; no TEST access, warm reuse, prior native/physical replay or merge.
- Keep all failed and successful originals and patched FSBL workspace; no successful native rebuild. General ABI and original protected PMU for pilot, no packed ABI or compact profiling overlay; no timing equivalence claim.
- CDC report header only; clock/interaction/interface evidence now supplied, check_timing coverage not yet established. Run archive-only review; no Vivado or reroute. Native BL31 actual build result not supplied; if already built share result, never rerun a completed build. Linked/loader/package review pending. No physical release.

### Next concrete development task

**Goal:** Complete read-only exact clock/coverage review and collect existing actual scaled BL31 native result, or execute once if not yet run.  
**Relevant files:** [clock audit](../scripts/m08_application_track_b_clock_review.py), [clock record](../docs/M08_5_5_TRACK_B_CLOCK_REVIEW_2026_12_14.md), [BL31 builder](../scripts/m08_application_track_b_tfa_native.py), [BL31 record](../docs/M08_5_5_TRACK_B_BL31_NATIVE_2026_12_14.md).  
**Sequence:** check new CI and four clock tests, owner archive-only clock coverage audit; six BL31 tests already passed in CI; collect actual BL31 result or run once if not built; review linked tables, LOADs and timing coverage; then distinct native package and one-shot cold pilot gate; one/few-image physical before full1024.  
**Stop:** no board, no boot or arm, no loader from native build; do not automatically repeat linked build on reviewer refusal. Compare first1023 ordinary frames and final trace separately against frozen twin after full parity.

### Owner-local verification

[Clock commands](../docs/M08_5_5_TRACK_B_CLOCK_REVIEW_2026_12_14.md#owner-local-commands), [BL31 commands](../docs/M08_5_5_TRACK_B_BL31_NATIVE_2026_12_14.md#owner-local-commands). Pull branch fast-forward, KV260 off. Share clock result/counts and archive SHA; share actual BL31 result/inventory/linked/lifetime and SHA if run. Preserve originals.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [approved sequence](../docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md), [current record](../docs/M08_5_5_TRACK_B_CLOCK_REVIEW_2026_12_14.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Previous checkpoint preserved in Git history.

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
