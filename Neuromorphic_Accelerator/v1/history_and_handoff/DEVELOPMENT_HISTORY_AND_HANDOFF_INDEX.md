# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [native TF-A acceptance and capture oracle](../docs/M08_6_3C6_TRACK_A_TFA_ACCEPTANCE_AND_CAPTURE_ORACLE_2026_12_15.md), [capture acceptance and offline loader](../docs/M08_6_3C6_TRACK_A_CAPTURE_ACCEPTANCE_AND_LOADER_2026_12_15.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-15, America/Denver.  
**Session mode:** Handoff-only completed; next chat resumes development toward first supervised Option B Track A physical correctness pilot. No release or hardware access in this handoff.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`.  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-phase3-lifetime`, [PR #96](https://github.com/Xtimetraveler-Prime/Thesis/pull/96), verified open/draft/unmerged against main; preserve #93–95.  
**Inspected pre-handoff HEAD / last functional revision:** `a63621b6ea7c52b1434e54742052b60ce1074191`. Subsequent handoff commit documentation-only; verify actual current HEAD and CI. Owner worktree cleanliness not observed.  
**Last accepted native route:** `2d46b83855b5101de9eca6d66324ca6ef760a8f3` (Option B Track A C.5).  
**Last accepted physical:** `a4f4007ef0ab42366c14611738f5424bc54b4b09` (Option A final selected trace).  
**Current milestone:** M08.6.3C.6 ACTIVE — Track A native FPGA, Linux/bit/XSA, protected FSBL/PMU, NBO1 TF-A, capture oracle and loader accepted offline; owner cold gate offline PASS, trained replay supplied/independently scope-checked. Release locked: incorrect PIXELS_SHA in current launcher and exact release qualification remain. Track B route FAIL. M08.5.5 and Phase 3 CLOSED (keep 96), M08.6.1/6.2 closed offline.  
**Next milestone:** M08.6.4 first supervised Option B Track A correctness-only inference after release correction/qualification. Separate Track B timing repair before scaled physical execution; M08.7 matched evaluation later.

### Objective and completed work

[Trained replay and physical handoff](../docs/M08_6_3C6_TRACK_A_TRAINED_REPLAY_AND_PHYSICAL_HANDOFF_2026_12_15.md) records original report digest, exact owner cold-gate PASS, 17/17 CI at functional revision, independent actual pixel/event/traffic checks, and a specific 63-character pixel-pin error discovered during handoff. [Loader acceptance and locked cold launcher](../docs/M08_6_3C6_TRACK_A_LOADER_ACCEPTANCE_AND_COLD_GATE_2026_12_15.md) records 143/143 receipt, exact historical Tcl delta, all nine staged files and six DDR spans, XSDB smoke and one-shot host implementation. Owner wants physical test next in new conversation; no functional change in this handoff.

### Verification and acceptance

| Boundary | Actual status and scope | Outstanding |
| --- | --- | --- |
| Functional CI `a63621b` | 17/17 PASS; [M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49667966960/job/152984073573): 1369/1372 M08, 2255/2258 full, 3 skips each; 4 cold gate tests PASS, M07 40 PASS, 96 LIVE fault-position checks PASS | Handoff/release-head CI separately |
| Trained ordinal0 repaired AXI replay | Actual original JSON inspected; exact 1269 bytes SHA256 `f6a9dd9d443866f9ef3160982c6114b5d966698a82cdfc937ee9e16b22600dbe`; both tracks, 3 frames, trace-invariant traffic and zero empty traffic; independently checked actual pixel bytes and burst geometry; simulation only | Current launcher bad pixel pin; fix, real report validator, exact release pin; no replay repeat |
| Track A native route | Accepted 100MHz +0.116/+0.012ns, 0 failing endpoints | No repeat |
| Track B native route | WNS -1.208ns, WHS +0.016ns, 49349 setup endpoints; original accepted failure | Separate timing repair/proof/new route; no unchanged reroute |
| Track A Linux, export, baseline boot, protected FSBL/PMU | All accepted original native artifacts; linked config, DT, XSA/bit/PS init reviewed | No repeat |
| NBO1 TF-A and capture oracle | Actual native ELF/linked binding, 186/186 ledger; oracle 122/122, 26276 B/6552 fields byte exact | No repeat |
| Offline NBO1 loader | Actual 143/143 ledger; exact transport, two DT padding bytes, native XSDB smoke; ACCEPTED | No repeat |
| Owner-local cold gate | OWNER REPORTED PASS `M08_OPTION_B_TRACK_A_COLD_GATE_OFFLINE_ONLY`; expected pack/runner/manifest; no replay included; no consumed new guard | Correct pin, qualify actual report, check historical guards/XSDB smoke, exact release head CI. Owner-local focused test transcript not supplied; CI confirms current tests |
| Option B physical | NOT RUN; no new guard consumed according to owner offline result | M08.6.4 correctness-only pilot after exact release |
| Measurement | NOT MEASURED physical service latency; replay cycles are simulation | Separate reviewed timing instrumentation, matched M08.7 comparisons |

### Outstanding issues and do-not-repeat constraints

- **First actionable defect:** `scripts/m08_option_b_track_a_physical.py` PIXELS_SHA is 63 characters. Correct to actual `5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3` (confirmed by hashing actual archived pixels); current synthetic test self-references wrong constant. See [technical record](../docs/M08_6_3C6_TRACK_A_TRAINED_REPLAY_AND_PHYSICAL_HANDOFF_2026_12_15.md). Do not change the original replay. Do not request another trained replay.
- Release remains `RELEASE_REVIEWED=False`, `TRAINED_REPLAY_SHA=None`. Current verify-only does not check prior guard chain or fresh XSDB smoke. Next chat should qualify these offline and address release test assumption before enabling exact pin. No automatic launch from this handoff.
- Existing owner pack: `~/Thesis_Evidence/M08/m08_option_b_track_a_native_pack_lWoiPXHW/original_option_b_track_a_native_pack.tar.gz` SHA256 `3ae27376c296bfb1f5e890aa381eac83cd79af421a77e18cae6aaff89a1ba186`. Existing trained replay file location unknown (uploaded actual original inspected; find by SHA below). Do not repeat accepted native route/export/Linux/FSBL/PMU/TF-A/capture/loader or any prior physical attempt; preserve first failures. Track A route original `~/Thesis_Evidence/M08/m08_option_b_native_route_a_fnYQPlY8/original_option_b_native_route.tar.gz`, SHA256 `1460e20f5b546ec67ddbefd926c67836804a659d342bfdb2e6c14633847a5b19`, DCP SHA256 `31498a897480202de0dadb507080f87fa0fc88837ce5ffb5d05e75e28db60020`.
- Frozen twin, Option A, 13 consumed guards, 96 LIVE exchanges, retained ownership and fault semantics unchanged. Original TRAIN pool SHA256 `739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e`; no TEST, retrain, golden inputs, delay of fault authority without proof, merge, allocation release, flash or warm rearm. See AGENTS and accepted final Option A physical record. No physical authorization inferred from historical receipts.

### Next concrete development task

**Goal:** qualify the exact release for the first supervised cold Option B Track A ordinal0 traced correctness pilot (M08.6.4), then independently accept the physical receipt.  
**Relevant files:** [launcher](../scripts/m08_option_b_track_a_physical.py), [tests](../tests/test_m08_option_b_track_a_physical.py), [loader](../scripts/m08_option_b_track_a_native_pack.py), [capture oracle](../scripts/m08_option_b_track_a_capture_review.py), [final accepted Option A guard chain](../scripts/m08_application_track_b_selected_trace_physical.py), [technical record](../docs/M08_6_3C6_TRACK_A_TRAINED_REPLAY_AND_PHYSICAL_HANDOFF_2026_12_15.md).  
**Sequence:** verify actual branch/CI; correct pixel pin and independent regression (including actual report); review the full prior-guard/owner preflight, exact current XSDB path and fresh offline terminal smoke and fault/one-shot checks; explicitly test both locked and reviewed release states without touching real guards. Commit reviewed exact report SHA release pin only after these checks, qualify exact new head CI and owner offline preflight. The next instance provides the exact one-shot CLI commands only after release gate passes, with board initially off, JTAG boot 0/0, physical cooling and operator supervision, exclusive UART, quiet gate and explicit cold CLI approval. No manual Tcl, automatic retry or post-release debugger access.  
**Acceptance / stop condition:** one cold session, one release, verified six DDR readbacks and stage snapshots, complete UART structural evidence, exact 26276-byte capture / 6552 fields / prediction1 / counts [0,25,0,0,0,0,0,0,0,0] / 1413 read bursts / 42000 bytes / zero writes; seal and independently review original even on failure, power off and stop. This pilot is correctness only, not timing. Do not progress to population or Track B hardware before its own gate.

### Owner-local verification

These commands are offline only and use the current locked implementation. The actual owner verify-only already passed without replay; do not rerun that unchanged test just for resumption. After the next functional correction, use the exact original with replay to qualify the changed launcher. No physical command authorized here.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git fetch origin
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
BASE="$HOME/Thesis_Evidence/M08"
PACK="$BASE/m08_option_b_track_a_native_pack_lWoiPXHW/original_option_b_track_a_native_pack.tar.gz"
sha256sum "$PACK"
find "$BASE" -name axi_timing_repair_review.json -type f -exec sha256sum {} \;
```

Expected pack SHA above; choose original replay SHA `f6a9dd9d443866f9ef3160982c6114b5d966698a82cdfc937ee9e16b22600dbe`. Set REPLAY to that actual path. Do not regenerate or reformat the JSON. After pixel correction, run focused unittest discovery `python3 -m unittest discover -s tests -p 'test_m08_option_b_track_a_physical.py' -v` and `python3 scripts/m08_option_b_track_a_physical.py --verify-only --pack "$PACK" --replay "$REPLAY"`. Current uncorrected source will refuse the actual replay hash; this is a known blocker, not a reason to retry native stages. Expected offline marker `M08_OPTION_B_TRACK_A_COLD_GATE_OFFLINE_ONLY`, replay_schema_checked true, correct trained digest, no board access or guard reserved; exact release preflight additionally required as specified above. Stop on any mismatch. Do not execute generated Tcl directly.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [trained replay and physical handoff](../docs/M08_6_3C6_TRACK_A_TRAINED_REPLAY_AND_PHYSICAL_HANDOFF_2026_12_15.md), [loader acceptance and cold gate](../docs/M08_6_3C6_TRACK_A_LOADER_ACCEPTANCE_AND_COLD_GATE_2026_12_15.md), [capture acceptance and offline loader](../docs/M08_6_3C6_TRACK_A_CAPTURE_ACCEPTANCE_AND_LOADER_2026_12_15.md), [native TF-A acceptance and capture oracle](../docs/M08_6_3C6_TRACK_A_TFA_ACCEPTANCE_AND_CAPTURE_ORACLE_2026_12_15.md), [Track B route and native Linux](../docs/M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md), [Option A final accepted physical and guard closeout](../docs/M08_5_5_TRACK_B_SELECTED_TRACE_PHYSICAL_ACCEPTANCE_AND_CLOSEOUT_2026_12_15.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Previous checkpoints preserved in Git history.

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
