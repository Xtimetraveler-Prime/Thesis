# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-15, America/Denver.  
**Session mode:** Development / native Option B TF-A candidate, PC-only; no board or merge.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`.  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-phase3-lifetime`, [PR #96](https://github.com/Xtimetraveler-Prime/Thesis/pull/96), verified open/draft/unmerged against main; preserve #93–95.  
**Inspected parent:** `61a96efa1ebe7c705d9816644a69f5ba9b3f732b`; first TF-A attempt stopped at stale Option A workload key before native build; corrected source and regression added. Verify current HEAD and CI.  
**Last accepted native route:** `2d46b83855b5101de9eca6d66324ca6ef760a8f3` (Option B Track A C.5).  
**Last accepted physical:** `a4f4007ef0ab42366c14611738f5424bc54b4b09` (Option A final selected trace).  
**Current milestone:** M08.6.3C.6 ACTIVE — Track A disabled Linux and exact bit/XSA export ACCEPTED; baseline boot inputs ACCEPTED; protected FSBL ACCEPTED; NBO1 TF-A candidate; Track B timing FAIL. M08.5.5 and Phase 3 CLOSED (keep 96), M08.6.1/6.2 closed offline, prior 6.3 scoped results retained.  
**Next milestone:** finish native Option B Track A integration before M08.6.4 physical inference; separate Track B timing repair before scaled physical execution; M08.7 matched evaluation later.

### Objective and completed work

[Protected FSBL acceptance and TF-A candidate](../docs/M08_6_3C6_TRACK_A_PROTECTED_FSBL_ACCEPTANCE_AND_TFA_2026_12_15.md): original 122/122 ledger, actual changed ELF and linked config equal to prior PMU, fixed handoff symbol, original payloads identical. New exact NBO1 boot binding, offline enabled-owner DT, 96-check host regression and isolated native TF-A build/inventory runner. No physical permission. [First native TF-A refusal and workload-name correction](../docs/M08_6_3C6_TRACK_A_TFA_WORKLOAD_NAME_FIX_2026_12_15.md): exact Option B header restored; all ten original payloads independently compared.

### Verification and acceptance

| Boundary | Result | Outstanding |
| --- | --- | --- |
| Previous C.6 / handoff CI | 17/17 each on 8cafd1a / 822c756; M08 handoff job 1336 PASS/3 skips, full 2222 PASS/3 skips | New changed-head CI separate |
| Macro fix | Actual host cc PASS and exact cfe7733 CI 17/17; corrected native Linux compiled | No repeat |
| Trained ordinal0 repaired AXI replay | Original JSON not supplied | Reuse existing report if present; run only if absent |
| Track A native route | Accepted 100MHz +0.116/+0.012ns | No repeat; exact owner-local checkpoint required for export |
| Track B native route | Original 85/85 ledger and 19/19 sources verified; WNS -1.208ns, WHS +0.016ns, 49349 setup endpoints | Separate timing repair/proof/new route; no repeat unchanged failure |
| Track A Linux | Corrected archive 82/82 ledger, actual AArch64 linked arrays/ELF Image/disabled DT verified | ACCEPTED offline; no repeat |
| Track A export | Original 42/42 ledger, exact bit/XSA and HWH/PS init; reopened route +0.116/+0.012ns | ACCEPTED offline; no repeat |
| Baseline boot inputs | Original 123/123 ledger, linked FSBL config exact to prior PMU; disabled DT | ACCEPTED offline; no repeat |
| Protected FSBL | Actual protected ELF/config/handoff and original payloads verified | ACCEPTED offline; no repeat |
| Native NBO1 TF-A | Source candidate and tests | First owner attempt failed pre-build on stale header name; corrected gate; new CI and fresh retry pending |
| Option B physical/TF-A | No native bound service or physical result | NBO1 TF-A binding, capture oracle/timing and release review |

### Outstanding issues and do-not-repeat constraints

- Preserve original failure archives and workspaces (see technical record) and previously accepted A route at `~/Thesis_Evidence/M08/m08_option_b_native_route_a_fnYQPlY8/original_option_b_native_route.tar.gz`, SHA256 `1460e20f5b546ec67ddbefd926c67836804a659d342bfdb2e6c14633847a5b19`; DCP digest `31498a897480202de0dadb507080f87fa0fc88837ce5ffb5d05e75e28db60020`, 8918745 bytes, actual DCP owner-local. Do not reroute A or repeat failed B route unchanged.
- Original `$OUT/nwb1`, `$OUT/option_b_a_pilot`, and `$PIXELS` remain local; original pool SHA256 `739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e` (802816 bytes). No regeneration, retraining, TEST or golden input.
- Preserve frozen twin, Option A, thirteen consumed guards, 96 LIVE exchanges, retained ownership/fault semantics and cold one-shot controls. Only gated offline enabled-owner DT and native BL31 candidate now; no board access, boot or physical release, merge. Track B Linux waits for A Linux review. Do not delay fault authority for timing without proof.

### Next concrete development task

Generate exact NBO1 offline binding and native BL31, then review original inventory before capture oracle/full-service timing and physical release. [Runner](../scripts/m08_option_b_track_a_tfa_native.py), [tests](../tests/test_m08_option_b_track_a_tfa_native.py). Reuse trained replay if present; send JSON. No route, Linux, FSBL or PMU rebuild. No board.

### Owner-local verification

Board off; clean correct branch; fast-forward only.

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
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_a_tfa_native.py' -v
```

After targeted tests (now five), exact CI and trained replay pass, preflight the actual protected original before creating a fresh native directory. Preserve `m08_option_b_track_a_tfa_native_KsjT4bIf` unchanged. Use original native TF-A vendor checkout, cross toolchain and originals:

```bash
BASE="$HOME/Thesis_Evidence/M08"
PROTECTED="$BASE/m08_option_b_track_a_protected_fsbl_1Tmn59oQ/original_option_b_track_a_protected_fsbl.tar.gz"
sha256sum "$PROTECTED"
PYTHONPATH=scripts python3 - "$PROTECTED" <<'PY'
from pathlib import Path
import sys
import m08_option_b_track_a_tfa_native as n
n.accepted(Path(sys.argv[1]).read_bytes(),n.q.current_revision())
print("M08_OPTION_B_PROTECTED_ORIGINAL_PREFLIGHT_PASS")
PY
which aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objdump fdtput
TFA_A=$(mktemp -d "$BASE/m08_option_b_track_a_tfa_native_XXXXXXXX")
python3 scripts/m08_option_b_track_a_tfa_native.py --protected "$PROTECTED" --out "$TFA_A"
cat "$TFA_A/receipt/result.json"
sha256sum "$TFA_A/original_option_b_track_a_tfa_native.tar.gz"
```

Expected M08_OPTION_B_TRACK_A_BL31_NATIVE_PAYLOAD_REVIEW_ONLY; no physical release. Submit original even on failure; no automatic retry.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [C.6 previous native acceptance and workflow](../docs/M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md), [previous failure review and fix](../docs/M08_6_3C6_NATIVE_FAILURES_AND_KERNEL_MACRO_FIX_2026_12_15.md), [Linux acceptance and export](../docs/M08_6_3C6_TRACK_A_LINUX_ACCEPTANCE_AND_EXPORT_2026_12_15.md), [export acceptance and boot inputs](../docs/M08_6_3C6_TRACK_A_EXPORT_ACCEPTANCE_AND_BOOT_INPUTS_2026_12_15.md), [baseline acceptance and protected FSBL](../docs/M08_6_3C6_TRACK_A_BASELINE_ACCEPTANCE_AND_PROTECTED_FSBL_2026_12_15.md), [protected FSBL acceptance and TF-A](../docs/M08_6_3C6_TRACK_A_PROTECTED_FSBL_ACCEPTANCE_AND_TFA_2026_12_15.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Previous checkpoint preserved in Git history.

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
