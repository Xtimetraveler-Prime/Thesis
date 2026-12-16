# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [native TF-A acceptance and capture oracle](../docs/M08_6_3C6_TRACK_A_TFA_ACCEPTANCE_AND_CAPTURE_ORACLE_2026_12_15.md), [capture acceptance and offline loader](../docs/M08_6_3C6_TRACK_A_CAPTURE_ACCEPTANCE_AND_LOADER_2026_12_15.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-16 America/Denver  
**Session mode:** development then handoff; baseline accepted, protected FSBL candidate; no physical release  
**Repository:** `Xtimetraveler-Prime/Thesis`  
**Project:** `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-phase3-lifetime`; [PR #96](https://github.com/Xtimetraveler-Prime/Thesis/pull/96) open/draft/unmerged  
**Inspected pre-handoff HEAD:** `f75f2feb4e86dc7afb2b933cb54f693e973f5b19`, exact CI17/17 PASS; new functional increment adds protected FSBL tooling (verify live HEAD and CI)  
**Last routed functional revision:** `94c9fbf26278ca9ef2a8a99e00dd28235d30ef7b`  
**Current milestone:** M08.6.4 ACTIVE; Option B Track A accepted, scaled Track B native route/export/disabled Linux/baseline FSBL accepted; protected FSBL candidate, physical pilot/population outstanding  
**Next milestone:** M08.7 formal matched evaluation after M08.6.4

### Objective and completed work

[Scaled baseline acceptance and protected FSBL](../docs/M08_6_4_TRACK_B_BASELINE_ACCEPTANCE_AND_PROTECTED_FSBL_2026_12_16.md) independently verifies original Q4GcFMmx archive, 132/132 ledger, nested evidence, actual linked PM configuration exact to accepted PMU, disabled console DT, BSP init and APU IPI. Export recovery integrated and PASS. New scaled protected FSBL runner reuses exact compact patch/workspace helpers and pins both nested scaled original inputs. Only generated FSBL build workspace changes; archive immutable. [Track B route acceptance](../docs/M08_6_4_TRACK_B_NATIVE_ACCEPTANCE_AND_EXPORT_2026_12_16.md), [export recovery](../docs/M08_6_4_TRACK_B_EXPORT_RECOVERY_2026_12_16.md), [Linux acceptance](../docs/M08_6_4_TRACK_B_LINUX_ACCEPTANCE_AND_BOOT_INPUTS_2026_12_16.md) remain accepted.

### Verification and acceptance

| Boundary | Actual status / reference | Outstanding |
|---|---|---|
| PC/source | New protected-FSBL candidate; focused tests added, not run in scratch | Exact new CI and local tests |
| Actual RTL | Routed revision real RTL and frozen trained replay accepted; parent real RTL 1409/1411, 2 skips | No RTL change or repeat |
| CI | Baseline `f75f2feb4e86dc7afb2b933cb54f693e973f5b19` 17/17; host 2294/2297, 3 skips; real RTL 1409/1411, 2 skips | New head status must be checked |
| Owner/native | Original scaled baseline and PMU compatibility ACCEPTED; exact route +0.492/+0.011ns; bit/XSA and disabled Linux accepted | Native protected FSBL build and independent archive review |
| Physical | [Compact full1024 accepted](../docs/M08_6_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_16.md); 15 consumed guards | Scaled traced pilot and full population not run |
| Application/measurement | Prior compact timing and parity unchanged; scaled physical performance NOT MEASURED | M08.7 after physical parity |

### Outstanding issues and do-not-repeat constraints

No owner-local workspace access here; exact baseline native workspace must still match its archived sources/ELF/CMake metadata before one patch/build. Preserve baseline Q4GcFMmx and nested originals, accepted route KkOMUToz, failed routes MEOXgge3/tgFcBbIS/lrHWM5oE, export Npx7ysVn (filename-only receipt recovery accepted), Linux q0oYDkRc, original weights 9CDxP4fu, original TRAIN pixel pool and all15 consumed guards. Retain all96 exchanges/LIVE, accepted compact artifacts, frozen twin, sealed TEST. No reroute, bitgen, Linux/baseline/PMU rebuild, standalone export recovery, repeated replay, physical release, allocation release, flash, warm rearm or merge.

### Next concrete development task

**Goal:** Verify new protected-FSBL source and native changed-only build, then review original archive before creating scaled TF-A binding.  
**Relevant files:** [new technical record](../docs/M08_6_4_TRACK_B_BASELINE_ACCEPTANCE_AND_PROTECTED_FSBL_2026_12_16.md), [runner](../scripts/m08_option_b_track_b_protected_fsbl.py), [tests](../tests/test_m08_option_b_track_b_protected_fsbl.py), [accepted compact protected FSBL](../docs/M08_6_3C6_TRACK_A_PROTECTED_FSBL_ACCEPTANCE_AND_TFA_2026_12_15.md).  
**Sequence:** exact new CI and local focused tests; owner native command below only if not already run; independently inspect original protected-FSBL archive, actual linked PM config/handoff/source deltas; then derive scaled TF-A binding/native builder from compact accepted approach, separate capture oracle and cold pilot gates.  
**Stop:** any failed test, archive/workspace mismatch, PM config or link failure; preserve original/failure and inspect, never auto-retry. No target access before exact package qualification.

### Owner-local verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_protected_fsbl.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_a_protected_fsbl.py' -v
```

Expected 4+5 focused PASS; exact new CI must pass. If owner already ran the following, request only existing original archive.

```bash
BASE="$HOME/Thesis_Evidence/M08"
BOOT_B="$BASE/m08_option_b_track_b_boot_inputs_Q4GcFMmx"
command -v vitis
command -v fdtput
command -v aarch64-linux-gnu-readelf
PROTECTED_B=$(mktemp -d "$BASE/m08_option_b_track_b_protected_fsbl_XXXXXXXX")
python3 scripts/m08_option_b_track_b_protected_fsbl.py --baseline "$BOOT_B/original_option_b_track_b_boot_inputs.tar.gz" --out "$PROTECTED_B"
cat "$PROTECTED_B/receipt/result.json"
sha256sum "$PROTECTED_B/original_option_b_track_b_protected_fsbl.tar.gz"
```

Expected `M08_OPTION_B_TRACK_B_PROTECTED_FSBL_REVIEW_ONLY`. Submit original even on failure. No vendor tools in assistant scratch; no new native/physical result claimed. Follow [AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Use the [stable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). Prior checkpoint preserved in Git; no competing active handoff.

## Accepted engineering foundations

| Stage | Canonical documents |
| --- | --- |
| M01–M03 model, residency and oracle | [M01 options](../docs/M01_ARCHITECTURE_OPTIONS.md), [M02 LIF contract](../docs/M02_PROVISIONAL_LIF_CONTRACT.md), [M03 workload/measurement contract](../docs/M03_WORKLOAD_AND_MEASUREMENT_CONTRACT.md) |
| M04–M06 HLS/RTL and state residency | [M04 engine audit](../docs/M04_HLS_ENGINE_AUDIT.md), [M05 acceptance](../docs/M05_ACCEPTANCE_REVIEW_2026_11_09.md), [M06 acceptance](../docs/M06_ACCEPTANCE_REVIEW_2026_11_10.md), [G4 fault closure](../docs/M06_G4_DISCARD_RESTORE_ACCEPTED_CLOSEOUT_GATE_2026_11_10.md) |
| M07 cache/scheduler and model controls | [Acceptance](../docs/M07_ACCEPTANCE_REVIEW_2026_11_10.md), [prior-art configurations](../docs/M07_PRIOR_ART_CONFIGURATION_COMPARISON.md) |
| M08.1–4 physical bring-up and host paging | [Phased plan](../docs/M08_PHASED_HARDWARE_PLAN.md), [successful bitstream methods](../docs/M08_KV260_SUCCESSFUL_BITSTREAM_METHODS_2026_11_20.md), [raw FIFO physical](../docs/M08_D3D2E_OWNER_PHYSICAL_ACCEPTANCE_2026_11_20.md), [M08.4 accepted original](../docs/M08_4_FIRST_OWNER_PAGED_NEURAL_PHYSICAL_2026_11_20.md) |
| M08.5 protected real DDR | [Kernel ownership strategy](../docs/M08_5_KERNEL_DMA_OWNERSHIP_STRATEGY_2026_11_20.md), [secure authority](../docs/M08_5_SECURE_AUTHORITY_2026_11_30.md), [volatile boot and route acceptance](../docs/M08_5_VOLATILE_BOOT_AND_ROUTE_ACCEPTANCE_2026_11_30.md), [Test2 and provider](../docs/M08_5_PHYSICAL_TEST2_ACCEPTANCE_AND_TEST3_PROVIDER_2026_12_01.md), [Test3 accepted](../docs/M08_5_TEST3_PASS_TEST4_FULL_INFERENCE_2026_12_02.md), [Test4 full original acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) |
| M08.5.4 physical MNIST | [One-image full trace](../docs/M08_5_4_TRACK_A_PHYSICAL_ACCEPTANCE_2026_12_10.md), [four-image full trace](../docs/M08_5_4_TRACK_A_POPULATION_2026_12_10.md), [accepted full1024 timed baseline](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md) |
| M08.5.5 scaled Track B | [Trace-one physical acceptance](../docs/M08_5_5_TRACK_B_TRACE1_PHYSICAL_ACCEPTANCE_2026_12_14.md), [distinct source/native geometry](../docs/M08_5_5_TRACK_B_NATIVE_GEOMETRY_SOURCE_2026_12_14.md) — one- and three-image scoped acceptance; full1024 pending |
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

Maintain the branch and PR identified in the Current handoff, preserve frozen v3 and prior draft PRs #93/#94/#95; no merge without owner approval. Use actual source reads and exact HEAD CI, report real results and give reproducible VS Code commands. Keep existing original owner files under `~/Thesis_Evidence/M08/` immutable, including failed receipts and consumed one-attempt guards. Only new, changed components require fresh native builds; do not rebuild or rerun accepted artifacts by default. For a changed application image, validate exact build inputs, native source/route/DRC/timing and payload compatibility before any board launch. Retain exact archive gate, one cold approved CLI attempt, exclusive UART/PTY, actual fan cooling and supervision, no post-release debugger access, power off on completion or failure. Do not require a free-text cooling observation or a repeated chat approval for already authorized future physical tests. No automatic retry, warm rearm, allocation free, flash or unproven DMA ownership. Existing single-use correctness does not prove global drain or general release. Changed memory geometry/protection must be separately reviewed. Historical specifics: [protected HP0 and cooling](../docs/M08_5_HP0_PROTECTION_AND_COOLING_2026_11_30.md), [Test4 native pack](../docs/M08_5_TEST4_FULL_NATIVE_PACK_2026_12_02.md), [physical authorization history](../docs/M08_5_TEST4_FULL_PHYSICAL_AUTHORIZATION_2026_12_02.md).

## Historical handoffs and archive

- [Pre-Nov 20 full chronology](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_11_20.md) — original chronology preserved, with relative links repaired during relocation; exact original revision linked.
- [Nov 20–Dec 2 pre-cleanup roadmap snapshot](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_12_02.md) — entire displaced roadmap, including native reports, chronology, SHA records and old pending instructions; link destinations rebased, original Git revision linked.
- [Consolidated Nov 20 handoff](M08_NEXT_CHAT_HANDOFF_CONSOLIDATED_2026_11_20.md), [Nov 21](M08_5_NEXT_CHAT_HANDOFF_2026_11_21.md), [Nov 29](M08_5_NEXT_CHAT_HANDOFF_2026_11_29.md), [Nov 30 boot](M08_5_NEXT_CHAT_HANDOFF_BOOT_INTEGRATION_2026_11_30.md), [Nov 30 physical CSR](M08_5_NEXT_CHAT_HANDOFF_PHYSICAL_CSR_2026_11_30.md), [Dec 1 qualification](M08_5_NEXT_CHAT_HANDOFF_QUALIFIED_COMMISSIONING_2026_12_01.md), [Dec 1 first fault](M08_5_NEXT_CHAT_HANDOFF_TEST3_FIRST_FAULT_2026_12_01.md) — historical context only.
- [Previous README snapshot](archive/README_CHRONICLE_THROUGH_2026_12_02.md) — preserved complete pre-cleanup introduction, old task/status banners, links and verification instructions. The [current README](../README.md) is now a human-facing project introduction; the roadmap remains the current status authority.

The index is selective, not an exhaustive replacement for the hundreds of detailed documents. All existing documents and original evidence remain unchanged. The archive retains any older unique context not captured in this navigation table.
