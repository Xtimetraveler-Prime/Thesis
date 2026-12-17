# M08.6.4 — Track B third route failure; registered prediction and validity-qualified banks

2026-12-16 America/Denver | parent `c2e8836fe54fe6d255d4a2c7809fe55b13afe8ed` | PR #96. Source-only candidate. Native remains FAIL.

## Independent original review

Owner original `~/Thesis_Evidence/M08/m08_option_b_native_route_b_lrHWM5oE/original_option_b_native_route.tar.gz`, SHA256 `1992c651b16a81a2070dd5911df4c67306b27aa2eadcb6444f4e551f999734b3`. 122 unique safe members, 86 files, all 85 ledger entries complete and correct. 19 captured source files Git blob identities match exact parent tree. Vivado 2025.2, xck26-sfvc784-2LV-c, two 100MHz clocks, only clk_pl_0 timed internal paths; zero no-clock/unconstrained internal endpoints/loops. 53086/53086 routable nets routed, zero routing errors; DPOP-3/4 warnings only, four TIMING-16 methodology warnings. Routed DCP receipt 24016865 bytes, SHA256 `2d326198ded613deab4839dacdf5a6b9994c62d5eaba872766b9192fe8e58a76`; DCP not in archive. No bitstream/board/export.

| Metric | First route | Second route | Third route |
|---|---:|---:|---:|
| WNS ns | -1.208 | -0.213 | -1.283 |
| TNS ns | -15602.125 | -0.688 | -1397.327 |
| Setup-failing endpoints | 49349 | 4 | 6362 |
| WHS ns | +0.016 | +0.004 | +0.012 |
| THS ns | 0 | 0 | 0 |

The [status snapshot repair](M08_6_4_TRACK_B_STATUS_PIPELINE_2026_12_16.md) did not close timing; placement/timing regressed. Do not repeat unchanged or waive constraints. Worst four paths target CSR bits 0,2,1,3 at -1.283/-1.275/-1.249/-1.212 ns. Worst RVALID-to-CSR path has 33 logic levels, delay 11.491ns (4.647 logic, 6.844 route); critically the detailed path explicitly traverses `core_prediction[0]` after the long unsafe/status cone. The prior status-only diagnosis missed this separate prediction data path. The next 16 listed max paths target accumulator sums synchronous reset pins (worst -0.878ns, 18 levels). This motivates two targeted changes, not delayed raw fault authority. Status snapshot is retained (passes its independent fault/latency tests); no causal attribution to placement changes alone.

Exact prior CI 17/17 workflows PASS. Reopened [host job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49845463748/job/153590135187) and [real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49845464586/job/153590126859): host M08 1396/1399 pass/3 skips, full 2282/2285 pass/3 skips; real RTL M08 1397/1399 pass/2 skips. Both status cases8 per geometry, protected cases6, default deny, accumulator cases11 and causal ticks cases7. Owner archive is not a trained replay receipt.

## Source repair and invariants

- [Tick engine](../rtl/m08/m08_option_b_tick_engine.v): eliminate fault-masked count inputs to argmax. The unmasked registered `counts_q` already holds the updated group counts before the UPDATE edge. A balanced four-level tournament compares unsigned five-bit values, choosing the lower index on equal counts. At the accepted final readout UPDATE (tick25 and last group) capture prediction_q on the same edge that commits counts[HG]. FINAL publishes only under the unchanged frame_result_valid; zero otherwise. No added tick or AXI cycle, no altered neuron arithmetic, masks, result count format or tie rule. Fault/stop/denial still blocks the commit on that edge and publication remains immediately gated. No ungated prediction exported.
- [Accumulator](../rtl/m08/m08_option_b_accumulator.v): replace wide bank clear with GROUPS validity bits, reset on cold reset and accepted tick start; retain all existing CLEAR cycles. Every legal reader beat has the same complete lane mask for a given group (readout 10 lanes, hidden tail 8 for 1000, otherwise 16). First consumed beat initializes all legal lanes by adding weight to zero, subsequent beats add to the prior sum. Invalid group results are zero, masked lanes zero, stale raw storage never exposed. Signed18 scaled/signed32 compact widths unchanged; addition modulo the private width is identical to prior bounded arithmetic. Raw sums have exactly one write purpose: cold_resetn && reader_valid && consume, where consume includes same-edge !unsafe_now and ROW. No physical zeroization claim; data is logically invalid after tick start/cold reset, never read by a valid result until overwritten. Group_valid commits on precisely the same accepted beat. No delayed fault gate, changed debt or weight fetch, no changed state/trace schedule. High-fanout write-enable remains and native timing is not guaranteed.
- Both geometries source changed; accepted Track A physical artifact remains frozen, no reroute or repeated board experiment. Existing trained AXI replay DUT includes both changed modules, so fresh replay is justified, not reuse of old changed-design evidence.

