# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-15, America/Denver.  
**Session mode:** Handoff-only — owner requested transfer to a new development chat after full1024 acceptance/comparison; no new functional implementation or hardware operation in this increment. Next chat uses the normal continuation prompt.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`.  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; base `agent/neuromorphic-accelerator-v1-m08-d3d3a-page-ownership`; preserve stacked #93/#94.  
**Inspected pre-handoff HEAD:** `a35e021c3174754d9e9f6c8950472800c324eeac` (documentation-only population acceptance/comparison).  
**Last functional / accepted physical owner revision:** `f3e89cab1d0cd2c1824f92967bfc2b6cae7357d2`. Owner's actual worktree and persistent disk guards not accessible here; preserve local changes.  
**Current milestone:** M08.5.5 ACTIVE — full1024 Option A Track B baseline and descriptive twin comparison ACCEPTED. Only separate selected trace ordinal 1023 and closeout remain. M08.5.4 CLOSED.  
**Next milestone:** Phase 3 lifetime/control-path study after closeout, then M08.6 Option B; M08.7 formal comparison remains later. Follow the [owner-approved sequence](../docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md).

### Objective and completed work

Establish a physically measured baseline on the frozen 784→1000→10 Track B model (1010 neurons, eight PL lanes, 26 ticks, PS-assisted synaptic accumulation/routing). The [full1024 physical acceptance and comparison](../docs/M08_5_5_TRACK_B_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_15.md) is the canonical result and evidence inventory: independently inspected actual original, 194/194 ledger, all 10240 counts and 1024 predictions match original scalar oracle, six DDR readbacks exact, 27648 commands, 2729705472 accounted bytes, no deadline violation or RCU/lockup warnings. First 1023 ordinary frames: median 349.651837 ms, nearest-rank P95 358.015701 ms; all-image service-window throughput 2.867879 images/s. Frozen V2 authenticate-once twin median 7225.137459 ms gives descriptive 20.66× median ratio, not a paired/repeated or PL-only speedup. Timing/tracing/protection differ. Raw twin timing is owner-local and not necessary for this scoped closeout; no new twin run. Original scalar oracle was reopened from the physical archive; no official TEST access.

Earlier [trace-one pilot](../docs/M08_5_5_TRACK_B_TRACE1_PHYSICAL_ACCEPTANCE_2026_12_14.md) independently passed 26260 rows / 78780 fields on ordinal 0 (347.944020 ms); [three-image trace-off pilot](../docs/M08_5_5_TRACK_B_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_14.md) independently passed all 30 counts and three predictions in one retained session. Neither is the still-pending selected trace on ordinal 1023. All three consumed physical experiments and accepted native build chains remain immutable.

### Verification and acceptance

| Boundary | Revision / evidence | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| Trained source / C and RTL | [source/native geometry](../docs/M08_5_5_TRACK_B_NATIVE_GEOMETRY_SOURCE_2026_12_14.md) | Owner original one/three-frame trained C/Icarus parity PASS; accepted source/geometry records | Reuse, do not repeat for resumption; test new selected-input derivation |
| Trace-on native and physical | [trace-one acceptance](../docs/M08_5_5_TRACK_B_TRACE1_PHYSICAL_ACCEPTANCE_2026_12_14.md) | Accepted exact bit/XSA, scoped route/clock, protected FSBL/PMU, BL31, pack, trace-one physical ordinal0; 16150 LUT, 9745 FF, 100MHz route target | Reuse only proved-identical artifacts; distinct selected-image payload binding |
| Trace-off native | [full1024 Linux/BL31](../docs/M08_5_5_TRACK_B_FULL1024_BL31_NATIVE_2026_12_14.md), [exact package](../docs/M08_5_5_TRACK_B_FULL1024_PHYSICAL_GATE_2026_12_14.md) | Accepted exact Linux/firmware/pack; 11756 LUT, 9004 FF, WNS/WHS +1.672/+0.015 ns, reported timing scope only | No rebuild or reroute of accepted baseline |
| Functional CI | `f3e89cab1d0cd2c1824f92967bfc2b6cae7357d2`, [M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49414189801/job/152097261657) | 18/18 push/PR PASS; 1272 tests, 1269 PASS/3 skipped, five focused physical-gate tests PASS | New functional revision needs its own tests and CI |
| Pre-handoff documentation CI | `a35e021c3174754d9e9f6c8950472800c324eeac`, [push M08](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49557090493), [PR M08](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49557112345) | At handoff inspection: 16/18 success, 2 pending, 0 other completed; no changed functional code | Recheck exact live CI, including resulting handoff commit |
| Population hardware and measurement | [full1024 acceptance](../docs/M08_5_5_TRACK_B_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_15.md) | Independent physical and numerical acceptance; twelve consumed guards; descriptive same-workload comparison accepted | Selected ordinal1023 full trace only; no full1024 replay |
| Phase 3 | [lifetime qualification study](../docs/M08_5_4_PHASE2C_LIFETIME_QUALIFICATION_2026_12_11.md), [approved sequence](../docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md) | Source study, 49 exchanges test-only; no deployment accepted | Preserve all 96 exchanges/LIVE until replacement obligations proved |

### Outstanding issues and do-not-repeat constraints

- Preserve all twelve consumed attempt guards, exact originals, first failures and native workspaces. The previous independent reviews are recorded in the acceptance documents; this handoff did not reopen the original archives or inspect the owner's disk. Persistent copies must be verified in the next exact gate, including the twelfth guard. No replay, guard deletion, automatic retry or warm rearm.
- Primary remaining experiment is ordinal 1023 (TRAIN index 42925), raw 784-byte pixel SHA256 `a20102b38cf5fc2f33c1c98e051ea2151acb64a262cd879c30d5fe52743e1`; counts `[25,0,0,0,0,0,0,0,0,0]`, prediction 0, original scalar FNV64 `0xF615552903E6C50F`. Its already accepted **untraced** service is 353.650857 ms. Separate trace-enabled cold session is required; never include this trace timing in the 1023 ordinary distribution.
- Trace is fixed at synthesis and trusted binding. Reuse the accepted trace-one bitstream and protected FSBL/PMU only with exact verified byte identities; do not use trace-off PL or edit earlier accepted artifact pins. The existing trace-one launcher is consumed and hard-pinned to ordinal0, not a selected-image launcher. Reuse unchanged DT/initrd/BL33 or other native artifacts only after actual equivalence checks; workload-dependent Linux and new BL31 binding require distinct preparation. Avoid needless Vivado/Vitis work. The prior owner-object pin typo is corrected and accepted; preserve the first failure rather than replay it.
- Preserve original signed24/signed64 semantics, 25 injection ticks plus drain, previous-hidden causality, first argmax, exact original pixels/model/order, no golden outputs on device. ABI 0x10000, 1MiB reservation, 97536-byte DMA window, 96 exchanges/LIVE, five-second/image deadline. No blanket CDC/lifetime/global-drain/allocation-release or generic safe reuse claim. Cold one-shot CLI, exact gate, actual cooling and supervision, no post-release debugger contact. No merge, frozen twin modification or Phase3 deployment before closeout. Follow [AGENTS](../AGENTS.md) rather than historical commands.

### Next concrete development task

**Goal:** Implement the distinct ordinal1023 trace-one workload/Linux/binding preparation as the next coherent offline increment, then qualify the new package and complete the remaining M08.5.5 physical trace. Do not launch old pilot or full1024 scripts.  
**Relevant actual sources:** [full1024 Linux builder](../scripts/m08_application_track_b_full1024_linux.py) (exact original replay and workload-dependent Linux derivation), [trace-one Linux builder](../scripts/m08_application_track_b_linux.py) (trace-mode overlay and symbol extents), [trace-one UART reviewer](../scripts/m08_application_track_b_uart_review.py) (host-only signed64 recurrence and row comparison), [trace-one physical gate](../scripts/m08_application_track_b_physical.py), [full1024 physical gate](../scripts/m08_application_track_b_full1024_physical.py) (latest eleven-prior-guard verification; extend for the consumed twelfth), [trace-one gate tests](../tests/test_m08_application_track_b_physical.py), [full1024 physical tests](../tests/test_m08_application_track_b_full1024_physical.py). Read actual source before deriving a new gate.  
**Implementation/verification sequence:** Admit exact full1024 physical original and scalar oracle and prior trace-one physical/native originals. Select only the final 784 bytes of the original ordered pool; verify ordinal/source-index/pixel digest and unchanged trained weights/records. Derive a new one-image trace-enabled workload with correct population metadata, independent recurrence and focused mutation tests. Keep comparison oracle host-only; check trace workspace/capture extents and original layout. Reuse verified trace-one outer artifacts, build only changed Linux and bound BL31 inputs, replay native/pack and all twelve guard identities in a distinct exact physical gate. Fresh exact-commit CI, owner-local native evidence and package verification before one supervised cold attempt. No hardware release is created by this handoff.  
**Acceptance / stop condition:** 315204-byte capture (4926 hex lines), 26×1010 = 26260 trace rows / 78780 count-spike-voltage fields, all independently exact; ten output counts and prediction equal original scalar row, check original FNV scope and report whether reproduced, exact DDR readbacks, one retained owner, no terminal or deadline faults. Clearly label separate selected trace and timing. Stop on any mismatch or missing original; preserve evidence. When accepted, record closeout, then proceed to Phase3 source/control audit per approved order (not before). Formal M08.7 remains separate.

### Owner-local verification

Handoff-only: no regression rerun, native build or hardware operation is requested. Pull and inspect the canonical checkpoint, keeping KV260 off:

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
```

