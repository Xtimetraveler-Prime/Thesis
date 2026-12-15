# Development history and handoff index

This is the current navigation and resumption document for Neuromorphic Accelerator v1. The [roadmap](../roadmap.md) controls current scope, numbering and statuses. The [application architecture and comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) controls future workload/implementation definitions and numerical/measurement boundaries. Older next-chat handoffs describe the state at their dates; do not execute their task queues or physical commands merely because their headings say "authoritative".

For agents preparing or resuming a session, read [AGENTS.md](../AGENTS.md), the [handoff protocol](../development/HANDOFF_PROTOCOL.md), and the [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). These define the reusable process; this index defines the current checkpoint.

## Current handoff

**As of:** 2026-12-15, America/Denver.  
**Session mode:** Handoff-only — previous chat reached its conversation limit after the C.6 implementation. Owner explicitly says the instructions in that chat's last message have NOT been completed. No new implementation, native build or hardware operation in this handoff. Next chat uses normal continuation, beginning with the outstanding owner verification batch.  
**Repository / project:** `Xtimetraveler-Prime/Thesis`, `Neuromorphic_Accelerator/v1/`.  
**Branch / PR:** `agent/neuromorphic-accelerator-v1-phase3-lifetime`, [PR #96](https://github.com/Xtimetraveler-Prime/Thesis/pull/96), open/draft/unmerged against main. Verified main `6a568bfe7adb4cc32829824b617c34daa059979a`; earlier Option A history integrated by fast-forward. Historical PR #95 still open/draft at that integrated revision; preserve #93–95, do not resume them.  
**Inspected pre-handoff HEAD / last functional revision:** `8cafd1a0b089d923099194053d25d411ee8d517c` (C.6 native Linux and TF-A source integration).  
**Last accepted native route revision:** `2d46b83855b5101de9eca6d66324ca6ef760a8f3` (C.5 Track A timing repair).  
**Last accepted physical owner revision:** `a4f4007ef0ab42366c14611738f5424bc54b4b09` (Option A final selected trace). Owner worktree, local shell variables, original archive bytes and routed checkpoint are not accessible in this handoff; preserve local changes.  
**Current milestone:** M08.6.3C.6 ACTIVE — Track B native route and Track A disabled Linux qualification. M08.5.5 CLOSED; Phase 3 CLOSED (negative result, keep 96 exchanges); M08.6.1/6.2 closed offline; M08.6.3A/B/C.1–C.5 prior scoped results retained.  
**Next milestone:** Finish Option B native integration, measurement/trace control and exact deployment qualification before M08.6.4 physical Track A/B; M08.7 formal comparative characterization later.

### Objective and completed work

Option A [closeout](../docs/M08_5_5_TRACK_B_SELECTED_TRACE_PHYSICAL_ACCEPTANCE_AND_CLOSEOUT_2026_12_15.md) is accepted: selected ordinal1023 26260 trace rows/78780 fields exact, 353.315423 ms; full1024 population counts/predictions exact, ordinary median349.651837 ms, descriptive ratio20.6638x vs frozen authenticate-once twin. Preserve all thirteen consumed guards. Phase 3 [disposition](../docs/M08_PHASE3E_EXCHANGE_REDUCTION_DISPOSITION_2026_12_15.md) closed as a negative reduction result; retain all 96 exchanges/LIVE, no production coalescing or replacement deployment. Option B moves synaptic accumulation, routing and autonomous 26-tick scheduling into PL, with exact NWB1 axon-major trained weights, 16 lanes, both 32/1000 hidden geometries. Cache study negative on simulated cycles; retain burst AXI candidate, not speculative cache tuning. No physical Option B measurements yet.

[C.5 timing repair](../docs/M08_6_3C5_TRACK_A_TIMING_REPAIR_2026_12_15.md) and [C.6 native acceptance/integration](../docs/M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md) record actual Track A routed evidence: setup +0.116 ns, hold +0.012 ns at 100 MHz (was -5.669/+0.019), 10865 LUT /10254 FF /0 DSP, zero DRC/methodology, no reported unclocked/unconstrained internal endpoints; eliminated LUTLP-1. Preserve successful route and first failed route. C.6 adds native Linux builder, exact reconstructed workload staging, output-only PID1 and separate NBO1 EL3 service wrapper/isolated makefile, retaining 96 exchanges and existing secure callback/boot-check pattern. No computational RTL changes in C.6; actual Linux and TF-A builds are not accepted. Disabled DT, no live owner, no bitstream/XSA/board.

### Verification and acceptance

| Boundary | Revision / record | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| Option A hardware | [closeout](../docs/M08_5_5_TRACK_B_SELECTED_TRACE_PHYSICAL_ACCEPTANCE_AND_CLOSEOUT_2026_12_15.md) | Accepted physical Track A/B; exact owner CI18/18; thirteen consumed guards | No repeat; no generic global drain/allocation-release proof |
| Phase 3 / Option B source | [Phase 3 disposition](../docs/M08_PHASE3E_EXCHANGE_REDUCTION_DISPOSITION_2026_12_15.md), [autonomous frame](../docs/M08_6_3A_AUTONOMOUS_FRAME_2026_12_15.md), [AXI boundary](../docs/M08_6_3C1_AXI_READ_BOUNDARY_2026_12_15.md), [protected frame](../docs/M08_6_3C2_PROTECTED_FRAME_SOURCE_2026_12_15.md) | Prior source and owner offline PASS recorded; no equivalent lifetime reduction | Keep 96, no replay of accepted regressions merely for resumption |
| C.5 CI | `2d46b83855b5101de9eca6d66324ca6ef760a8f3`, [M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49620582293/job/152814442975) | 17/17 push/PR PASS verified live; actual job log 1336 M08 tests/1333 PASS, 2222 full/2219 PASS, 3 skips each; 16420 fixed-decay equivalence cases, synthetic/protected tests | Actual repaired-datapath frozen ordinal0 AXI replay JSON not supplied; reuse existing report if available |
| Track A native route | [C.6 acceptance](../docs/M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md) | Prior instance independently accepted archive85/85 ledger, source19/19, 16962 routed nets, WNS/WHS positive, scoped clock/DRC; current handoff reads that record, not original bytes | Do not reroute A; retain exact DCP, check its actual local bytes before export |
| C.6 CI | `8cafd1a0b089d923099194053d25d411ee8d517c`, [PR checks](https://github.com/Xtimetraveler-Prime/Thesis/pull/96/checks), [M08 run](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49631445857) | At inspection 16/17 successful, 1 pending, 0 other completed | Recheck live exact C.6 and new handoff CI; owner three-test source verification NOT RUN per owner |
| C.6 owner native | [C.6 commands](../docs/M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md) | Track B route and Track A Linux build NOT RUN per owner; no output archives yet supplied | Run pending batch and independently review both originals including first failures |
| Option B firmware and physical | [C.6 source](../docs/M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md) | TF-A wrapper/makefile source implemented only; NBO1/NBC1, FID 0xc2002002; no actual new boot binding or physical release | Exact export, PS init/FSBL/PMU compatibility, actual TF-A registration/link and package gate; whole-service timing and runtime trace selection before performance |

### Outstanding issues and do-not-repeat constraints

- The user has not executed the last chat's C.6 instructions. Do not infer PASS from expected output or CI for the owner-native builds. The repaired trained replay may already exist from earlier C.5 work; inspect existing `$OUT/axi_timing_repair_review.json` first and run once only if absent. Route closure is not proof of trained numerical parity. New source CI cannot confer native/physical acceptance.
- Accepted Track A route archive: `~/Thesis_Evidence/M08/m08_option_b_native_route_a_fnYQPlY8/original_option_b_native_route.tar.gz`, SHA256 `1460e20f5b546ec67ddbefd926c67836804a659d342bfdb2e6c14633847a5b19`, 568283 B; unique routed DCP receipt digest `31498a897480202de0dadb507080f87fa0fc88837ce5ffb5d05e75e28db60020`, 8918745 B. Actual checkpoint remains owner-local, not contained in uploaded receipt; preserve workspace for exact later export. First failed route `m08_option_b_native_route_a_I4Jqu1tH` and earlier environment failure retained. No new route A, no timing waiver or unnecessary RTL repair.
- Existing NWB1 and input-only packages are under original `$OUT` from weight admission (directory `~/Thesis_Evidence/M08/m08_option_b_weights_XXXXXXXX`); actual suffix and `$PIXELS` path unknown here. [Weight admission](../docs/M08_6_1_AXON_MAJOR_WEIGHT_FORMAT_2026_12_15.md) and [C.4 input preparation](../docs/M08_6_3C4_NATIVE_INPUTS_2026_12_15.md) are historical provenance, not commands to regenerate. Use exact existing `$OUT/nwb1`, `$OUT/option_b_a_pilot`, and original pool SHA256 `739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e` (802816 B). If unset, locate originals and confirm identity; no new selection/training/TEST access. No golden outputs staged.
- Preserve existing frozen twin and Option A, all thirteen guards, first failures, 96 exchanges per LIVE, one-shot ARM, retained ownership and fault semantics. No generic CDC/global drain/allocation release or speedup claim. No enabled DT, bitstream generation, programming/boot or new native TF-A binding in the pending batch. Track B Linux waits for A Linux review. Whole-service timing and distinction between hardware trace capability and runtime trace selection remain open before performance experiment. No merge without explicit direction.

### Next concrete development task

**Goal:** Finish C.6 owner-local native qualification by obtaining and reviewing the outstanding source/replay evidence, Track B 100MHz route and Track A disabled Linux archive; prioritize deployment qualification, not further speculative RTL optimization.  
**Relevant actual sources:** [Linux builder](../scripts/m08_option_b_build_linux.py), [native staging](../scripts/m08_option_b_stage_native.py), [source tests](../tests/test_m08_option_b_linux_source.py), [AXI replay](../scripts/m08_option_b_axi_replay.py), [native route](../scripts/m08_option_b_native_route.py), [EL3 service](../firmware/tfa2025_2/m08_option_b_custom_svc.c), [isolated makefile](../firmware/tfa2025_2/custom_pkg.option_b.mk); [C.6 contract](../docs/M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md).  
**Implementation/verification sequence:** Recheck exact live branch/CI, collect pending owner results with commands below. If existing replay available, review its revision/identity and outputs; otherwise run once. After source/replay/CI pass, Track B route and Track A Linux may be run independently. Audit original ledgers, committed sources, actual route clock/DRC and checkpoint identity, Linux reconstructed workload/config/linked extents/Image replay/disabled DT/boot layout. Diagnose failures against existing receipts; preserve successful builds rather than repeat. No additional functional changes until actual pending evidence is understood.  
**Acceptance / stop condition:** Source tests three PASS; original ordinal0 AXI replay `M08_OPTION_B_AXI_FRAME_REPLAY_ONLY_KEEP_96` for both geometries; B route receipt `M08_OPTION_B_NATIVE_ROUTE_REVIEW_ONLY` is not itself acceptance — require actual nonnegative setup and hold at 100 MHz, zero DRC/loop/routing errors and scoped coverage; A Linux `M08_OPTION_B_LINUX_BUILD_ONLY_PASS`, linux_built true, owner/dt/board/physical/BL31 false. Stop on refusal/failure, submit originals including failed ones, no automatic rerun. After independent review, next coherent increment can address exact export/boot/TF-A and capture/timing integration per C.6; no board now.

### Owner-local verification

The previous chat's instructions remain pending. Board off. First synchronize and run only the outstanding source tests; do not rerun old accepted route or regenerate input packages.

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
python3 -m unittest discover -s tests -p 'test_m08_option_b_linux_source.py' -v
```

Expected three tests OK. If wrong branch or dirty/divergent worktree, preserve changes and stop before pull; do not force. Confirm original OUT and PIXELS before subsequent commands. If environment variables lost, find existing originals (not new outputs):

```bash
BASE="$HOME/Thesis_Evidence/M08"
printf 'OUT=%s\nPIXELS=%s\n' "${OUT:-}" "${PIXELS:-}"
find "$BASE" -maxdepth 1 -type d -name 'm08_option_b_weights_*' -print
find "$HOME/Thesis_Evidence" "$HOME/Git/Thesis/Loihi_Digital_Twin/v3/artifacts" -type f -name p07_a4_pixels_raw.bin -print
```

Set OUT and PIXELS to the actual verified originals if unset. Verify `sha256sum "$PIXELS"` against above pool pin, and confirm `$OUT/nwb1` and `$OUT/option_b_a_pilot` exist. Reuse existing replay if present; otherwise run once:

```bash
if [ -f "$OUT/axi_timing_repair_review.json" ]; then
    cat "$OUT/axi_timing_repair_review.json"
else
    set -o pipefail
    python3 scripts/m08_option_b_axi_replay.py --images "$OUT/nwb1" --pixels "$PIXELS" --ordinal 0 | tee "$OUT/axi_timing_repair_review.json"
fi
```

After focused tests/replay/exact CI pass, in existing Vivado 2025.2 environment:

```bash
which vivado
vivado -version | head -n 4
ROUTE_B=$(mktemp -d "$BASE/m08_option_b_native_route_b_XXXXXXXX")
echo "$ROUTE_B"
python3 scripts/m08_option_b_native_route.py --hidden 1000 --out "$ROUTE_B"
cat "$ROUTE_B/receipt/result.json"
sha256sum "$ROUTE_B/original_option_b_native_route.tar.gz"
```

Independent A Linux build uses existing accepted vendor Linux checkout/config and console archive, original packages and cross compiler:

```bash
which aarch64-linux-gnu-gcc
aarch64-linux-gnu-gcc --version | head -n 1
LINUX_A=$(mktemp -d "$BASE/m08_option_b_linux_a_XXXXXXXX")
echo "$LINUX_A"
python3 scripts/m08_option_b_build_linux.py --workload "$OUT/option_b_a_pilot" --images "$OUT/nwb1" --pixels "$PIXELS" --out "$LINUX_A"
cat "$LINUX_A/receipt/result.json"
sha256sum "$LINUX_A/original_option_b_linux_build.tar.gz"
```

Send source-test output, existing/new replay JSON, both original archives and results including first failure. No A reroute, no automatic rebuild, no board. These commands are copied from the verified C.6 source/record and last chat's outstanding instructions; no result is claimed from them in this handoff.

### References for resumption

[AGENTS](../AGENTS.md), [roadmap](../roadmap.md), [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [Option A closeout](../docs/M08_5_5_TRACK_B_SELECTED_TRACE_PHYSICAL_ACCEPTANCE_AND_CLOSEOUT_2026_12_15.md), [Phase 3 disposition](../docs/M08_PHASE3E_EXCHANGE_REDUCTION_DISPOSITION_2026_12_15.md), [C.5 timing repair](../docs/M08_6_3C5_TRACK_A_TIMING_REPAIR_2026_12_15.md), [C.6 native acceptance and owner commands](../docs/M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md), [handoff protocol](../development/HANDOFF_PROTOCOL.md), [reusable continuation prompt](../development/templates/CONTINUATION_PROMPT.md). Previous checkpoint preserved in Git history; no redundant snapshot or competing handoff.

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
