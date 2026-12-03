# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-03, America/Denver.  
**Session mode:** Development; specialized source increment implemented and actual real RTL CI passed. Owner-local targeted verification and any outstanding functional CI status remain to be checked before transition.  
**Repository:** `Xtimetraveler-Prime/Thesis`  
**Project:** `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95) open, draft, unmerged. Preserve earlier PRs #93/#94.  
**Inspected HEAD / last functional revision:** `5522cbcc1c718ef4d02488d0f1d98ffaf286a692` (parent of this checkpoint).  
**Current milestone:** M08.5.2 — workload-specialized neural execution; general and specialized PC/RTL source verified in actual Icarus CI, specialized owner-local replay pending.  
**Next milestone:** M08.5.3 — performance-oriented memory hierarchy and scheduler, after reviewing this checkpoint's verification.

### Objective and completed work

The owner-approved direction is a performance-first accelerator, not a new Loihi emulator. The [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) defines the frozen workloads and general/specialized execution. This increment adds the [full-decay PC model](../src/neuromorphic_accelerator_v1/m08_application_full_decay.py) and [parameterized parallel RTL tile](../rtl/m08/m08_application_full_decay_tile.v) with actual fresh neuron-record admission, signed64 input, exact signed24 observable voltage and strict role-specific threshold, frame/tick identity, retained five-bit counts, sticky fault and atomic tile publication. The tile needs no previous voltage/current fetch. Six seven-lane tiles were simulated, not selected as final physical geometry. The testbench derives readout currents from actual prior specialized RTL spikes and separately compares unchanged general arithmetic and independent frozen scalar/compact oracle. The general signed24 page engine and accepted signed16 physical baselines are unchanged. See [technical record](../docs/M08_5_2_FULL_DECAY_SOURCE_2026_12_03.md) for architecture tradeoffs, tests and limits.

### Verification and acceptance

| Boundary | Revision / run / original reference | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| PC/source | `5522cbcc1c718ef4d02488d0f1d98ffaf286a692`, [actual PR job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/47137514609/job/144363576418) | PASS — scalar extremes/admission and three synthetic Track A frames, both host and event CSR modes, independent general/compact oracle comparison | Original trained model/pixel comparison remains unconfirmed |
| Actual RTL simulation | Same PR job and [push job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/47137490343/job/144363479648), real Icarus 12.0 | PASS — 104 ticks, 4,368 lane updates, 17 negative cases, comparison to general RTL and independent oracle; three synthetic frames plus wide-current stress; both jobs 910 tests, one unrelated AArch64 cross-toolchain skip | Global scheduler, partial tile geometry, protected ingress and native implementation not yet integrated |
| GitHub Actions | Functional revision above | 18/18 workflows completed successfully; 0 not yet confirmed successful at checkpoint; both real RTL jobs completed successfully with logs independently read | Verify remaining workflows if any and actual docs-head status separately |
| Owner-local | General baseline `55e15f64eaa930732256e3d8d8b001cdc5fb3c5a` | OWNER REPORTED PASS for general phase; new specialization replay PENDING | Run only new targeted suite below; original trained model parity is separate |
| Native build / route | [Accepted Test4 original](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) and [native acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_AUTHORIZATION_2026_12_02.md) | ACCEPTED — original signed16 package only | Application native build NOT RUN |
| Physical hardware | [Test4 acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md), owner revision `3aeead9e7f5a1ca0bb75a56ea39e73e33fb03afc` | ACCEPTED — protected single-use DDR workload, 75 commands, 25 captures, 512 exact checks (128 host input, 384 PL neural), 63,744 sentinel bytes | Physical application inference NOT RUN; no new image release |
| Application / measurement | [Comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) | Synthetic parity only; no actual MNIST population accuracy, timing, throughput, measured traffic, resources or energy | M08.7 comparison |

### Outstanding issues and do-not-repeat constraints

- Owner-local original checkpoint and matched TRAIN-derived pixel pool were not accessible here; the prior original-model command remains unconfirmed. Validate actual deployment parameters and weights using the existing pinned inputs when relevant; no retraining, official TEST, or regeneration. The specialized PC/RTL synthetic suite is independent of these files.
- The tile admission uses actual fresh records, not authenticated deployment identity; epoch is local to the tile and reset, not a global secure lifecycle. Fault/commit is per tile, not whole-frame across tiles. No physical lane count, global tick scheduler, native timing or DDR layout selected. See [technical record](../docs/M08_5_2_FULL_DECAY_SOURCE_2026_12_03.md).
- Preserve the accepted Test4 original and consumed guard. Do not repeat Physical Tests 1–4, rebuild Test4, or rerun a standalone preflight solely to resume. No new physical run needed here. Use the standing bounded authorization only under [AGENTS.md](../AGENTS.md) and a reviewed exact new-package/cold-session gate; no warm rearm, post-release debugger access, unsafe free or automatic retry. No merge or branch change.

### Next concrete development task

**Goal:** verify the specialization checkpoint, then develop the M08.5.3 source scheduler/memory hierarchy for live prior-tick spikes and validated current ingress, if verification is clean.

**Relevant files:** [specialized RTL tile](../rtl/m08/m08_application_full_decay_tile.v), [general page RTL](../rtl/m08/m08_application_page24.v), [specialized regression](../tests/test_m08_application_full_decay.py), [technical record](../docs/M08_5_2_FULL_DECAY_SOURCE_2026_12_03.md), [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) and [roadmap](../roadmap.md).

**Implementation/verification sequence:** inspect exact functional CI and owner-local result; resolve any failures before advancing. After M08.5.2 source acceptance, develop a coherent scheduler increment for whole-tick admission/commit barriers and actual emitted-spike routing, including partial tiles/variable geometry, reset/epoch, malformed ingress and tile fault propagation. Keep counters and previous/current bitmaps on chip where beneficial, distinguish trace storage from live state, and preserve the general path. Reuse protected DDR transport and ownership only under validated bounds and appropriate later native integration; no automatic board launch. Do not impose seven-lane geometry or unnecessary per-tick state transfers on fast mode. Verify actual deployment admission before physical application use. Compare against independent scalar and existing general/specialized models.

**Acceptance / stop condition:** no progression on any failed specialization regression or unresolved CI failure; owner-local new-suite replay with actual Icarus marker. For the next scheduler increment require actual prior-tick routing, complete atomic publication/no partial commit on fault, exact numerical parity, and relevant negative tests. No native or physical performance claims from source.

### Owner-local verification

Linux VS Code, real `iverilog` and `vvp` required. Only the new targeted suite is requested now.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
# Confirm active branch above and no conflicting changes before pulling:
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_application_full_decay.py' -v
```