Expected branch is the active branch above; if dirty/divergent, preserve changes and stop rather than switching or forcing. The next development chat must supply exact new tests/commands after implementing the distinct selected-image gate.

Existing originals required for resumption (do not regenerate):
- Full1024 physical archive: `~/Thesis_Evidence/M08/m08_track_b_full1024_physical_Tmmn1DjD/original_application_track_b_full1024_physical.tar.gz`, SHA256 `9920a49cbef4b800188d41fe15d309fda8452d74bd979d7565709b489726c3ba`. Contains original scalar oracle, full workload through nested originals, accepted pack and eleven prior guards.
- Trace-one physical archive: `~/Thesis_Evidence/M08/m08_track_b_trace1_physical_VzqBuCIt/original_application_track_b_trace1_physical.tar.gz`, SHA256 `a3b156faf910223035043abc669320a864cba3b517318e8947e29badaefab5b1`. Contains accepted trace-on native chain; prior paths/hashes in its acceptance record.
- Original scalar oracle: `~/Thesis_Evidence/p08_b4_1_full1024_scalar_20261102T143900Z.json`, SHA256 `7e564d188651aeabdc284328ea65705bcb0b5571468b9f70d5dcacaa3f5493b8`; original 802816-byte pixel pool SHA256 `739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e`. Use exact existing sources, not new selection or training.
- Twelfth persistent guard under `~/Thesis_Evidence/M08/`: `m08_application_track_b_full1024_attempt_d2947c0227eeb33d93032bafaa42d672f62533acd85ab2ec0307c322ee46c901.json`, SHA256 `e696c0ab93f527fa85a434f46092def9a758f72da6c18bc944a906071afa78d6`. Verify disk byte identity against physical original plus all eleven earlier guards in future exact physical gate. No board now.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [approved sequence](../docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md), [population acceptance and comparison](../docs/M08_5_5_TRACK_B_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_15.md), [prior trace-one acceptance](../docs/M08_5_5_TRACK_B_TRACE1_PHYSICAL_ACCEPTANCE_2026_12_14.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). Previous checkpoint preserved in Git history; no competing handoff file or redundant historical snapshot needed.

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

