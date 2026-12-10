# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-10, America/Denver.  
**Session mode:** Verification/documentation and handoff-only completed; next chat may resume normal source/native development, not physical launch.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-m08-matched-experiments`, [PR #95](https://github.com/Xtimetraveler-Prime/Thesis/pull/95), verified open/draft/unmerged; preserve #93/#94.  
**Inspected pre-handoff HEAD / native owner revision:** `5d9b6b9dedb77ddfd601ca5bb454602b6f293be1`  
**Last functional revision:** `00996eebd21e7c17f979f6d176a61cf1080c7837`  
**Current milestone:** M08.5.3 active — original one-image Track A Linux and native FPGA route accepted, exact export/boot package integration pending.  
**Next milestone:** M08.5.4 physical Option A Track A after M08.5.3 and exact new-package gate acceptance.

### Objective and completed work

Owner requested original route archive review and next-chat handoff, not next functional implementation. [Native route technical record](../docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md) now records the independently inspected original Vivado archive, exact source and Linux identity, timing/resources, direct HPM0/HP0/clock/reset/console/fan findings, warnings and bounded acceptance. No source changes in this checkpoint. Exact route is 32 hidden +10 readout, eight lanes, trace enabled, 4,608-byte NAP1 window, 1 MiB proposed protected reservation. Actual route meets 100 MHz constraints; preserve it.

### Verification and acceptance

| Boundary | Revision / reference | Actual status | Outstanding work |
| --- | --- | --- | --- |
| Earlier source/local | [Pre-Vivado record](../docs/M08_5_3_APPLICATION_PRE_VIVADO_2026_12_10.md) and [NPS1 provider](../docs/M08_5_3_APPLICATION_PROVIDER_2026_12_09.md) | Earlier scheduler/bulk/NPC1/Python/NPS1 owner-reported PASS. Native C RTL 3 synthetic frames, 28,444 updates, 18 terminal failures; corrected provider 56 negatives | No new local targeted test logs supplied |
| Actual RTL | 00996ee, [push job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48583575680/job/149283673797), [PR job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48583593485/job/149283745313) | Both 940 tests, 939 pass, one inherited skip; four new native wrapper tests PASS | No changes requiring replay |
| GitHub Actions | 00996ee and owner docs 5d9b6b9 | Both 18/18 PASS; new handoff docs commit CI not yet known at write time | Verify live HEAD/CI |
| Native Linux | [Accepted Linux original](../docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md#accepted-offline-linux-build-not-physical) | ACCEPTED offline AArch64 build, exact original frozen weights and selected input linked, disabled DT/PID1/BL33 | Final DT/console and package |
| Native FPGA | [Accepted native route](../docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md#accepted-offline-native-vivado-route--2026-12-10) | ACCEPTED offline route: 81 ledger entries, 13 source pins, Linux/workload matched; 100 MHz WNS +1.219 ns, WHS +0.015 ns; zero timing failures/DRC/methodology/route errors; 12,957 LUTs, 9,626 FF, 840 LUTRAM, no BRAM/URAM/DSP | DCP bytes owner-local; exact export and new platform/firmware |
| Physical hardware | [Accepted Test4](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) | Separate previously accepted signed16 workload only; NPS1 physical NOT RUN | New exact-package review and one-shot gate |
| Application/measurement | [Comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) | One original image admitted in native Linux; no physical inference, accuracy, latency, energy or measured DDR traffic | M08.5.4, later matched studies |

### Outstanding issues and do-not-repeat constraints

- DCP file itself not included in uploaded archive. Verify owner-local original size/hash and project identity before export; do not blindly trust receipt or rerun implementation. Actual physical PS/HP protection, master identity, allocation, boot/PMU continuity, fan cooling and data parity not established. Small positive hold slack; keep exact checkpoint.
- Route reports include prevalidation BD warning, synthesis declaration-order/unused-port notices and power-estimate warning; detailed scope in technical record. No reason to change accepted RTL simply for warning cleanup. No measured power claim.
- Reuse unchanged accepted Linux and route; no repeat Test4, no change to consumed guard, no inherited signed16 physical authorization. Frozen checkpoint and complete population remain owner-local; no retrain, reselection or official TEST. No merge, board access or release in this handoff. Owner worktree not directly observable.

### Next concrete development task

**Goal:** implement a reproducible NPS1 exact-checkpoint export and application-specific native package integration flow, beginning with offline bitstream/XSA export from the accepted DCP without rerouting.

**Relevant files:** [native route runner](../scripts/m08_application_native_route.py), [route Tcl](../scripts/m08_application_native_route.tcl), [earlier diagnostic export Tcl (reference only)](../scripts/m08_m085_export_diagnostic_bitstream.tcl), [application native staging](../scripts/m08_application_stage_native.py), [package input binding](../scripts/m08_application_prepare_inputs.py), [NPS1 service](../firmware/tfa2025_2/m08_application_custom_svc.c), [static Linux owner](../kernel/m08_application_static_owner.c), [technical record](../docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md).

**Sequence:** verify live branch/CI and existing exact export/native boot mechanics; implement/test an application-specific offline exporter requiring exact original archive/DCP and project source identities, preserving accepted route and Linux outputs. Export bitstream and XSA only from accepted checkpoint/project, verify identities and record original evidence; then build new PS initialization/FSBL, final DT/console, application TF-A/PMU and exact payload binding using the verified static-kernel TCB. Review actual native build/link/map, memory overlap, boot ranges, XMPU/master route, loader and complete package. Do not simply reuse Test4 package/authorization. Preserve failure originals. Generate exact local commands from the new source when implemented.

**Acceptance / stop:** no new physical launch until full package gate reviewed and M08.5.3 accepted. Stop if original DCP/project or artifact identity mismatches; recover original rather than automatically reroute. No export implementation or build performed in this handoff. Standing physical permission is bounded by current exact-package workflow in AGENTS, not authorization from this document.

### Owner-local verification (documentation-only)

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
# Confirm active branch and preserve local changes.
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline

ROUTE="$HOME/Thesis_Evidence/M08/m08_application_native_route_h0GdOY"
sha256sum "$ROUTE/original_application_native_route.tar.gz"
sha256sum "$ROUTE/project/nps1_application_route.runs/impl_1/nps1_application_route_wrapper_routed.dcp"
```

Expected archive SHA256 `a7649aa2c45b3f65c523bbc7510b6b7d6475d05faaaef52bb513f974c38804e6`; expected DCP SHA256 `310ca2e775d1eea88c2dc0a63886cd3f1fd0b732d103706b982d3ce2a8ab193b`, size 9,008,493 bytes. DCP not independently inspected; owner check pending. Keep entire original project directory unchanged. Accepted original Linux archive `~/Thesis_Evidence/M08/m08_application_linux_kj9IBA/original_application_linux_build.tar.gz`, SHA256 `96746f8e35522c28b8edb4c73541cc478e8e7cc86b6b470731ae1e866063fabf`. No native tests or builds required merely to switch chats. On mismatch stop and preserve original evidence.

### References for resumption

[AGENTS.md](../AGENTS.md), [roadmap](../roadmap.md), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [native acceptance](../docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), [stable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). Previous checkpoint is preserved at exact Git parent; no competing current handoff or separate archive needed.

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