**Expected locally (observed independently in CI):** three tests OK, no skip, `M08_APPLICATION_FULL_DECAY_TILE_PASS frames=4 ticks=104 lane_updates=4368 negatives=17`. Stop on failure and preserve output; do not build or program hardware.

The prior [original model command](../docs/M08_APPLICATION_PIVOT_2026_12_02.md) is optional when checking existing original inputs, not a prerequisite to replay the synthetic suite. It currently checks the general PC modes only, not specialized RTL; do not imply an original-trained specialization pass. Original files and local environment remain unconfirmed.

### References for resumption

[AGENTS.md](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [technical record](../docs/M08_5_2_FULL_DECAY_SOURCE_2026_12_03.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md) and [stable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). Earlier checkpoint is recoverable from Git at `a568f278121cc4c26ef85811c703ad7114950890`; no new competing handoff. Preserve stable historical navigation below.

## Accepted engineering foundations

| Stage | Canonical documents |
| --- | --- |
| M01–M03 model, residency and oracle | [M01 options](../docs/M01_ARCHITECTURE_OPTIONS.md), [M02 LIF contract](../docs/M02_PROVISIONAL_LIF_CONTRACT.md), [M03 workload/measurement contract](../docs/M03_WORKLOAD_AND_MEASUREMENT_CONTRACT.md) |
| M04–M06 HLS/RTL and state residency | [M04 engine audit](../docs/M04_HLS_ENGINE_AUDIT.md), [M05 acceptance](../docs/M05_ACCEPTANCE_REVIEW_2026_11_09.md), [M06 acceptance](../docs/M06_ACCEPTANCE_REVIEW_2026_11_10.md), [G4 fault closure](../docs/M06_G4_DISCARD_RESTORE_ACCEPTED_CLOSEOUT_GATE_2026_11_10.md) |
| M07 cache/scheduler and model controls | [Acceptance](../docs/M07_ACCEPTANCE_REVIEW_2026_11_10.md), [prior-art configurations](../docs/M07_PRIOR_ART_CONFIGURATION_COMPARISON.md) |
| M08.1–4 physical bring-up and host paging | [Phased plan](../docs/M08_PHASED_HARDWARE_PLAN.md), [successful bitstream methods](../docs/M08_KV260_SUCCESSFUL_BITSTREAM_METHODS_2026_11_20.md), [raw FIFO physical](../docs/M08_D3D2E_OWNER_PHYSICAL_ACCEPTANCE_2026_11_20.md), [M08.4 accepted original](../docs/M08_4_FIRST_OWNER_PAGED_NEURAL_PHYSICAL_2026_11_20.md) |
| M08.5 protected real DDR | [Kernel ownership strategy](../docs/M08_5_KERNEL_DMA_OWNERSHIP_STRATEGY_2026_11_20.md), [secure authority](../docs/M08_5_SECURE_AUTHORITY_2026_11_30.md), [volatile boot and route acceptance](../docs/M08_5_VOLATILE_BOOT_AND_ROUTE_ACCEPTANCE_2026_11_30.md), [Test2 and provider](../docs/M08_5_PHYSICAL_TEST2_ACCEPTANCE_AND_TEST3_PROVIDER_2026_12_01.md), [Test3 accepted](../docs/M08_5_TEST3_PASS_TEST4_FULL_INFERENCE_2026_12_02.md), [Test4 full original acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) |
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
