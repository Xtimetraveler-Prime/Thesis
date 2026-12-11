# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-11, America/Denver.  
**Session mode:** Development — trace-off full1024 physical control ACCEPTED; packed-live result transport source candidate implemented; new source CI/local verification pending.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; preserve #93/#94.  
**Inspected starting HEAD / trace-off physical owner:** `917265cbe1d5aeb231d5e235689370f7eae8fb6c`; native package owner `e8817be0d3e2095867651e2694066bc10fada727`; trace-on physical owner `03c87e9651f1d45544abdc383bea561ddc80db00`.  
**New packed-live functional revision:** `ca76bdfc8eabf0c5702a197cc492125cf465be58`.  
**Current milestone:** M08.5.4 — both trace-on and trace-off full1024 physical controls accepted; DDR traffic/residency optimization active.  
**Next gate:** actual real-RTL/native-C packed-live source tests and local replay; then plan distinct native integration with timing attribution. M08.5.5 not begun.

### Objective and completed work

[Trace-off physical acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md) records original 11370360 B SHA 27779e25aafbc87e8a222211d749cb15d6743b1a2d4e6de202a76cb69dd46245, 143/143 ledger, 183/183 nested accepted pack; actual six DDR readbacks exact, startup/CLAIM/ARM/one release, zero RCU warnings. Independent Python/NumPy signed-integer matrix recurrence on exact frozen header proves all 10240 counts and 1024 predictions match; raw UART decode and every counter/timing record verified. Median 284.483990 ms, P95 284.781868 ms, population span 291.327666121 s, 3.5149425 images/s; versus trace-on 284.213368 ms, 284.521445 ms, 291.045889502 s, 3.5183455 images/s. Median +0.0952%, throughput -0.0967%, no measured latency improvement. Both device-reported 125696 B/frame and 27 commands; route LUT reduction 15.39%, LUTRAM 80%, FF 6.05%. No energy or repeatability claim. Archived numeric reviewer hardware_trace=true is inherited metadata bug; actual manifest/profile false, preserve original.

[Packed-live source candidate](../docs/M08_5_4_TRACK_A_PACKED_LIVE_SOURCE_2026_12_11.md) stages exact original four source transformations in fresh folder, no old source drift. Native trace-off 32/8, new normal ABI 0x10001, result kind 0x10105, group sentinel 0xffffffff, 42 bytes in slot 12, remaining 182 bytes padding zero; aggregate complete on-chip snapshot before write, exact full-page readback retained; C runtime reads once and validates all rows, header/continuity/counters before commit. Same 4608 B window, same secure ABI/ownership/engine, same 27 commands. Projected 194 reads +27 writes, 56576 B/frame (-54.99%), not a measured speedup. Source-only tests real C and native top RTL, actual BFM transaction counts, parity and faults. Host has at least 109 secure APP_LIVE calls/frame (four/command plus final per-frame check); instrument actual timing attribution before changing any protection or inferring bottleneck.

### Verification and acceptance

| Boundary | Revision / evidence | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| Source / real RTL | 917265c, [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48788338151/job/149994443407), [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48788347892/job/149994475918) | 18/18 CI, each 1035 PASS + one inherited skip, six physical launcher tests PASS | New packed-live focused tests and exact-head CI |
| Native | [trace-off package](../docs/M08_5_4_TRACK_A_TRACE_OFF_PACK_ACCEPTANCE_2026_12_11.md) | Trace-off route/kernel/export/BL31 accepted, 10963 LUTs, 9044 FF, +1.597/+0.018 ns, 100 MHz | Distinct packed-live native candidate after source acceptance; no build yet |
| Physical | [trace-on](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md), [trace-off](../docs/M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md) | Both full1024 accepted numerical parity, same traffic/timing scope, no measured trace-off speedup | No repeat; new physical only after distinct package approval |
| Measurement | [packed-live source](../docs/M08_5_4_TRACK_A_PACKED_LIVE_SOURCE_2026_12_11.md) | Analytical 55% traffic reduction; no physical performance result | Timing attribution, actual packed traffic and matched inference |

### Outstanding issues and do-not-repeat constraints

- Trace-off original `~/Thesis_Evidence/M08/m08_application_track_a_trace_off_physical_wAb2inQc/`, consumed guard SHA 7331a435c31a37b30161115c066d6da6ed417123581fb4d7902e346885767735. Preserve both previous trace-on guards (95b144f4...,15520d40...), all originals and prior failures; no repeat of accepted route/kernel/firmware or physical tests, no automatic retry/guard deletion. Original pre-review metadata immutable.
- New optimization is a distinct source profile only. No secure firmware or board authorization; no weakening of readback/ownership, no general allocation release/global drain/warm rearm. Normal ABI distinct; secure ABI/geometry unchanged, later native binding must pin exact new bit and kernel. Need correct trace metadata in future reviewer (use manifest/profile, not hardcoded shared label).
- Frozen twin, weights, validation inputs and TEST partition untouched; no merge or new branch. No claim DDR bandwidth alone causes latency; quantify secure exchange, PS accumulation, copies and wait timing before cadence redesign. Consider immutable config admission/reset and exact current packing after this increment.

### Next concrete development task

**Goal:** verify source-level packed-live candidate and plan next native integration / component timing attribution.  
**Relevant files:** [source generator](../scripts/m08_application_track_a_packed_live.py), [tests](../tests/test_m08_application_track_a_packed_live.py), [source design record](../docs/M08_5_4_TRACK_A_PACKED_LIVE_SOURCE_2026_12_11.md), original bulk transport/scheduler/native C/Linux owner.  
**Sequence:** exact-head CI and local tests, review actual native-top C/RTL parity, fault handling and independently counted 194 reads/27 writes; fix source if needed. Then integrate distinct native route and scheduled Linux with profile-aware counters/reviewer, audit instrumentation without altering service boundary, review actual route/kernel/firmware separately. No physical release in this increment.  
**Stop:** no board access, vendor build, or reuse of consumed package. Preserve any failed source/native evidence.

### Owner-local verification

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v cc iverilog vvp
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_packed_live.py' -v
```

Expected five methods OK and M08_TRACK_A_PACKED_LIVE_C_RTL_PASS frames=2 bytes_per_frame=56576, not yet observed at source publication. New source-only profile, no native commands or board access.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [trace-off physical acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md), [packed-live source](../docs/M08_5_4_TRACK_A_PACKED_LIVE_SOURCE_2026_12_11.md), [trace-on baseline](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Prior checkpoints preserved in Git; no competing active handoff.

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
