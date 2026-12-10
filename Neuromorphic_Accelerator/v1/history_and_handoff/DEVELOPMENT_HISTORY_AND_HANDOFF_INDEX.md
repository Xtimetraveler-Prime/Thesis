# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-10, America/Denver.  
**Session mode:** Source development; original protected FSBL/retained PMU and boot binding independently reviewed and accepted offline. Native application BL31/inventory candidate implemented; owner native verification pending. No physical launch.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), verified open/draft/unmerged; preserve #93/#94.  
**Inspected starting HEAD / protected FSBL owner revision:** `ebf5447bc4710c43b19ca3e214ed448e98d8c9db`  
**Last functional revision (source and tests):** `ad1fe74508d8f512dc1d2deffc31f1daa2198648`  
**Current milestone:** M08.5.3 active — one-image Track A Linux/route/bit/XSA, offline DT, baseline and protected FSBL, compatible retained PMU and exact binding accepted; application BL31 and final package outstanding.  
**Next milestone:** M08.5.4 physical Option A Track A only after exact new package gate.

### Objective and completed work

[Protected firmware acceptance and native BL31 record](../docs/M08_5_3_APPLICATION_TFA_NATIVE_2026_12_10.md) records original archive (79/79 ledger, 51/51 exact Git blobs), native changed FSBL link, exact patch replay, independently extracted 443-word config in both linked FSBL and PMU LOAD, and exact regenerated boot binding. New native BL31 runner clones pinned TF-A vendor source into a fresh workspace, applies existing application-only overlay, audits real compile/link and LOADs, and creates an offline payload inventory without a loader or physical authority. No RTL, frozen workload or previous evidence changed.

### Verification and acceptance

| Boundary | Revision / reference | Actual status | Outstanding work |
| --- | --- | --- | --- |
| Source | ad1fe74, [tests](../tests/test_m08_application_tfa_native.py) | Four focused tests PASS in both integration jobs; 956 tests each (955 pass, one inherited cross-assembly skip); 17/18 workflows successful at last inspection, one running | Owner targeted replay and remaining CI |
| Previous CI | 7137e7a / ebf5447 | Both 18/18 final workflows PASS | Check new functional CI |
| Linux / route / export / DT | [export record](../docs/M08_5_3_APPLICATION_BOOT_INPUTS_2026_12_10.md), [Linux/route record](../docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md), [DT record](../docs/M08_5_3_APPLICATION_PROTECTED_FSBL_2026_12_10.md) | ACCEPTED offline originals | No rebuild |
| Protected FSBL / PMU / binding | [native BL31 record](../docs/M08_5_3_APPLICATION_TFA_NATIVE_2026_12_10.md) | ACCEPTED offline changed native FSBL, exact config and compatible retained PMU, binding replay | No repeat |
| Application BL31 / inventory | ad1fe74 | Source candidate only; actual new native build NOT RUN | Owner native build and independent linked/map/disassembly review |
| Physical / measurement | [Original Test4](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) | Accepted separate signed16 fixture only; NPS1 physical NOT RUN | Exact loader/package/preflight and later one-shot gate |

### Outstanding issues and do-not-repeat constraints

- Preserve original Linux/route/export/baseline/protected FSBL receipts and workspaces; do not repeat accepted builds or consumed physical Test4. Retained PMU is the accepted private SEAL/LIVE repair ELF, not later diagnostic PMU; no new live safety claim.
- New BL31 runner requires exact original protected FSBL archive, previously accepted TF-A local source workspace and AArch64 tools; no old BL31 reuse. Preserve failed native logs, linked ELF and source workspace if post-build audit fails; no automatic repeat.
- Actual native BL31 map/linked control flow, translation mappings, final payload/loader safety, exact offline package and preflight still required. No merge, retrain, TEST access, board operation or consumed guard changes.

### Next concrete development task

**Goal:** obtain and independently review actual application BL31 native receipt and offline payload inventory, then implement the exact application loader/package gate.  
**Relevant files:** [runner](../scripts/m08_application_tfa_native.py), [focused tests](../tests/test_m08_application_tfa_native.py), [application overlay](../scripts/m08_application_stage_native.py), [service](../firmware/tfa2025_2/m08_application_custom_svc.c), [static owner](../kernel/m08_application_static_owner.c).  
**Sequence:** verify exact CI and owner tests; run new native BL31 build once; audit actual ELF/map/disassembly, mappings, service path and all payload extents; then implement distinct one-shot application loader and offline preflight. No new physical execution until exact new package accepted.  
**Acceptance / stop:** `M08_NPS1_BL31_NATIVE_PAYLOAD_REVIEW_ONLY` is review-only; not a launchable package. Preserve actual partial outputs; no automatic retry.

### Owner-local verification

Use [exact owner commands](../docs/M08_5_3_APPLICATION_TFA_NATIVE_2026_12_10.md#owner-local-verification). Pull fast-forward only; run `python3 -m unittest discover -s tests -p 'test_m08_application_tfa_native.py' -v` (four expected tests). Run native application BL31 runner with exact protected FSBL archive into a new M08 evidence directory; upload `original_application_tfa_native.tar.gz` and SHA256 even on failure. Board off; no Vivado, Linux, FSBL, PMU rebuild.

### References for resumption

[AGENTS.md](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [native BL31 record](../docs/M08_5_3_APPLICATION_TFA_NATIVE_2026_12_10.md), [protected FSBL record](../docs/M08_5_3_APPLICATION_PROTECTED_FSBL_2026_12_10.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Previous checkpoint retained in Git at ebf5447; no competing active entry.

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
