# M08.6.3C.5 — Track A native timing and combinational-loop repair

2026-12-15. Parent and archived owner revision `12efb2559f06e11cda45d9bda8fd32e6f17cb534`. C.2/C.3 and C.4 source exact CI17/17 each. C.2/C.3 [job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49608450305/job/152770825538) 1328/1331 M08,2214/2217 full; C.4 [job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49609909744/job/152776043749) 1332/1335 M08,2218/2221 full, three inherited skips each, M07 40. Owner C.2/C.3 PASS. Both input directories present; owner B manifest matches expected NWB1 pins/pool/ordinal0, input-only. A manifest not yet inspected. No repeat input generation.

## Original native evidence (failed timing, preserve)

Owner original `~/Thesis_Evidence/M08/m08_option_b_native_route_a_I4Jqu1tH/original_option_b_native_route.tar.gz`, bytes662694 SHA256 `92cb593cdf2264d7640509a4730072cca5709753a2fbf1a64be76c155de61925`, uploaded and independently inspected:122 tar members,85/85 ledger entries correct. Prior missing Vivado environment receipt retained on owner disk. Native route completed Vivado2025.2 XCK26 -2LV, 10ns nominal period; no bitstream, no board. Setup -5.669ns, hold +0.019ns both local/global. 16941 LUT (16493 logic/448 LUTRAM),7932 FF,32 DSP,0 BRAM/URAM. Critical source issued_reg[0] replica to control/s_axi_rdata_reg[20], 15.573ns data delay (7.431 logic,8.142 route),48 logic levels including18 CARRY8 and DSP multiply. DRC LUTLP-1 critical warning:10 LUT combinational loop, net accumulator/reader/frame_valid0; DPIP-2 16, DPOP-3 32, DPOP-4 32 DSP pipelining warnings. A successful route is not a valid timed design; no frequency inference reliable while loop exists. No false-path or DRC waiver.

## RTL repair

[Frame engine](../rtl/m08/m08_option_b_frame_engine.v) separates command-offer safety from final child-result validation: original bad_result depended on child result valid, while child result valid depended on input-validation predicates affected by upstream frame/tick valid. Remove bad_result from the upstream offer cone only; retain immediate publication inhibition and terminal failure on bad_result. Fault drives child on next registered failure. Register one pending bitmap including zero drain before issue; no new externally supplied ticks. Stable pending bitmap under backpressure, same sequence/epoch.

[Tick engine](../rtl/m08/m08_option_b_tick_engine.v) registers accumulator result group (data+mask+destination+layer+last), then registers trace/count/spike computation before exposing it to CSR or committing it. Count/hidden update remains on accepted trace group; provisional group cancelled on fault, no new DDR debt. Two additional cycles/group, plus at most one preparation cycle/tick (overlap with previous tick possible). General signed24 LIF module unchanged. Replace fixed-profile instantiation with exact specialization: previous current=0, decay4096 removes all saturated work, previous voltage removed exactly regardless sign, refractory=0, bias/reset=0. Thus work=sat24(received), spike=(work>32 hidden or >8 readout), voltage=0 if spike else work, next current/refractory=0. Retain signed32 input saturation even though legal signed8 distinct input subsets bound received to [-128000,127000]. No change to numerical semantics, frozen model, weight traffic or causal order. No changes to Option A or lifetime mechanisms. Source-local mathematical derivation from existing frozen oracle and general LIF, not new external algorithm.

[Direct RTL comparison](../rtl/m08/tb_m08_option_b_full_decay.sv) against unchanged general LIF checks 16420 signed32/prior-voltage/threshold combinations, including saturation boundaries, strict equality and deterministic random cases. Existing causal, frame, cache, burst, AXI and protected HPM tests re-run because shared engine changed; historical performance data remain tagged to original revision and are not new measurements. Need exact frozen ordinal0 trace parity with new datapath. Native closure and removal of loop require fresh Vivado route; no guarantee until reports. Keep all96 and thirteen guards.

## Owner commands (no board)

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b*.py' -v
set -o pipefail
python3 scripts/m08_option_b_axi_replay.py --images "$OUT/nwb1" --pixels "$PIXELS" --ordinal 0 | tee "$OUT/axi_timing_repair_review.json"
```

Only after PASS, use existing Vivado2025.2 environment and fresh directory:

```bash
which vivado
vivado -version | head -n 4
BASE="$HOME/Thesis_Evidence/M08"
ROUTE_A=$(mktemp -d "$BASE/m08_option_b_native_route_a_XXXXXXXX")
python3 scripts/m08_option_b_native_route.py --hidden 32 --out "$ROUTE_A"
cat "$ROUTE_A/receipt/result.json"
grep -E 'LUTLP-1|Critical Warning' "$ROUTE_A/receipt/route_drc.rpt" || true
sha256sum "$ROUTE_A/original_option_b_native_route.tar.gz"
```

Expected direct marker M08_OPTION_B_FIXED_DECAY_EQUIVALENCE_PASS cases=16420; existing parity/fault markers unchanged, new cycles differ. Target both setup/hold nonnegative, no LUTLP-1; not predicted. Send original archive even on failure. No Track B route until A evidence review; no bitstream/XSA/board. Actual Linux/TF-A/PMU integration remains outstanding.

## Acceptance

Exact CI17/17 and original Track A reroute accepted (100MHz, zero DRC, 0 DSP). See [C.6 original evidence](M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md). No physical release.
