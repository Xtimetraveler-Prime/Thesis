# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-11, America/Denver.  
**Session mode:** Development — packed-live native route and Linux originals independently accepted offline; exact export/binding-input runner committed, new CI and local verification pending.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), open/draft/unmerged; preserve #93/#94.  
**Inspected starting HEAD / packed route/Linux owner:** `eb4f1b29321a901fc735009492bfbf973d6d9991`; trace-off physical owner `917265cbe1d5aeb231d5e235689370f7eae8fb6c`; trace-on physical owner `03c87e9651f1d45544abdc383bea561ddc80db00`.  
**New export functional revision:** `5b5f26452fda812083da33f3fd5df20c77afac9e`.  
**Current milestone:** M08.5.4 — both trace controls physically accepted; packed-live source and native route/Linux accepted offline.  
**Next gate:** new CI/focused tests, exact checkpoint bit/XSA export and binding-input review. M08.5.5 not begun.

### Objective and completed work

[Packed native acceptance](../docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_ACCEPTANCE_2026_12_11.md) records actual originals: route 923890 B SHA 4ae26fbc319d6a392abe03ca7b315bc77d7eee96e2d548d49473b341b5f00e20 (129/129 ledger); Linux 7203539 B SHA 01acfdc73eb9ebb707b2a2d2121a7e4f34c099d6b28b6257de09105dbb60efb7 (94/94 ledger). All 43 archived source blobs match owner tree and both receipts, exact four generator outputs replayed, six candidate files identical. Compared actual accepted trace-off originals: only bulk/control/route Tcl changes, only effective runtime header changes, eight upstream and all retained inputs/config unchanged. Actual 100 MHz routed 17702/17702 nets, +1.091/+0.013/+3.500 ns setup/hold/pulse, zero DRC/methodology/timing failures. 14212 LUT (+29.64% vs trace-off), 11969 FF (+32.34%), 168 LUTRAM, no BRAM/URAM/DSP; accept extra resources for controlled traffic experiment, no inferred speedup. DCP 10299695 B SHA 47fc0be1b4c8264d885eed627d92034004237fa1a6520c7d58da35c3b355d4d7 (actual bytes owner-local); HWH SHA c8d059eb07c3463fc0c4bdd9b4de501b56f64c9b6df7060fb1768e36204e31b3, actual full XML semantically equal trace-off ignoring root timestamp/indentation, all PS init exact. Actual Linux Image 5500936 B SHA 450f7cc0310ab9c0dd37e5cd3d8fb08d5758207d7f943d78a254b1cfd2e448a5, padded 6160384 B SHA 77db12c00083f9dd51406d8c50343ab628f13d244a81d6e4604781b921d28f6e. Independently reconstructed Image from vmlinux; all four frozen arrays exact in owner.o and linked vmlinux, config/layout/owner unchanged, timing and cond_resched relocations verified; no build warnings. 

[New export runner](../scripts/m08_application_track_a_packed_live_export.py) pins exact accepted originals, replays source delta and prior trace-off receipts, both consumed physical guards, exact actual DCP/project/source copies, HWH/PS compatibility. Export Tcl only two route counts and timing tuple changes; no reroute. Exact XSA bit/HWH/PS init; derive binding from accepted trace-off nested native pack, only bit and Image SHA change, preserve header/trace/geometry and all retained boot inputs. Five focused synthetic tests pending; no vendor build or physical authorization.

### Verification and acceptance

| Boundary | Revision / evidence | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| Source / real RTL | eb4f1b2, [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48794844212/job/150017154020), [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48794856527/job/150017195363) | 18/18 CI, each 1044 PASS + one inherited skip, four native tests and packed C/RTL marker PASS; no separate local transcript | New export tests and exact-head CI |
| Native | [packed native acceptance](../docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_ACCEPTANCE_2026_12_11.md) | Actual packed route/Linux ACCEPTED offline, 14212 LUT, 11969 FF, +1.091/+0.013 ns | Exact bit/XSA export and binding inputs, then BL31 only |
| Physical | [trace-on](../docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md), [trace-off](../docs/M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md) | Both full1024 exact parity, trace-off 284.484 ms median/284.782 ms P95, 3.51494 images/s; same 125696 B/frame; no trace-off speedup | Dedicated packed full1024 physical after package review |
| Measurement | [packed-live source](../docs/M08_5_4_TRACK_A_PACKED_LIVE_SOURCE_2026_12_11.md) | 56576 B/frame simulated (-54.99%), 194 reads/27 writes, no physical result | Physical traffic/latency, then separate timing attribution; optimize aggregation resources later |

### Outstanding issues and do-not-repeat constraints

- Preserve accepted physical originals and all consumed guards: trace-off 7331a435c31a37b30161115c066d6da6ed417123581fb4d7902e346885767735, trace-on 95b144f4..., timeout 15520d40... . No repetition of accepted builds or controls. Keep packed route workspace `~/Thesis_Evidence/M08/m08_application_track_a_packed_live_route_vJg6PZw8/` and actual DCP; no reroute for export.
- Export offline only. Retained FSBL/PMU inputs checked exactly; actual new BL31/binding and inventory/loader require separate review. If export succeeds but later check refuses, preserve artifact and diagnose without repeating accepted work. No board access, warm retry, guard deletion, allocation release or global drain claim.
- Frozen twin, weights, validation inputs and TEST partition untouched, no merge or new branch. Timing instrumentation deliberately unchanged; measure component overhead in separate profile after controlled packed run. No assumed DDR or secure exchange latency contribution.

### Next concrete development task

**Goal:** exact packed bit/XSA and binding-input original review, then BL31-only native package.  
**Relevant files:** [runner](../scripts/m08_application_track_a_packed_live_export.py), [tests](../tests/test_m08_application_track_a_packed_live_export.py), [native acceptance/runbook](../docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_ACCEPTANCE_2026_12_11.md).  
**Sequence:** exact-head CI/local focused tests; board-off export from actual pinned routed checkpoint, upload original, review bit/XSA/header and two-hash binding delta. Then BL31-only build, comparative machine-code and payload inventory review, distinct cold one-shot launcher and packed capture reviewer. No new physical launch until all gates.  
**Stop:** no reroute or Linux rebuild; preserve original and workspace even if failed.

### Owner-local verification

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_packed_live_export.py' -v
```

Expected five tests OK, not yet observed. After new exact-head CI/local PASS, execute board-off export commands in [native acceptance/runbook](../docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_ACCEPTANCE_2026_12_11.md); expected M08_TRACK_A_PACKED_LIVE_EXPORT_BINDING_INPUTS_REVIEW_ONLY. Upload original_track_a_packed_live_export.tar.gz even if failed. No hardware test yet.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [packed native acceptance](../docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_ACCEPTANCE_2026_12_11.md), [trace-off physical acceptance](../docs/M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Prior checkpoints preserved in Git; no competing active handoff.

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