## Verification

[Accumulator bench](../rtl/m08/tb_m08_option_b_accumulator.sv) adds populated-to-empty tick with raw bank retained, group validity cleared, result zero; checks no write OR validity commit on the exact fault edge. Existing independent full-active extreme signed bounds, partial masked lanes, duplicate, stall and debt checks retained. Expected sums210/5050 and fault_cases11. [Tick bench](../rtl/m08/tb_m08_option_b_tick_engine.sv) adds 1792 real tournament vectors covering every class, every pair tie and all-equal at all 32 five-bit count values against a sequential strict-greater oracle; existing full 26-tick oracle and new completed-empty-frame late denial case (fault_cases8). Existing frame/AXI/HPM tests remain. Source reasoning only in assistant; no Icarus/Vivado installed here. New exact CI pending, no owner-local or native pass claimed.

## Owner verification (board off)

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
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_option_b*.py' -v
```

Expected M08_OPTION_B_FIRST_ARGMAX_PASS cases=1792, accumulator hidden32/1000 sums210/5050 fault_cases11, causal tick fault_cases8 both geometries, protected frame cases6 both, status snapshot cases8 both, default deny. No focused skips. Stop on failure. After exact CI and local pass run fresh frozen ordinal0 replay using original NWB1 and frozen TRAIN pool:

```bash
: "${OUT:?Set OUT to existing admitted weight evidence directory}"
: "${PIXELS:?Set PIXELS to original frozen pixel pool}"
test -d "$OUT/nwb1" && test -f "$PIXELS"
set -o pipefail
BASE="$HOME/Thesis_Evidence/M08"
REPLAY=$(mktemp -d "$BASE/m08_option_b_prediction_bank_replay_XXXXXXXX")
python3 scripts/m08_option_b_axi_replay.py --images "$OUT/nwb1" --pixels "$PIXELS" --ordinal 0 | tee "$REPLAY/axi_prediction_bank_replay.json"
sha256sum "$REPLAY/axi_prediction_bank_replay.json"
```

Require M08_OPTION_B_AXI_FRAME_REPLAY_ONLY_KEEP_96; exact traces/counts/predictions/drop, A 2625 beats/1413 bursts/42000 bytes, B 77845/6559/1245520, empty zero; compare cycle counts rather than claim speedup. Preserve old replay if present.

```bash
# Only after exact CI, local real RTL, frozen replay PASS.
which vivado
vivado -version | head -n 4
BASE="$HOME/Thesis_Evidence/M08"
ROUTE_B=$(mktemp -d "$BASE/m08_option_b_native_route_b_XXXXXXXX")
python3 scripts/m08_option_b_native_route.py --hidden 1000 --out "$ROUTE_B"
cat "$ROUTE_B/receipt/result.json"
sha256sum "$ROUTE_B/original_option_b_native_route.tar.gz"
```

Require independent archive review and WNS/WHS >=0, TNS/THS zero, zero critical DRC/loops and valid clock coverage, reviewed warnings; report new worst paths if failure. Preserve all three failed originals and owner-local DCPs, compact route and accepted full1024 physical, fifteen consumed guards, all96 exchanges/LIVE, frozen twin, sealed TEST. No export, physical launch, allocation release, flash, warm rearm, retraining or merge. M08.6.4 ACTIVE, M08.7 pending.
