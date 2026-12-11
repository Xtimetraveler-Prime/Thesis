# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-11, America/Denver.  
**Session mode:** Development — independently accepted exact trace-off export and binding inputs; BL31-only native package candidate committed; new CI pending.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; preserve #93/#94.  
**Inspected starting HEAD / export owner revision:** `cb16c2679c1f52851b6ab8f88cdd440a4e93a4ba`; trace-off route/kernel owner `eec8b765be6bed37d1fe9c37e8a2f6ae97b19b01`; baseline physical owner `03c87e9651f1d45544abdc383bea561ddc80db00`.  
**New native package functional revision:** `57cbf9dd1047860da941a7bc7db4d865a0d03998`.  
**Current milestone:** M08.5.4 — physical trace-on baseline accepted; trace-off native route, kernel, bit/XSA and binding inputs accepted offline.  
**Next gate:** BL31-only native package review, then distinct supervised cold physical candidate. M08.5.5 not begun.

### Objective and completed work

[Trace-off export acceptance and package candidate](../docs/M08_5_4_TRACK_A_TRACE_OFF_EXPORT_ACCEPTANCE_2026_12_11.md) records original 2147037 B SHA 0ded061d6a82367a39700f92e73f3281c079f620bb22c2074de722fa69eb576f, 35/35 ledger, all 15 Git blobs; actual bit 7797842 B SHA ed53ec5e7c137799ae1d17c2af035519e8661cc5d79bd0c079ad94e40e5b3b6c; XSA 1461409 B SHA 6529e818f8ca6a905c61d1f55870ec77bd2d83729398fc9299e50398b6f31cba; HWH/PS init bytes match prior trace-off route; owner exact HWH semantic comparison against old route passed (old HWH bytes not uploaded). Independent binding SHA f91ff10dcb4d566bad42882f8884cf27347ad143ea0476ee5bdf18083b53d8f0, C initializer digests match; reverse four changes to reproduce old binding digest. Padded Image, initrd, BL33 actual bytes verified from earlier uploaded Linux archive. No reroute, no physical authority. New runner rebuilds only BL31, exact old package/payload/TF-A sources and binding verified, actual linked live descriptor and boot descriptors, machine-word delta checked against ELF, unchanged RW and extents, exact offline inventory and derived scheduled loader; no physical launcher yet.

### Verification and acceptance

| Boundary | Revision / evidence | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| Source / real RTL | cb16c26, [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48677345526/job/149618793375), [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48677356065/job/149618830453) | 18/18 CI, each 1025 PASS + one inherited skip, all five export tests PASS; separate owner transcript not supplied | New four package tests and exact-head CI |
| Native | [route/kernel acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_NATIVE_ACCEPTANCE_2026_12_10.md), [export acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_EXPORT_ACCEPTANCE_2026_12_11.md) | Actual 100 MHz, 10963 LUTs (15.39% reduction), 168 LUTRAM (80% reduction), 9044 FF, +1.597/+0.018 ns, clean route/DRC/methodology; accepted kernel footprint unchanged; exact bit/XSA/binding inputs accepted offline | New native BL31/linked machine-code and package review |
| Physical | [accepted trace-on baseline](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md) | 10,240 counts and 1024 predictions exact; median 284.213 ms/P95 284.521 ms, zero RCU warnings; no trace-off physical result | Exact new package admission, distinct cold one-shot launcher, full1024 trace-off |
| Application / measurement | [trace-off audit](../docs/M08_5_4_TRACK_A_TRACE_OFF_SOURCE_2026_12_10.md) | 27 commands and expected fixed 125696 AXI bytes/frame; observed resource reduction, no inferred latency/energy gain | Actual trace-off performance; subsequent residency/DDR optimizations |

### Outstanding issues and do-not-repeat constraints

- Preserve accepted trace-on physical original `~/Thesis_Evidence/M08/m08_application_track_a_population_recovery_physical_WDCuTXIQ/` and consumed guard 95b144f4..., prior timeout/other guards/originals. Do not repeat old physical run, accepted trace-off route/kernel/export or firmware builds. Keep original route and export workspaces. New exact export runner prerequisites include original old route/native archives, retained vendor TF-A checkout.
- New BL31 runner may observe actual compiled instruction changes due to trace constant; record differences, no unproved executable identity claim. RX/RW extent or RW drift stops package generation while preserving native build. If reviewer refuses successful output, review original rather than rebuild. Actual prior DT/FSBL/PMU must pass exact owner-side replay. Package marker offline only; no new guard or hardware action yet.
- Frozen twin, inputs, TEST partition untouched; no retrain, merge or new branch. No general allocation release, warm rearm or global drain claim. Follow AGENTS physical one-shot cold workflow once exact package review passes.

### Next concrete development task

**Goal:** accept new trace-off native BL31 and exact offline payload/loader package if original review passes.  
**Relevant files:** [package runner](../scripts/m08_application_track_a_trace_off_pack.py), [tests](../tests/test_m08_application_track_a_trace_off_pack.py), [export acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_EXPORT_ACCEPTANCE_2026_12_11.md), old scheduled recovery native/physical scripts.  
**Sequence:** confirm exact-head CI; run focused tests and board-off native commands below; inspect original ledger, all identities, actual BL31 ELF and machine-code delta, linked descriptor, boot hashes, retained payloads, loader exact substitutions and smoke. Then implement distinct package-specific one-shot physical launcher with existing supervised cold workflow; use exact full1024 population and same service timing boundary. No repeat of baseline. If successful compare trace-off measured timing and continue residency/DDR optimization.  
**Stop:** no board access or release in current increment. Preserve any new failure archive/workspace; no automatic retry or guard deletion.

### Owner-local verification

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_trace_off_pack.py' -v
```

Expected four methods OK, not yet observed. After focused and exact-head CI pass, execute board-off BL31-only native command in [export acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_EXPORT_ACCEPTANCE_2026_12_11.md); expected M08_TRACK_A_TRACE_OFF_NATIVE_PACKAGE_REVIEW_ONLY. Share original archive even if failed, preserve workspace. No physical test.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [trace-off export acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_EXPORT_ACCEPTANCE_2026_12_11.md), [trace-off native acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_NATIVE_ACCEPTANCE_2026_12_10.md), [accepted full1024 baseline](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Prior checkpoints preserved in Git; no competing active handoff.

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
