# M08.5.5 — scaled trace-one clock topology and timing coverage review

2026-12-14 | Functional revision `36d724a567982a8304d029091f6c60a0f0f8d4b2` | PR #95. Read-only, offline.

## Owner-supplied clock evidence

The original routed design declares clk_pl_0 and clk_pl_1, each propagated, 10.000 ns nominal period, no generated clocks listed. Owner clock-interaction table has one row: clk_pl_0 -> clk_pl_0 rise-rise WNS 0.37 ns (rounded), TNS 0.00, 0 failing of 55203 endpoints, requirement 10.00 ns, Clean, Timed. Full timing summary previously +0.373/+0.016 ns setup/hold, pulse +3.5 ns. Both PS HPM0 and HP0 and both accelerator AXI ports report AXI4, 128-bit data, common PL0 domain, 99999001 Hz. HPM0 pair 40-bit address/16-bit ID/16-bit AWUSER and ARUSER, burst max256; HP0 pair 49-bit address/6-bit ID/1-bit AWUSER and ARUSER, burst max16. Direct pairwise interface nets; PL0 drives both PS AXI clocks, accelerator, fabric POR and reset observer. No PL1 connection in reported BD nets. BD validation RC0. Accelerator clock metadata associates both buses with retention_resetn; operational_ok distinct; reset observer receives PS reset separately. Existing reset observer source has two-stage ASYNC_REG synchronization with asynchronous assertion and synchronous release; no claim that every physical reset pulse is captured, or clock-loss proof.

CDC report body is empty. Native log INFO Timing 38-314 explicitly limits CDC to paths with defined clocks on both ends and skips ports without input delays, recommends check_timing. Thus no inter-clock crossing is *reported*; this is consistent with the single active PL0 domain, not a blanket CDC/constraint coverage proof. Original route Tcl already used report_timing_summary -report_unconstrained. Extract existing check_timing counts before deciding if additional read-only checkpoint query is necessary. No reroute or redesign.

## Implementation and evidence limits

[Review script](../scripts/m08_application_track_b_clock_review.py) uses exact original Linux and route hashes/ledgers, existing export preflight and committed source checks. Parses exact declared clocks, timed pair, direct interfaces, reset/clock nets, BD validation, CDC scope note and header-only report. Extracts check_timing counts from archived full timing summary; repeated summary/detail entries must agree. Missing and nonzero categories recorded explicitly. Even if all counts zero, full timing coverage acceptance remains false until reviewed; nonzero counts require disposition, not automatic reroute. Archives six exact original reports and result, no Vivado, board, artifact modification or authorization. Four synthetic tests exercise topology, mutations, missing/nonzero/contradictory counts and wrong archive. New CI/local review pending.

Previous exact BL31 builder checkpoint `69f1b176892b473ab73f44d01a1d6a750e928309`: push 9/9 passed, PR 8/9 passed and one pending at review, [actual real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49366797040/job/151928585481) 1200 tests, 1198 passed/2 skips including all six scaled BL31 tests. Actual owner BL31 build result not supplied in latest message; not accepted, not known whether run. No repeated completed build: if a linked result exists, share original archive/result/inventory; otherwise run prior BL31 builder once after focused tests and tool checks. Existing general ABI and original protected PMU remain unchanged; 96 lifetime callbacks tested with modeled witnesses, no physical claim.

## Owner-local commands

Keep KV260 off. No Vivado/Vitis invocation for clock review.
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_clock_review.py' -v
ROUTE_B="$HOME/Thesis_Evidence/M08/m08_track_b_native_route_trace_on_TtkukhWf"
LINUX_B="$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_on_PZsffaDK"
CLOCK_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_clock_review_XXXXXXXX")"
python3 scripts/m08_application_track_b_clock_review.py --route "$ROUTE_B/original_application_track_b_native_route.tar.gz" --linux "$LINUX_B/original_application_track_b_linux_build.tar.gz" --out "$CLOCK_B"
cat "$CLOCK_B/receipt/result.json"
sha256sum "$CLOCK_B/original_application_track_b_clock_review.tar.gz"
```
Expected four focused tests and M08_TRACK_B_CLOCK_TOPOLOGY_REVIEW_ONLY. Send actual counts, missing/nonzero categories and archive SHA even if coverage outstanding; preserve any refusal. BL31 result still needed: see [existing commands](M08_5_5_TRACK_B_BL31_NATIVE_2026_12_14.md#owner-local-commands). If already run, do not repeat; report existing result and SHA. If not run, use the exact original protected FSBL and fresh native output per prior instructions; report actual revision. Next review actual linked BL31 and timing coverage, then separate offline loader/package and physical gate. No merge, TEST, frozen twin changes, guard removal or prior physical repeat.
