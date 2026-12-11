# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-11, America/Denver.  
**Session mode:** Development — packed-live source C/RTL acceptance verified from both CI logs; distinct native route/kernel runner and profile-aware reviewer committed. New CI and owner replay pending.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; preserve #93/#94.  
**Inspected starting HEAD / accepted packed source CI revision:** `727b93c98910da7a618b3ddacb82d49cefc7f9f1`; trace-off physical owner `917265cbe1d5aeb231d5e235689370f7eae8fb6c`; trace-on physical owner `03c87e9651f1d45544abdc383bea561ddc80db00`.  
**New native runner functional revision:** `5ac0eb14442eba3db4428b6c6f6e5c3f526aad3f` plus this checkpoint's missing struct import correction.  
**Current milestone:** M08.5.4 — both trace-on/trace-off physical controls accepted; packed-live source C/RTL accepted; native integration active.  
**Next gate:** new exact-HEAD CI and owner focused tests, board-off distinct route and Linux builds; review both original archives before exact checkpoint bit/XSA export. M08.5.5 not begun.

### Objective and completed work

[Trace-off physical acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md): exact physical original SHA 27779e25aafbc87e8a222211d749cb15d6743b1a2d4e6de202a76cb69dd46245, 143/143 ledger, all 10240 counts and 1024 predictions exact. Median 284.483990 ms/P95 284.781868 ms/3.5149425 images/s versus trace-on 284.213368 ms/284.521445 ms/3.5183455 images/s, no measured latency benefit, unchanged device-reported 125696 B/frame. Route LUT -15.39%, LUTRAM -80%, FF -6.05%. Both one-session controls retained. No energy/repeatability claim.

[Packed-live source](../docs/M08_5_4_TRACK_A_PACKED_LIVE_SOURCE_2026_12_11.md) actual 18/18 exact-head CI, two independent real Icarus/C integration jobs 1040 PASS + one inherited skip, all five focused methods and actual marker M08_TRACK_A_PACKED_LIVE_C_RTL_PASS frames=2 bytes_per_frame=56576. Exact two-frame 42-row/tick oracle and independent BFM bus accounting 194 reads/27 writes per frame; old/new ABI mismatch, corrupt results/readback/default deny pass. Simulated traffic reduction 54.99%, not native performance.

[Native runner](../docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_2026_12_11.md) pins accepted trace-off physical archive, both consumed guards, accepted trace-off route/Linux receipts and source revision. Replays archived source identities; route changes only bulk/control against trace-off, keeps top/PS topology/fan/clock/authority. Distinct normal ABI 0x10001, secure ABI/geometry unchanged. Kernel changes only effective native header, exact same scheduled owner, 84-byte capture, workload header, config/vendor checkout, retained disabled DT/BL33/initrd. Retain actual ELF/objdump and Image replay; record layout rather than force old extent. Profile-aware capture reviewer expects 27/194/27/56576 per-frame counters, hardware_trace=false and original raw timing order; no historical evidence rewrite. Four new tests pending. Keep component attribution separate to preserve transport-only matched timing; secure checks unchanged, no physical authorization.

### Verification and acceptance

| Boundary | Revision / evidence | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| Source / real RTL | 727b93c, [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48793617544/job/150012861862), [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48793628707/job/150012901657) | 18/18 CI, each 1040 PASS + one skip, all five packed tests PASS and marker observed; no owner transcript supplied | New native focused tests, exact-head CI/local replay |
| Native | [trace-off package](../docs/M08_5_4_TRACK_A_TRACE_OFF_PACK_ACCEPTANCE_2026_12_11.md) | Previous route/kernel/export/BL31 accepted; packed route/kernel runner implemented only | Actual distinct Vivado route and Linux receipts, then exact export/binding and BL31 |
| Physical | [trace-on](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md), [trace-off](../docs/M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md) | Both controls accepted exact parity; no packed physical result | Dedicated packed cold launcher after new package review |
| Measurement | [packed-live native](../docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_2026_12_11.md) | 56576 B/frame demonstrated in simulated device-side traffic, no measured speedup | Physical packed traffic/latency; separate timing attribution of secure exchanges/PS compute/wait |

### Outstanding issues and do-not-repeat constraints

- Trace-off physical original `~/Thesis_Evidence/M08/m08_application_track_a_trace_off_physical_wAb2inQc/`, consumed guard SHA 7331a435c31a37b30161115c066d6da6ed417123581fb4d7902e346885767735. Preserve both previous trace-on guards (95b144f4...,15520d40...), all originals and failures. No repeat accepted native or physical builds/runs. Keep original trace-off route/Linux and new packed workspace/DCP.
- New build marker offline only. Native route report must be reviewed for timing, DRC/methodology, full routing, PS/HWH and actual DCP identity before export; Linux arrays, config, actual linked timing calls, layout and Image must be independently reviewed. Reuse FSBL/PMU only after compatibility; new exact bit/Image binding and BL31 needed. No board access or warm retry, no allocation release or global drain claim. If a review refuses successful output, preserve it and review original, not automatically rebuild.
- Frozen twin, weights, validation inputs and TEST partition untouched; no merge or new branch. Timing instrumentation deliberately deferred to separate controlled profile, no new timing overhead in packed comparison. At least 109 secure APP_LIVE/frame; no proof they dominate until instrumented.

### Next concrete development task

**Goal:** review distinct packed-live native route and Linux originals, then implement exact checkpoint export/binding.  
**Relevant files:** [runner](../scripts/m08_application_track_a_packed_live_native.py), [tests](../tests/test_m08_application_track_a_packed_live_native.py), [native record/runbook](../docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_2026_12_11.md), [packed source](../scripts/m08_application_track_a_packed_live.py).  
**Sequence:** exact-head CI and owner focused tests; board-off native route/Linux commands in runbook; independently review actual receipts/route/ELFs. Then exact DCP bit/XSA export (no reroute), new binding and BL31-only package, distinct cold physical preflight and one-shot run after approval. No physical run until those gates pass.  
**Stop:** preserve both originals and workspaces even on failure; no programming, board access or repeat accepted runs this increment.

### Owner-local verification

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_packed_live*.py' -v
```

Expected nine tests OK and actual packed C/RTL marker (five prior source tests observed in CI; four new not yet observed). After new exact-head CI/local PASS, board-off commands in [native runbook](../docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_2026_12_11.md); expected M08_TRACK_A_PACKED_LIVE_ROUTE_REVIEW_ONLY and M08_TRACK_A_PACKED_LIVE_LINUX_REVIEW_ONLY. Share original_track_a_packed_live_route.tar.gz and original_track_a_packed_live_linux.tar.gz even on failure; preserve DCP/workspaces.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [packed native](../docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_2026_12_11.md), [trace-off physical acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md), [trace-on baseline](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Prior checkpoints preserved in Git; no competing active handoff.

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
