# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-15, America/Denver.  
**Session mode:** Development / native failure repair, PC-only; no board or merge.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`.  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-phase3-lifetime`, [PR #96](https://github.com/Xtimetraveler-Prime/Thesis/pull/96), verified open/draft/unmerged against main; preserve #93–95.  
**Inspected parent:** `822c756d161310a8fed7a87f3de01255e27250e8`; this increment changes only the C observation member/capture writer, macro regression and documentation. Verify actual new HEAD and CI on resumption.  
**Last accepted native route:** `2d46b83855b5101de9eca6d66324ca6ef760a8f3` (Option B Track A C.5).  
**Last accepted physical:** `a4f4007ef0ab42366c14611738f5424bc54b4b09` (Option A final selected trace).  
**Current milestone:** M08.6.3C.6 ACTIVE — Track A disabled Linux compiler fix; Track B timing FAIL. M08.5.5 and Phase 3 CLOSED (keep 96), M08.6.1/6.2 closed offline, prior 6.3 scoped results retained.  
**Next milestone:** finish native Option B Track A integration before M08.6.4 physical inference; separate Track B timing repair before scaled physical execution; M08.7 matched evaluation later.

### Objective and completed work

[First native failures and repair](../docs/M08_6_3C6_NATIVE_FAILURES_AND_KERNEL_MACRO_FIX_2026_12_15.md) records both uploaded originals: B route fails timing, A Linux fails compilation because ARM64's `current` macro collides with `nb_observation.current`. Both original ledgers and all captured source identities matched. C member renamed to `saved_current` in runtime and capture writer; real host macro regression reproduces original error and passes corrected header, preserving 24-byte trace wire layout. No changed RTL, accepted A route, or physical permission. Prior [C.6 contract](../docs/M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md), [Phase 3 disposition](../docs/M08_PHASE3E_EXCHANGE_REDUCTION_DISPOSITION_2026_12_15.md) and [Option A closeout](../docs/M08_5_5_TRACK_B_SELECTED_TRACE_PHYSICAL_ACCEPTANCE_AND_CLOSEOUT_2026_12_15.md) remain authoritative for their accepted scopes.

### Verification and acceptance

| Boundary | Result | Outstanding |
| --- | --- | --- |
| Previous C.6 / handoff CI | 17/17 each on 8cafd1a / 822c756; M08 handoff job 1336 PASS/3 skips, full 2222 PASS/3 skips | New changed-head CI separate |
| Macro fix | Actual host cc original FAIL, corrected PASS, 1 test | Owner targeted source and new native build |
| Trained ordinal0 repaired AXI replay | Original JSON not supplied | Reuse existing report if present; run only if absent |
| Track A native route | Accepted 100MHz +0.116/+0.012ns | No repeat; exact owner-local checkpoint required for export |
| Track B native route | Original 85/85 ledger and 19/19 sources verified; WNS -1.208ns, WHS +0.016ns, 49349 setup endpoints | Separate timing repair/proof/new route; no repeat unchanged failure |
| Track A Linux | Original 51/51 ledger, 19/19 source identities, actual compile FAIL | Fresh corrected native build; submit original even on failure |
| Option B physical/TF-A | No native bound service or physical result | Exact export, boot/FSBL/PMU, TF-A binding, capture oracle/timing and release review |

### Outstanding issues and do-not-repeat constraints

- Preserve original failure archives and workspaces (see technical record) and previously accepted A route at `~/Thesis_Evidence/M08/m08_option_b_native_route_a_fnYQPlY8/original_option_b_native_route.tar.gz`, SHA256 `1460e20f5b546ec67ddbefd926c67836804a659d342bfdb2e6c14633847a5b19`; DCP digest `31498a897480202de0dadb507080f87fa0fc88837ce5ffb5d05e75e28db60020`, 8918745 bytes, actual DCP owner-local. Do not reroute A or repeat failed B route unchanged.
- Original `$OUT/nwb1`, `$OUT/option_b_a_pilot`, and `$PIXELS` remain local; original pool SHA256 `739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e` (802816 bytes). No regeneration, retraining, TEST or golden input.
- Preserve frozen twin, Option A, thirteen consumed guards, 96 LIVE exchanges, retained ownership/fault semantics and cold one-shot controls. No enabled DT, bitstream/XSA generation, board access, TF-A release or merge in this increment. Track B Linux waits for A Linux review. Do not delay fault authority for timing without proof.

### Next concrete development task

**Goal:** Get corrected Track A disabled Linux native receipt reviewed, then exact A route export/boot/TF-A integration and trace/timing qualification toward first Option B inference.  
**Relevant sources:** [runtime](../kernel/m08_option_b_runtime.h), [capture writer](../kernel/m08_option_b_static_owner.c), [macro regression](../tests/test_m08_option_b_kernel_macro.py), [Linux builder](../scripts/m08_option_b_build_linux.py), [AXI replay](../scripts/m08_option_b_axi_replay.py).  
**Sequence:** Run focused tests and check exact CI, review existing repaired trained replay or generate once if absent, run one fresh corrected native Linux build. Submit original archive and replay. Independently audit actual compiled/linked extents, Image replay, config, disabled DT and boot layout before export. Track B route correction is a later independent source/timing task.  
**Stop:** On refusal/failure retain original and submit it; no automatic retries. A Linux success must be M08_OPTION_B_LINUX_BUILD_ONLY_PASS with owner/dt/board/physical/BL31 false; no release based on marker alone.

### Owner-local verification

Board off. Confirm clean worktree, correct branch and fast-forward only.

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
python3 -m unittest discover -s tests -p 'test_m08_option_b_kernel_macro.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_host_provider.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_linux_source.py' -v
```

Expect 1, 2, 3 tests respectively, all OK; macro marker M08_OPTION_B_KERNEL_CURRENT_MACRO_PASS trace_bytes=24. Stop on failure or unexpected HEAD. Locate existing original paths if unset:

```bash
BASE="$HOME/Thesis_Evidence/M08"
printf 'OUT=%s\nPIXELS=%s\n' "${OUT:-}" "${PIXELS:-}"
find "$BASE" -maxdepth 1 -type d -name 'm08_option_b_weights_*' -print
find "$HOME/Thesis_Evidence" "$HOME/Git/Thesis/Loihi_Digital_Twin/v3/artifacts" -type f -name p07_a4_pixels_raw.bin -print
```

Set actual original OUT and PIXELS if unset. Confirm pool hash and original package.

```bash
sha256sum "$PIXELS"
ls -ld "$OUT/nwb1" "$OUT/option_b_a_pilot"
if [ -f "$OUT/axi_timing_repair_review.json" ]; then
    cat "$OUT/axi_timing_repair_review.json"
else
    set -o pipefail
    python3 scripts/m08_option_b_axi_replay.py --images "$OUT/nwb1" --pixels "$PIXELS" --ordinal 0 | tee "$OUT/axi_timing_repair_review.json"
fi
```

Expected replay M08_OPTION_B_AXI_FRAME_REPLAY_ONLY_KEEP_96 for both geometries. After source/replay/exact CI PASS, using accepted vendor checkout/config/console archive and cross compiler:

```bash
which aarch64-linux-gnu-gcc
aarch64-linux-gnu-gcc --version | head -n 1
LINUX_A=$(mktemp -d "$BASE/m08_option_b_linux_a_XXXXXXXX")
echo "$LINUX_A"
python3 scripts/m08_option_b_build_linux.py --workload "$OUT/option_b_a_pilot" --images "$OUT/nwb1" --pixels "$PIXELS" --out "$LINUX_A"
cat "$LINUX_A/receipt/result.json"
sha256sum "$LINUX_A/original_option_b_linux_build.tar.gz"
```

Submit focused tests, original replay JSON and new Linux archive even if failed. No B reroute or new A route; do not enable DT or boot.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [C.6 previous native acceptance and workflow](../docs/M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md), [current failure review and fix](../docs/M08_6_3C6_NATIVE_FAILURES_AND_KERNEL_MACRO_FIX_2026_12_15.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md). Previous checkpoint preserved in Git history.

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