Maintain the current branch and PR #95, preserve frozen v3 and prior draft PRs #93/#94; no merge without owner approval. Use actual source reads and exact HEAD CI, report real results and give reproducible VS Code commands. Keep existing original owner files under `~/Thesis_Evidence/M08/` immutable, including failed receipts and consumed one-attempt guards. Only new, changed components require fresh native builds; do not rebuild or rerun accepted artifacts by default. For a changed application image, validate exact build inputs, native source/route/DRC/timing and payload compatibility before any board launch. Retain exact archive gate, one cold approved CLI attempt, exclusive UART/PTY, actual fan cooling and supervision, no post-release debugger access, power off on completion or failure. Do not require a free-text cooling observation or a repeated chat approval for already authorized future physical tests. No automatic retry, warm rearm, allocation free, flash or unproven DMA ownership. Existing single-use correctness does not prove global drain or general release. Changed memory geometry/protection must be separately reviewed. Historical specifics: [protected HP0 and cooling](../docs/M08_5_HP0_PROTECTION_AND_COOLING_2026_11_30.md), [Test4 native pack](../docs/M08_5_TEST4_FULL_NATIVE_PACK_2026_12_02.md), [physical authorization history](../docs/M08_5_TEST4_FULL_PHYSICAL_AUTHORIZATION_2026_12_02.md).

## Historical handoffs and archive

- [Pre-Nov 20 full chronology](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_11_20.md) — original chronology preserved, with relative links repaired during relocation; exact original revision linked.
- [Nov 20–Dec 2 pre-cleanup roadmap snapshot](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_12_02.md) — entire displaced roadmap, including native reports, chronology, SHA records and old pending instructions; link destinations rebased, original Git revision linked.
- [Consolidated Nov 20 handoff](M08_NEXT_CHAT_HANDOFF_CONSOLIDATED_2026_11_20.md), [Nov 21](M08_5_NEXT_CHAT_HANDOFF_2026_11_21.md), [Nov 29](M08_5_NEXT_CHAT_HANDOFF_2026_11_29.md), [Nov 30 boot](M08_5_NEXT_CHAT_HANDOFF_BOOT_INTEGRATION_2026_11_30.md), [Nov 30 physical CSR](M08_5_NEXT_CHAT_HANDOFF_PHYSICAL_CSR_2026_11_30.md), [Dec 1 qualification](M08_5_NEXT_CHAT_HANDOFF_QUALIFIED_COMMISSIONING_2026_12_01.md), [Dec 1 first fault](M08_5_NEXT_CHAT_HANDOFF_TEST3_FIRST_FAULT_2026_12_01.md) — historical context only.
- [Previous README snapshot](archive/README_CHRONICLE_THROUGH_2026_12_02.md) — preserved complete pre-cleanup introduction, old task/status banners, links and verification instructions. The [current README](../README.md) is now a human-facing project introduction; the roadmap remains the current status authority.

The index is selective, not an exhaustive replacement for the hundreds of detailed documents. All existing documents and original evidence remain unchanged. The archive retains any older unique context not captured in this navigation table.
