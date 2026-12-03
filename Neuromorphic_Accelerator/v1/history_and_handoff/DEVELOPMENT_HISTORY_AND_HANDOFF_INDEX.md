# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-02, America/Denver.  
**Session mode:** This checkpoint was prepared in handoff-only mode; the next conversation is authorized to resume normal development under the reusable continuation prompt. No accelerator implementation or hardware release in this handoff.  
**Repository:** `Xtimetraveler-Prime/Thesis`  
**Project:** `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95) verified open, draft, unmerged. Preserve earlier PRs #93/#94 and their history.  
**Inspected pre-handoff HEAD:** `689ae04a23a80d7cc76c9ebc48bc80b29582615d` (persistent agent instructions and handoff protocol).  
**Last functional revision:** `55e15f64eaa930732256e3d8d8b001cdc5fb3c5a`. Complete Git tree comparison to inspected HEAD found 102 changed paths, all Markdown; functional source, tests, firmware and frozen workload inputs are unchanged.  
**Current milestone:** M08.5.2 — workload-specialized neural execution; general signed24 RTL accepted at source/RTL boundary, specialization not implemented.  
**Next milestone:** M08.5.3 — performance-oriented memory hierarchy and scheduler, after satisfying M08.5.2. See the [roadmap](../roadmap.md) for all remaining numbered gates.

### Objective and completed work

The owner explicitly approved a performance-first accelerator: numerical compatibility with the frozen digital twin's trained workloads, not replication of Loihi's architectural restrictions. The accepted physical signed16 DDR fixture is a regression anchor, not a mandate for forced paging or serial execution. The [architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) is authoritative for options, profiles, tracks, specialization invariants and future matched comparisons. Option A is host-assisted and Option B moves synaptic work/routing into PL; Track A (42 neurons) and Track B (1,010 neurons) are separate frozen MNIST workloads, both 26 ticks. Detailed characterization is deferred to M08.7.

The current independent PC model implements exact general signed24 semantics, host-current and event-CSR functional modes and order-independent paged traversal. The standalone general RTL accepts NPA1 256-byte pages (seven 32-byte neuron records, six pages, 26 ticks) and seven signed64 currents, processes one row at a time with one arithmetic unit, and publishes only complete valid pages. Invalid records/headers or overlapping starts latch a fault. This is not a DMA-integrated or closed-loop hardware classifier; geometry and lane count are candidates, not final decisions. No dedicated specialized arithmetic path exists yet.

The intervening documentation work shortened the roadmap and README, relocated development history into this directory, preserved prior technical records and legacy pointers, and created [AGENTS.md](../AGENTS.md), [HANDOFF_PROTOCOL.md](../development/HANDOFF_PROTOCOL.md), [HANDOFF_TEMPLATE.md](../development/templates/HANDOFF_TEMPLATE.md) and [CONTINUATION_PROMPT.md](../development/templates/CONTINUATION_PROMPT.md). The owner requested no further development mechanisms at this checkpoint. Do not resume documentation refactoring or implement optional tooling instead of the active accelerator task.

### Verification and acceptance

| Boundary | Revision / run / original reference | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| PC/source | Functional revision `55e15f64eaa930732256e3d8d8b001cdc5fb3c5a`; [actual PR RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/47040991379/job/144028980293) | PASS — all three application-model tests, synthetic Track A and exact scalar/page checks | Original trained checkpoint/pixels not separately confirmed |
| Actual RTL simulation | Same job; Icarus Verilog | PASS — both application RTL tests; 252 pages (96 boundary/random + 156 synthetic Track A pages), 1,764 neuron updates, independent scalar oracle and malformed/overlap tests. Full suite ran 907 tests, one skip, OK | Specialized RTL not implemented; no closed-loop physical scheduler proof |
| GitHub Actions | [Functional PR runs](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/47040991379), [push RTL run](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/47040984816); [README cleanup RTL run](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/47047258729); [protocol commit RTL run](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/47048565639) | Each of these three exact revisions: 18/18 workflows completed successfully (9 push, 9 PR); functional job log independently re-read | New handoff commit CI will be checked after publication; do not conflate docs CI with new functionality |
| Owner-local | Owner reported the application RTL phase passed after commands for functional revision above | OWNER REPORTED PASS; raw local log not available and trained-model command result not separately confirmed | Owner checkout cleanliness and original trained files cannot be inspected through connector |
| Native build / route | [Accepted Test4 original](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) and [native acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_AUTHORIZATION_2026_12_02.md) | ACCEPTED — original signed16 package only | Signed24 general/specialized application native builds NOT RUN |
| Physical hardware | [Test4 acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md), physical owner revision `3aeead9e7f5a1ca0bb75a56ea39e73e33fb03afc` | ACCEPTED — protected single-use DDR workload, 75 commands, 25 captures, 512 exact checks (128 host input, 384 PL neural), 63,744 sentinel bytes | Physical application inference NOT RUN; no new release authorization |
| Application / measurement | [Application pivot](../docs/M08_APPLICATION_PIVOT_2026_12_02.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) | Synthetic parity only. Actual accelerator MNIST population accuracy, speedup, measured DDR traffic and energy NOT MEASURED | M08.7 comparisons; do not infer speed from source/RTL correctness |

### Outstanding issues and do-not-repeat constraints

- Exact trained Track A PC comparison remains unconfirmed, not failed; original checkpoint/pixel pool are owner-local. Verify using the existing originals when relevant, without training, regenerating the population, or accessing official TEST. The existing source regression does not depend on those files.
- The general candidate page engine requires prior state and has a single shared arithmetic lane. The full-decay workload does not require persistent voltage/current for evolution under the admitted invariants. Optimize those costs away rather than require the specialized path to mimic the NPA1 physical layout. Keep the general profile and existing signed16 fixture intact.
- Do not repeat Physical Tests 1–4, rebuild accepted Test4 hardware/PMU/BL31 or run another standalone preflight solely to resume. The accepted Test4 physical attempt is consumed; keep all original archives and guards. The earlier independent review used unchanged success-path functions because a transitive import was missing in the isolated archive; no full launcher replay was claimed. See the acceptance record.
- No fresh native build or board launch is necessary for the first specialization source increment. Standing owner permission for future tests is bounded by the established exact-package/cold-session workflow in [AGENTS.md](../AGENTS.md); no automatic retry, post-release debugger access, warm reuse or unproved allocation release. No merge or new branch/PR.

### Next concrete development task

**Goal:** implement and independently verify an exact workload-specialized full-decay neural execution path as the next M08.5.2 source increment, while preserving the general signed24 and signed16 baselines.

**Relevant source and tests (paths relative to v1):**

- [PC application model](../src/neuromorphic_accelerator_v1/m08_application_model.py) — current general step, state packing and tick-order semantics.
- [General LIF arithmetic](../rtl/m08/m08_application_lif24.v), [general page engine](../rtl/m08/m08_application_page24.v) — baseline arithmetic and commit/fault boundaries; do not inherit the lane count or page format blindly.
- [Model tests](../tests/test_m08_application_model.py), [RTL differential tests](../tests/test_m08_application_rtl.py), [testbench](../rtl/m08/tb_m08_application_page24.sv) — existing oracle/vector and negative-test patterns.
- [Frozen independent P06 scalar oracle](../../../Loihi_Digital_Twin/v3/src/loihi_twin_v2/p06_integer_oracle.py) — numerical authority; do not modify.
- [Application comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) — admission conditions, observable semantics, architecture candidate choices and measurement scope.

**Implementation/verification sequence:**

1. Read the actual current source, verify HEAD and CI. Confirm the admitted specialization: both Q12 decays = 4096, bias/reset/refractory ticks = 0, threshold 32 or 8 as appropriate, zero initial/saved current and zero refractory state. Reject ineligible profiles/states or use the general path. Prior voltage does not affect evolution for full decay. Preserve strict greater-than and signed24 saturation/reset for observed state.
2. Implement a distinct, exact specialized PC/RTL arithmetic path and its admission boundary. Preserve actual spike counts, previous-tick routing and readout semantics, including final drain; do not use future hidden spikes or precomputed golden results. The fast path should not require unnecessary state loads or multipliers. Separate trace/observation from necessary live state.
3. Add differential tests against the frozen scalar oracle and general RTL for signed64 extrema, signed24 saturation, threshold equality and neighbors, negative/zero input, malformed/inadmissible state/parameters, frame reset and a complete synthetic 26-tick sequence. Test any new concurrency/commit boundary if introduced. Preserve prior tests and run actual RTL CI.
4. Assess parallel/pipelined lane candidates and storage alternatives; identify what requires native resource/clock evaluation rather than claiming a measured speedup. Keep M08.5.2 active until the relevant acceptance criteria are satisfied; proceed to M08.5.3 only on evidence. Do not impose a new mandatory native run for every source experiment.

**Acceptance / stop condition:** independent specialized-path arithmetic, state/spike/count and admission/fault regressions pass at the exact new source revision, actual RTL runs (not skips/stubs), no changes to frozen oracle or accepted baselines, and an honest scope/architecture assessment. If any numerical mismatch, invalid-profile acceptance or CI failure occurs, diagnose it before advancing. No physical application or throughput claim from this source increment. Give the owner targeted commands and update the focused technical record and relevant checkpoint/status.

### Owner-local verification

For this handoff-only commit, pull/inspect only if needed; no repeat functional regressions or native builds.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
# If on the verified active branch, with no conflicting local changes:
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
```

