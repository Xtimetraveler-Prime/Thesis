# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-11, America/Denver.  
**Session mode:** Development; exact native profile package accepted, distinct cold physical gate implemented; no physical operation by assistant.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; preserve #93/#94. Owner worktree not directly observable.  
**Last functional revision:** `d1858103375708e623137d55632a7e6f8e85e1b7`  
**Current milestone:** M08.5.4 active; three full1024 physical controls accepted; exclusive profile native package ACCEPTED offline.  
**Next gate:** exact new CI, owner-local focused tests and board-off verify-only; then distinct supervised cold one-shot full1024 profile physical experiment. Track B not begun.

### Objective and completed work

[Native profile package acceptance / cold gate](../docs/M08_5_4_TRACK_A_PROFILE_PACK_ACCEPTANCE_2026_12_11.md): uploaded original 11580921 B SHA c8f097e552e6fed499eff1f2af13ed514d423b1c24203af60e85139358729ba2, 211/211 ledger; 126 archived inputs unchanged vs nested exact native original, two added Git blobs match owner tree. Native actual BL31 ELF/LOAD bytes checked; reverse new binding table/descriptor and build timestamp yields exact accepted trace-off RX, 101 changed bytes, all 10583 instruction words checked against both RX images and unchanged; RW unchanged. Exact boot binding, all payload hashes, retained bit/DT, new Linux/PID1 and same six staging addresses (6591108 B); exact loader delta title, five UART gate lines and three payload rows, no changed release/staging behavior. Distinct physical launcher pins new package, validates nested profile and prior package, preserves consumed guards, enforces 524288 B UART cap, 600 s observation/960 s host backstop, review all 1024 images and exclusive timing coverage; records sums/median/P95 and aggregate service shares. No physical timing yet.

### Verification and acceptance

| Boundary | Revision / evidence | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| Native kernel/PID1 | [native acceptance](../docs/M08_5_4_TRACK_A_PROFILE_NATIVE_ACCEPTANCE_2026_12_11.md) | ACCEPTED offline; owner exact frozen arrays, 217088 B capture, unchanged bit/DT, expanded Image footprint | No repeat build |
| Native package CI | exact owner `0b7f91eb0f855e5b86f0bcd10e75cc8ccb55db1c` | 18/18 workflows PASS; [push RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48814757581/job/150087329333), [PR RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48814771570/job/150087380876) each 1075 tests, 1074 PASS and inherited skip, all four package tests pass | No separate owner-focused transcript this turn |
| Native BL31/package | [package acceptance](../docs/M08_5_4_TRACK_A_PROFILE_PACK_ACCEPTANCE_2026_12_11.md) | ACCEPTED offline; actual uploaded binary, binding, payload and loader checks | No repeat native build |
| New physical source | `d1858103375708e623137d55632a7e6f8e85e1b7` | Implemented six focused synthetic tests; new exact CI started, [push RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48815805231), [PR RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48815819233) pending at initial check | Owner focused tests and board-off exact verify-only |
| Physical | [trace-on](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md), [trace-off](../docs/M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md), [packed](../docs/M08_5_4_TRACK_A_PACKED_LIVE_PHYSICAL_ACCEPTANCE_2026_12_11.md) | All three previously ACCEPTED; profile NOT RUN | Cold exact gate only after all new CI/local preflight pass; independent review of original |
| Measurement | profile source/native/package records | No physical component times or total profiler overhead | Analyze actual instrumented service, not PL cycles or causal overhead estimate |

### Constraints and next task

- Preserve originals and all consumed guards. No repeat accepted runs/builds, guard deletion, warm rearm, unsafe allocation release, flash writes or post-release debugger target access. Uploaded native package audited; prior original full packages remain owner-side. No board/tool access by assistant.
- Exact new CI and focused tests plus board-off verify-only required. If refusal, stop and audit; do not proceed. Cold supervised attempt only with existing standing authorization, explicit CLI approval, correct board/JTAG mode and actual functioning cooling. Close PuTTY/other UART/hardware clients. Jumper changes only unpowered.
- New attempt is exclusive-create after quiet gate, before XSDB. Preserve evidence even on failure, power off, no retry. If reviewer refuses after host run, inspect original bytes, do not rerun. Frozen twin, weights, validation order, sealed TEST, earlier draft PRs, per-image deadline unchanged.
- Component timing is instrumented exclusive host service attribution; adjacent-clock calibration not full overhead; host wait not PL cycles; no speedup or repeatability claim from one run.

### Owner-local verification

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_profile_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
python3 scripts/m08_application_track_a_profile_physical.py --verify-only
```

Expected six tests OK and `NPS1_TRACK_A_FULL1024_PROFILE_EXACT_PACKAGE_OFFLINE_PASS`; no board access or guard consumption. After exact-head CI and both local checks PASS, board cold JTAG mode with operating cooling and supervised, close other clients, power on, then:

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_profile_physical_XXXXXXXX")"
python3 scripts/m08_application_track_a_profile_physical.py --run-profile-full1024 --approve-cold-nps1 --out "$OUT" --uart /dev/ttyUSB1
```

Power off on completion/fault/hang/cooling issue. Expected `NPS1_TRACK_A_FULL1024_PROFILE_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED`. Share `original_track_a_profile_physical.tar.gz` including on failure. Preserve guard and workspace; no retry. No physical acceptance until independent review.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [component source](../docs/M08_5_4_TRACK_A_PROFILE_SOURCE_2026_12_11.md), [native acceptance](../docs/M08_5_4_TRACK_A_PROFILE_NATIVE_ACCEPTANCE_2026_12_11.md), [package acceptance / cold gate](../docs/M08_5_4_TRACK_A_PROFILE_PACK_ACCEPTANCE_2026_12_11.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), [reusable prompt](../development/templates/CONTINUATION_PROMPT.md). Previous checkpoint retained in Git; no competing active handoff.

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
