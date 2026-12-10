# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-10, America/Denver.  
**Session mode:** Development resumed; exact-revision source CI verified, native export blocked on owner-local originals and Vivado. No physical launch.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), verified open/draft/unmerged; preserve #93/#94.  
**Inspected starting HEAD:** `a632e6a3fe8efbe479edb2a6fa5cdf88526d7405` (documentation checkpoint)  
**Last functional revision / pre-handoff HEAD:** `c783dd2ddc985619c9daefd3b34095c8eb815160`  
**Current milestone:** M08.5.3 active — one-image Track A native Linux/route accepted; offline exact export source implemented, native export and package integration pending.  
**Next milestone:** M08.5.4 physical Option A Track A only after exact new package gate.

### Objective and completed work

Implemented a distinct [NPS1 exact-checkpoint offline export candidate](../docs/M08_5_3_APPLICATION_NATIVE_EXPORT_2026_12_10.md) with runner, Tcl and source validation tests. It requires the original accepted route and Linux archives, owner-local DCP and archived project pins, copies the project, checks relocation and native route reports, then exports bitstream and fixed XSA with embedded-bit and accepted HWH checks. No new synthesis/implementation, firmware or board action was run. Existing source and frozen models untouched. Subsequent review independently confirmed all four export source tests and exact functional/checkpoint CI; see [technical verification record](../docs/M08_5_3_APPLICATION_NATIVE_EXPORT_2026_12_10.md#exact-revision-ci-verification--2026-12-10). No functional edit in this review.

### Verification and acceptance

| Boundary | Revision / reference | Actual status | Outstanding work |
| --- | --- | --- | --- |
| Source | c783dd2, [targeted tests](../tests/test_m08_application_native_export.py) | Four source tests PASS in actual push and PR CI at both functional and inspected documentation revisions | Owner-local targeted replay |
| Actual RTL | a632e6a, [push job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48624845655/job/149432654617), [PR job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48624862361/job/149432714919) | Both 944 M08 tests, 943 PASS, one inherited cross-assembler skip; Icarus 12.0, unchanged RTL | No new RTL rerun required for export |
| GitHub Actions | c783dd2 and a632e6a | Both 18/18 PASS (9 push, 9 PR); targeted logs independently verified | Later documentation-only CI not yet assessed; no functional changes |
| Owner-local | [Native route record](../docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md) | Prior scheduler/bulk/NPC1/Python/NPS1 owner-reported PASS; new local export NOT RUN | Run targeted tests and offline export |
| Native Linux / FPGA | [Accepted originals](../docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md) | ACCEPTED offline Linux; 100 MHz native route +1.219/+0.015 ns, zero DRC/methodology; DCP itself not uploaded | Exact local DCP and project verification; native export pending |
| Physical / measurement | [Original Test4](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) | Accepted separate signed16 fixture only. NPS1 physical NOT RUN; no new application measurements | Exact package and later one-shot gate |

### Outstanding issues and do-not-repeat constraints

- No owner-local export receipt, original route/Linux archives, DCP/project or Vivado executable available in this session. If export already performed, supply its existing original archive rather than repeat. DCP and original project bytes owner-local; XPR historical hash unavailable. New export tests use synthetic files, not Vivado. Project relocation, XSA export compatibility and byte-identical embedded bit/HWH must be observed natively; a mismatch is a stop, not permission to weaken identity checks or reroute.
- Reuse original accepted Linux and 100 MHz route; no repeat Test4 or change to consumed guard. No change to frozen models or official TEST, no merge or physical release. New PS initialization/FSBL, final DT/console, TF-A/PMU, payload binding and protection/lifetime review still required.
- Route warnings and small positive hold margin are accepted within their original offline scope; see native record. No new physical master, ownership, drain, cooling or parity proof.

### Next concrete development task

**Goal:** obtain and review the exact offline bitstream/XSA export receipt, then integrate application-specific native boot/package sources.  
**Relevant files:** [export runner](../scripts/m08_application_native_export.py), [export Tcl](../scripts/m08_application_native_export.tcl), [application native staging](../scripts/m08_application_stage_native.py), [package input binding](../scripts/m08_application_prepare_inputs.py), [NPS1 service](../firmware/tfa2025_2/m08_application_custom_svc.c), [static Linux owner](../kernel/m08_application_static_owner.c).  
**Sequence:** exact functional and inspected checkpoint CI verified; run targeted owner source tests if not already done, perform offline export once on a copied exact route; review original archive, actual bit/XSA/PS handoff and ledger. Then build new PS initialization/FSBL, final DT and application TF-A/PMU and bind exact accepted Linux/payloads; review memory overlap, XMPU/master route and startup. No Test4 package reuse or hardware launch solely from export marker.  
**Acceptance / stop:** export marker is review-only; stop and retain any mismatch/failure receipt. Do not reroute or regenerate accepted Linux solely to recover export. Full M08.5.3 package gate still pending.

### Owner-local verification

Use exact commands in [export technical record](../docs/M08_5_3_APPLICATION_NATIVE_EXPORT_2026_12_10.md#owner-local-commands). Confirm active branch, pull fast-forward only, run `python3 -m unittest discover -s tests -p 'test_m08_application_native_export.py' -v` from project directory. Expected four tests OK (observed in CI, not yet on owner PC). After success, source Vivado 2025.2 settings and run the new offline exporter in a fresh M08 evidence directory, then provide original export archive and SHA. No native route/Linux rerun, no physical launch. Stop on any failed check; preserve original evidence.

### References for resumption

[AGENTS.md](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [native acceptance](../docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md), [export candidate](../docs/M08_5_3_APPLICATION_NATIVE_EXPORT_2026_12_10.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Prior checkpoint retained at a632e6a; no competing current entry.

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
