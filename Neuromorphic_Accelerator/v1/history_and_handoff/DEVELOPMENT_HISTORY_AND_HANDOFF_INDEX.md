# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-09, America/Denver.  
**Session mode:** Development; resident-state scheduler increment implemented and real RTL CI passed. Owner-local new regression pending.  
**Repository:** `Xtimetraveler-Prime/Thesis`  
**Project:** `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95) open, draft, unmerged. Preserve earlier PRs #93/#94.  
**Inspected HEAD / last functional revision:** `ea66d6be5e4e1117e11dc33b1f85b2fdae53687e` (parent of this checkpoint).  
**Current milestone:** M08.5.3 — performance-oriented memory hierarchy and scheduler; resident double-bank source scheduler PASS, protected application transport and native integration outstanding.  
**Next milestone:** M08.5.4 — physical Option A Track A, after M08.5.3 acceptance.

### Objective and completed work

Owner reported M08.5.2 local PASS on Dec 9; prior specialization functional and docs revisions had 18/18 CI success each. M08.5.2 is complete at its source boundary; no original trained model or native/physical inference claim. New [resident scheduler](../rtl/m08/m08_application_resident_scheduler.v) shares a configurable LANES-wide datapath across ordered groups, validates actual fresh profile records and signed64 current ingress identity/geometry, retains six live bits per neuron in double banks, optionally retains trace, and atomically publishes a whole-tick snapshot only after the last valid group. Synchronous reads use committed bank/tag; same-edge commit reads return old tag. Fault quarantines partial work, last committed snapshot stays available for diagnosis. Track A and larger synthetic Track B geometries exercised. The general page engine and prior specialized tile remain unchanged; this scheduler is specialized only, re-expresses the small combinational equations because the prior tile owns local counters. No prior voltage load, no mandatory per-tick DDR state traffic. See [technical record](../docs/M08_5_3_RESIDENT_SCHEDULER_2026_12_09.md) for scope, protocol, logical storage and verification.

### Verification and acceptance

| Boundary | Revision / run / original reference | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| Prior M08.5.2 | `5522cbcc1c718ef4d02488d0f1d98ffaf286a692`; docs `82216a013cde6a3a3dc63a57dd81eeeb8f2b1c83` | 18/18 each CI PASS, owner reported local PASS, raw log not supplied | Original trained checkpoint/pixels remain unconfirmed |
| PC/source | `ea66d6be5e4e1117e11dc33b1f85b2fdae53687e`, [actual push RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48335333461/job/148414695859) and [PR RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48335353652/job/148414771779) | PASS — independent frozen scalar and Track A compact oracle vectors; specialized PC counts | Actual original trained inputs not used |
| Actual RTL simulation | Same jobs, real Icarus 12.0, actual logs independently read | PASS — three configurations, 12 synthetic/stress frames, 312 ticks, 113,776 neuron updates, 8,736 groups, 58 negative cases; both M08 suites 913 tests, one unrelated AArch64 cross-toolchain skip | No native RAM mapping, transport, general profile scheduler or physical test |
| GitHub Actions | Functional revision above | 18/18 workflows completed successfully; both real RTL jobs passed | Verify remaining workflows if any and docs-head CI separately |
| Owner-local | New scheduler regression | PENDING | Run only targeted suite below |
| Native build/route | [Accepted Test4 native](../docs/M08_5_TEST4_FULL_PHYSICAL_AUTHORIZATION_2026_12_02.md) | Accepted signed16 package only | New application native build NOT RUN |
| Physical hardware | [Test4 acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md), owner revision `3aeead9e7f5a1ca0bb75a56ea39e73e33fb03afc` | ACCEPTED — protected single-use DDR workload, 75 commands, 25 captures, 512 checks (128 host input, 384 PL neural), 63,744 sentinel bytes | No physical application or new image authority |
| Application / measurement | [Comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) | Synthetic parity only; no actual population accuracy, speed, measured traffic, resource use or energy | M08.7 |

### Outstanding issues and do-not-repeat constraints

- Original trained model/pinned pixel pool remain owner-local and unconfirmed. No training, regeneration, official TEST or frozen twin edits. Current synthetic Track B geometry is not actual trained Track B.
- Pulse command interface is not AXI and does not authenticate model or host-provided sums. No DDR authority, native banking/port mapping, actual resource/timing or physical warm reuse. General signed24 reference remains available but not integrated into the new scheduler. Geometry is an elaboration-time candidate, no final lane count. Faulted snapshot is diagnostic only; reset is logical, not physical rearm authority.
- Preserve original Test4 and consumed guard. Do not repeat Tests 1–4, rebuild Test4 or perform another standalone preflight solely to resume. New native/physical work requires exact new package/route/ownership review and bounded cold one-shot workflow in [AGENTS.md](../AGENTS.md); no automatic retry, post-release debugger access or unsafe allocation release. No merge or branch change.

### Next concrete development task

**Goal:** after new scheduler replay, implement the versioned bounded application transfer/command adapter for Option A, retaining global snapshot semantics and minimizing per-group host MMIO. 

**Relevant files:** [resident scheduler](../rtl/m08/m08_application_resident_scheduler.v), [regression](../tests/test_m08_application_resident_scheduler.py), [technical record](../docs/M08_5_3_RESIDENT_SCHEDULER_2026_12_09.md), [retained page transport](../rtl/m08/m08_m085_axi128_retained_page_engine.v), [secure authority](../rtl/m08/m08_m085_secure_authority.v), [accepted Test4](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md).

**Implementation/verification sequence:** check exact CI and local targeted result. Define distinct versioned application transfer records with bounded group/frame/tick/profile identity, exact byte count and padding; support multi-record admission and bulk current staging where needed (16 fresh 32B records exceed a 256B transport page). Design host-side readback/ingress from actual committed prior spikes, not precomputed future outputs. Reuse reviewed protected transport and authority only after checking exact bounds, ownership and outstanding obligations; no arbitrary caller DDR addresses, no forced state paging. Exercise real protocol, malformed/stale records, late faults, abort/publication and end-to-end synthetic parity before any new native build. Keep general path and accepted signed16 originals unchanged. Avoid treating a 64KiB Test4 pool as generic application authorization.

**Acceptance / stop condition:** no progression on failed scheduler replay or unresolved CI failure. Adapter must demonstrate complete verified ingress and tagged committed readback, real RTL bus/command parity, fault containment and bounded address/layout checks. Native/physical gates remain distinct.

### Owner-local verification

Linux VS Code, real `iverilog` and `vvp` required. No repeat of accepted M08.5.2, native or board runs requested.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
# Confirm active branch and no conflicting local work before pulling:
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_application_resident_scheduler.py' -v
```

**Expected locally (observed in CI):** three tests OK; markers `M08_APPLICATION_RESIDENT_SCHEDULER_PASS` for hidden/lanes/trace 32/8/1 (4368 updates, 624 groups, 20 negatives), 32/3/0 (4368, 1456, 18), 1000/16/1 (105040, 6656, 20). Each four frames/104 ticks. Stop on failure; preserve output. No Vivado or board commands. The [original model command](../docs/M08_APPLICATION_PIVOT_2026_12_02.md) is separate and not a prerequisite to the synthetic suite.

### References for resumption

[AGENTS.md](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [technical record](../docs/M08_5_3_RESIDENT_SCHEDULER_2026_12_09.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), [stable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). Prior specialization checkpoint recoverable at `82216a013cde6a3a3dc63a57dd81eeeb8f2b1c83`; preserve stable historical navigation below.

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