After the next functional increment, use the updated targeted commands from that revision. Existing general model/RTL test reference (already passed in CI and owner-reported locally; not requested again now):

```bash
cd ~/Git/Thesis/Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application*.py' -v
```

At the current functional baseline this selects five tests; actual Icarus (`iverilog`, `vvp`) is required for the RTL test, and a skip is not RTL acceptance. The count will change with new tests.

When original trained-input parity is needed, the existing [offline CLI](../scripts/m08_application_track_a.py) and [artifact paths](../docs/M08_APPLICATION_PIVOT_2026_12_02.md) are:

```bash
cd ~/Git/Thesis/Neuromorphic_Accelerator/v1
source ~/Git/Thesis/.venv-p08/bin/activate
python3 scripts/m08_application_track_a.py \
    --checkpoint ../../Loihi_Digital_Twin/v3/artifacts/p06_a3_candidate_seed20261013 \
    --pixels "$HOME/Thesis_Evidence/p08_a3_2_stage1024_20261019T003150Z/p07_a4_pixels_raw.bin"
```

**Expected (not observed for the original local files):** `TRACK_A_TWO_MODES_PC_PARITY_ONLY`, ordinal 0, 42 neurons, 26 ticks and 1,092 neuron-tick checks. This command checks pinned model/pixels and compares the two PC modes against the independent reference; it does not yet exercise specialized RTL or physical inference. **If it fails:** preserve output, inspect the exact prerequisite or mismatch; do not regenerate missing originals, retrain, or run hardware. **Local dependency:** existing v3 environment/checkpoint and original matched TRAIN-derived pixel pool; their presence and local results have not been verified here.

### References for resumption

Read [AGENTS.md](../AGENTS.md), [roadmap](../roadmap.md) and the [architecture/comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md). Use the [handoff protocol](../development/HANDOFF_PROTOCOL.md) and [stable continuation prompt](../development/templates/CONTINUATION_PROMPT.md) for subsequent handoffs. The stable index sections below retain accepted engineering, troubleshooting and earlier runbook navigation. The old checkpoint is recoverable at the inspected parent revision; a new historical snapshot is unnecessary because no functional gate changed.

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
