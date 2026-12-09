# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-09, America/Denver.  
**Session mode:** Development; NAP1 bulk transfer/controller implemented and real RTL CI passed. Owner-local scheduler and new bulk replay not explicitly confirmed.  
**Repository:** `Xtimetraveler-Prime/Thesis`  
**Project:** `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95) open, draft, unmerged. Preserve earlier PRs #93/#94.  
**Inspected HEAD / last functional revision:** `0f44cade53315a9177469e69616d9d3b8b8c1482` (parent of this checkpoint).  
**Current milestone:** M08.5.3 — performance-oriented memory hierarchy and scheduler; resident double-bank scheduler and NAP1 bulk AXI source composition PASS; native application integration outstanding.  
**Next milestone:** M08.5.4 — physical Option A Track A, after M08.5.3 acceptance.

### Objective and completed work

Owner reported M08.5.2 local PASS Dec 9; M08.5.3 scheduler source CI PASS (owner authorized continuing but did not explicitly report scheduler local result). New [NAP1 bulk adapter](../rtl/m08/m08_application_bulk_transport.v) instantiates the unchanged [resident scheduler](../rtl/m08/m08_application_resident_scheduler.v) and [retained 256B AXI mover](../rtl/m08/m08_m085_axi128_retained_page_engine.v). The [host codec](../src/neuromorphic_accelerator_v1/m08_application_bulk_format.py) defines versioned generation/frame/tick/group/fragment/length records, geometry-dependent exact memory window and compact live/optional trace result decoding. A single command admits a frame or computes a tick, with ordered fragment/group reads, scheduler whole-tick commit, result write B and full readback equality before external token publication. No raw caller address, default deny, immutable aligned lease, sticky quarantine and retained AXI obligations on fault. No secure hardware owner proof: source owner/command inputs are not authenticated MMIO. DDR is transfer buffering rather than forced state paging; actual trained model/host runtime/native system still pending. See [technical record](../docs/M08_5_3_BULK_APPLICATION_TRANSPORT_2026_12_09.md).

### Verification and acceptance

| Boundary | Revision / run / original reference | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| M08.5.2 | `5522cbcc1c718ef4d02488d0f1d98ffaf286a692` | 18/18 CI PASS, owner reported local PASS | Original trained model/pixels remain unconfirmed |
| Resident scheduler | `ea66d6be5e4e1117e11dc33b1f85b2fdae53687e`; docs `dc218a0a73392cc81b2a6eb1bc62b197330f7470` | Both 18/18 CI PASS; 312 ticks, 113,776 updates, 58 negatives | Local replay not explicitly reported |
| Bulk source / actual RTL | `0f44cade53315a9177469e69616d9d3b8b8c1482`, [push job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48342360151/job/148440021101), [PR job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48342383322/job/148440097272) | PASS — real Icarus 12.0, all five new tests, four synthetic frames, 104 ticks, 29,536 updates, 108 commands, 4,996 reads, 2,430 writes (1,901,056 simulated AXI bytes), 27 negative cases plus separate default deny; both M08 jobs 918 tests, one inherited AArch64 cross-toolchain skip | Actual secure control/DDR binding, native integration and owner-local replay pending |
| GitHub Actions | Bulk functional revision above | 17/18 workflows completed successfully; 1 not yet confirmed successful; both real RTL job logs inspected | Verify remaining workflows if any and docs-head CI separately |
| Owner-local | New bulk regression | PENDING | Run targeted suite below |
| Native build/route | [Accepted Test4 native](../docs/M08_5_TEST4_FULL_PHYSICAL_AUTHORIZATION_2026_12_02.md) | Accepted signed16 package only | New application native build NOT RUN |
| Physical hardware | [Test4 acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md), owner revision `3aeead9e7f5a1ca0bb75a56ea39e73e33fb03afc` | ACCEPTED — protected single-use DDR workload, 75 commands, 25 captures, 512 checks (128 host input, 384 PL neural), 63,744 sentinel bytes | No physical application or new image authority |
| Application / measurement | [Comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) | Synthetic parity only; no original population accuracy, measured speed, physical DDR traffic, resource use or energy | M08.7 |

### Outstanding issues and do-not-repeat constraints

- Original frozen trained model/pinned population remain owner-local and unconfirmed; synthetic Track B is geometry only. No retraining, regeneration, official TEST or frozen twin edits.
- NAP1 command/arm/owner inputs are abstract synchronous signals, not physical HPM control or secure authentication. Need exact application allocation, memory barriers and exclusive host/PL buffer ownership; no read while result token invalid or reuse while busy. A late transport fault can leave the internal scheduler advanced and partial result bytes in DDR, but no authorized external result; no warm retry. Source quiet is not global drain proof. Prior Test4 pool/authority is not automatically approved for this different layout.
- General signed24 path remains separate. New specialized scheduler/adapter geometry, RAM mapping, timing and physical lane selection unverified. Fixed 256B per group baseline has substantial padding and full result verification traffic; no measured speedup. Later packing/coalescing can be considered with unchanged fault and publication semantics.
- Preserve original Test4 and consumed guard. Do not repeat Tests 1–4, rebuild Test4 or perform another standalone preflight solely to resume. New native/physical work requires exact new package/route/ownership review and bounded cold one-shot workflow in [AGENTS.md](../AGENTS.md); no automatic retry, post-release debugger access or unsafe allocation release. No merge or branch change.

### Next concrete development task

**Goal:** integrate the Option A application control and host runtime with the existing protected HPM/HP ownership model, in a source-verified, bounded application-specific wrapper. Do not build or launch on the board until the new source/transport/control and layout are reviewed.

**Relevant files:** [bulk adapter](../rtl/m08/m08_application_bulk_transport.v), [codec](../src/neuromorphic_accelerator_v1/m08_application_bulk_format.py), [regression](../tests/test_m08_application_bulk_transport.py), [technical record](../docs/M08_5_3_BULK_APPLICATION_TRANSPORT_2026_12_09.md), [secure authority](../rtl/m08/m08_m085_secure_authority.v), [retained transport](../rtl/m08/m08_m085_axi128_retained_page_engine.v), [accepted Test4](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md).

**Implementation/verification sequence:** check actual CI and owner-local replay (do not infer local PASS). Inspect the accepted Test4 HPM/HP control/lease/reset and provider sources; define a distinct versioned application command/status ABI including immutable authorized layout/geometry, generation, atomic command snapshot, busy/fault/stop/result publication, no bypass of secure authority. Bind actual protected command and transport paths only after verifying exact ownership and outstanding obligations. Implement host-side frame/tick staging and live prior-spike consumption through the NAP1 codec, memory barriers and token checks; independent synthetic host/RTL verification with malformed MMIO, stale/overlap, late faults and non-authorized attempts. Assess native banking and lane candidates before physical selection; avoid recreating per-group MMIO or compulsory state paging. Preserve prior evidence. Consider packing optimization separately where supported, not by skipping readback or verification.

**Acceptance / stop condition:** no progression on failed source/local replay or unresolved CI failure. Before native build, require source verification of actual command/ownership wiring, versioned provider, exact bounded allocation and full numerical application path; physical acceptance later requires a reviewed exact package, real native timing/DRC and explicit cold one-shot workflow. No Test4 replay.

### Owner-local verification

Linux VS Code, real `iverilog` and `vvp` required. No M08.5.2 rerun.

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
python3 -m unittest discover -s tests -p 'test_m08_application_bulk_transport.py' -v
```

Expected five tests OK; three `M08_APPLICATION_BULK_PARITY_PASS` markers, `M08_APPLICATION_BULK_NEGATIVE_PASS cases=27`, `M08_APPLICATION_BULK_DISABLED_PASS`. If prior local scheduler replay was not run, optionally run `python3 -m unittest discover -s tests -p 'test_m08_application_resident_scheduler.py' -v`. Stop on failure; preserve output. No Vivado or board commands.

### References for resumption

[AGENTS.md](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [technical record](../docs/M08_5_3_BULK_APPLICATION_TRANSPORT_2026_12_09.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), [stable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). Prior scheduler checkpoint recoverable at `dc218a0a73392cc81b2a6eb1bc62b197330f7470`; preserve stable historical navigation below.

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
