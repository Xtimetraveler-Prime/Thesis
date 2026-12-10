# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-10, America/Denver.  
**Session mode:** Development — trace-off source preparation and focused tests committed; exact-head CI and owner replay pending. No native or physical run authorized by this increment.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; preserve #93/#94.  
**Inspected starting HEAD:** `bcf119ee25b4d51c7746d4821c7353f9174be388`; successful physical owner revision remains `03c87e9651f1d45544abdc383bea561ddc80db00`.  
**Source profile revision:** `4fb169f2acbb013a0450474ac8c7cfecd4941fba`, followed by this checkpoint's synthetic test fixture correction (explicit APP_TRACE define). Previous physical-path functional revision `950708d087b853883f5a37961aec0ef675446975` remains unchanged.  
**Current milestone:** M08.5.4 — physical Option A Track A baseline **ACCEPTED**, optimization work still active.  
**Next gate:** verify focused trace-off C/RTL tests; integrate distinct offline trace-off route and native binding/package only after source parity. M08.5.5 (Track B) not yet begun.

### Objective and completed work

[Full1024 physical acceptance](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md) is the canonical result. Actual original 98,157,748 B SHA 676f5c700463796ae91a84d9c0427f073849744e7eb1e2bdbdce6ab814aa2cb4, 134/134 ledger, 95 source identities, exact accepted nested native package and six DDR readbacks, one release, complete UART, zero RCU/lockup warnings, XSDB exit 0. Independent full integer recurrence verified all 1024 epochs, 10,240 counts and 1024 predictions. Raw monotonic service median 284.213368 ms, P95 284.521445 ms, mean 284.223113 ms, first-start to last-end span 291.045889502 s, throughput 3.5183455 images/s. Reported 27,648 commands and 128,712,704 AXI bytes. Same trace-enabled PL, compact capture, 8 lanes and 100 MHz accepted route. Earlier sampled full traces accepted (1 and 4 frames). No ground-truth accuracy, external bus measurement, trace-off performance, repeatability or twin speedup claim.

### Verification and acceptance

New [trace-off source increment and residency audit](../docs/M08_5_4_TRACK_A_TRACE_OFF_SOURCE_2026_12_10.md) provides a separate staged header/top/scheduled owner and expected binding geometry. Original source chain intact. Trace-off reduces meaningful result payload but retains the same 256-byte page traffic, 27 commands and resident live banks; no performance or physical claim. New four-method focused test file covers source identity, actual paired C/HPM RTL with three synthetic frames per mode, opposite geometry, and five synthetic C-boundary result faults. **NOT RUN locally by assistant; GitHub CI pending; no trained physical or native verification.** First committed synthetic fixture lacked an APP_TRACE define, corrected in this checkpoint before claiming any pass.

| Boundary | Revision / evidence | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| Source / real RTL / CI | 950708d, [push M08](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48661037661/job/149561703148), [PR M08](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48661049066/job/149561744552) | 18/18 workflows PASS; both M08 suites 1012 PASS + one inherited skip, real Icarus 12.0, all ten focused methods pass | New source/RTL checks for changed configuration only |
| Native build/route | [Accepted recovery package](../docs/M08_5_4_TRACK_A_POPULATION_RECOVERY_PHYSICAL_2026_12_10.md), [native route](../docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md) | Exact accepted 100 MHz routed bit, scheduled Linux, bound BL31/PMU/FSBL and corrected DT | New route/native evidence if trace geometry/binding changes |
| Owner-local and physical | Owner revision 03c87e9, [actual original review](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md) | Complete physical execution; independent acceptance, no inferred generic release | None for baseline; do not repeat |
| Application / measurement | Same accepted original | Full 1024 readout parity, sampled full trace parity, one complete timing distribution, zero warnings | Trace-off baseline; matched timing scope/labels at M08.7 |

### Outstanding issues and do-not-repeat constraints

- Preserve accepted original under `~/Thesis_Evidence/M08/m08_application_track_a_population_recovery_physical_WDCuTXIQ/`; successful package-specific guard SHA 95b144f4... is consumed. Previous full1024 timeout original/guard, no-launch two-NUL original and all earlier one-/four-image and Test4 receipts/guards remain immutable. Recovery launcher commands are now historical. No new owner run, native build, or guard deletion for this handoff.
- Prior [timeout record](../docs/M08_5_4_TRACK_A_POPULATION_TIMEOUT_2026_12_10.md) was incomplete 501 records and five RCU stalls; successful run has all records and no warnings. Do not pool partial timings with accepted distribution. Final prelaunch empty; two-NUL tolerance not physically exercised on success.
- Trace-capable bit still generates/decodes trace pages even though wire capture is compact. No proof of trace-off performance, matched speedup, optimized residency, independent traffic measurement, general allocation release or global drain. Keep frozen weights/input order and twin unchanged; TEST sealed; no retrain, merge or new branch without direction. Owner-local worktree not observable. Follow AGENTS and current exact-package/one-shot cold workflow for any later physical configuration.

### Next concrete development task

**Goal:** finish source verification of the distinct trace-off profile, then implement distinct offline route and scheduled native Linux/secure-binding package integration. Keep M08.5.4 active.  
**Relevant files:** [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [native route runner](../scripts/m08_application_native_route.py) and its Tcl, [population source](../scripts/m08_application_track_a_population.py), [scheduled recovery Linux builder](../scripts/m08_application_track_a_population_recovery_linux.py), `rtl/m08/m08_application_native_pspl_top.v`, `rtl/m08/m08_application_resident_scheduler.v`, `rtl/m08/m08_application_bulk_transport.v`, `kernel/m08_application_static_owner.c`, `kernel/m08_application_native.h`; inspect actual runtime/secure binding dependencies and relevant tests before edits.  
**Sequence:** inspect exact current-head CI and focused test logs; owner replay below. Review and correct any failure without rerunning physical work. Source staging uses the accepted full1024 header and existing source hashes; actual original input invocation remains owner-local. Develop separate route Tcl/runner and native scheduled Linux/profile-specific TF-A binding/bit/XSA admission, with exact staged hashes and positive/negative tests. Do not use accepted trace-on route or BL31 binding as new authorization. Retain previous timing scope, protection and frame yield. No physical launch until exact separate package reviewed.  
**Acceptance / stop:** actual source/RTL parity and protection checks pass with explicit profile, geometry, timing/traffic expectations and local verification commands; stop on mismatch, identify unresolved native/physical prerequisites. No inherited route or physical authority. If optimized residency changes are not justified, document why and scope them to a later control; do not conflate compact capture and trace-off. Formal matched twin comparison at M08.7 after auditing original timing boundaries, labels and protection differences.

### Owner-local verification

With board off, run only the new focused tests. No accepted native or physical test rerun:

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
command -v cc iverilog vvp
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_trace_off.py' -v
```

Confirm active branch before pulling; preserve dirty/diverged work. Expected (not observed): four methods OK, M08_TRACK_A_TRACE_MODES_NATIVE_RTL_PASS and M08_TRACK_A_LIVE_RESULT_REJECTION_PASS. Stop on failure; retain output. No owner native build or physical command outstanding.

### References for resumption

[AGENTS.md](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [accepted full1024 baseline](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md), [four-frame full trace](../docs/M08_5_4_TRACK_A_POPULATION_2026_12_10.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), [stable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). Prior checkpoint at 03c87e9 is retained in Git; no competing active handoff.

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
