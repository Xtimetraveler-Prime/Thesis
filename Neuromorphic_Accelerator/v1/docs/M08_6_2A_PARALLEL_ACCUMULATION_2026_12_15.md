# M08.6.2A — integrated 16-lane signed accumulation, offline

2026-12-15 | parent `833b1be5aa62437fce92704294eb1e4265b70083`. M08.6.1 accepted in offline scope: owner memory review marker and exact trace-off 30976/842496 true, trace-on 44544 true/1157888 false. [Exact PR M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49590558818/job/152706457603) all three new tests PASS; real RTL A816 rows/1600 beats, B1784 rows/50392 beats, eight fault cases each; 1312/1315 M08, 2198/2201 full discovery, three skips each, M07 40, 17/17 workflows PASS. Owner provided summary not original binary uploads or local RTL transcript. No new physical or native acceptance.

## Design

[Accumulator](../rtl/m08/m08_option_b_accumulator.v) instantiates the unchanged [NWB1 reader](../rtl/m08/m08_option_b_weight_reader.v). One abstract memory beat carries sixteen signed8 values. Sixteen signed32 banks hold HG=ceil(hidden/16) hidden groups plus one separate readout group; lane masks exclude padding (Track B last hidden group eight, readout ten). Explicit start clears one group per cycle (3 or64 groups), then event handshakes accept a layer/axon and set a distinct-source bitmap. A single row is serviced before another event; a finish handshake closes the tick and enables sequential provisional result groups, stable under backpressure, then next tick can begin. Empty ticks produce zero, negative contributions sign-extend, no early saturation. All signed8 inputs at most1000 distinct axons: any intermediate sum in [-128000,127000], safe signed32 independent of trained narrow bounds. Actual trained extrema remain as previously recorded. No claims of BRAM inference, II=1 memory service, clock frequency or resource optimization; lane writes are parallel but reader service serial. Separate source sets allow same index in different layers. Caller must provide external and prior-hidden events and enforce 26-tick/frame causality. No actual neuron state update, autonomous routing, global authority, publication or DMA mapping. Result stream is explicitly provisional and cancelled by fault; downstream must discard all partial sums from the tick if fault occurs. Retained request/debt semantics inherited; no new request after fault, no release/timeout-driven drain. Real AXI adapter, native timing, external deadline and clock/reset qualification pending.

## Verification

[Real RTL bench](../rtl/m08/tb_m08_option_b_accumulator.sv) runs four consecutive accumulation transactions per geometry: empty, all active, sparse reversed (input every seventh, hidden every third), last axon only. Synthetic signed8 function covers both signs and extremes; independent destination-major sums compare every valid result; output stalls and request/response stalls. Ten negative scenarios: duplicate each layer, out-of-range each layer, simultaneous event/finish, external fault while presented request or waiting response, response error, fault during result, unsolicited response. [Replay CLI](../scripts/m08_option_b_accumulator_replay.py) uses existing four pinned NWB1 images, independently computes dense sums in the host, writes temporary Icarus-only memory and comparison vectors, and runs the same actual RTL for both networks. No original regeneration, no stored golden outputs in accelerator, no pixel/test inputs. Two new focused methods in [tests](../tests/test_m08_option_b_accumulator.py); CI synthetic runs do not require owner weights. Actual trained replay is owner-local only; expected output, not yet observed. Need trained replay before advancing to autonomous scheduling. Sources: [NWB1 review](../../../LitReview.md#h1-nwb1--axon-major-weight-storage-exact-precision-and-memory-layout), [existing application model](../src/neuromorphic_accelerator_v1/m08_application_model.py) and [Option A host](../src/neuromorphic_accelerator_v1/m08_application_host.py); project-local banked integer addition design, no new external algorithm or copied RTL. Existing EIE and FireFly v2 are contextual prior art, not implementation sources. Retain all96 exchanges and thirteen guards.

## Owner verification

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b*.py' -v
python3 scripts/m08_option_b_accumulator_replay.py --images "$OUT/nwb1"
```

Expected 11 focused tests OK, no skips; synthetic and trained markers for both geometries with sums168/4040, fault_cases10. Trained marker M08_OPTION_B_TRAINED_ACCUMULATION_REPLAY_ONLY_KEEP_96. No board/native. Stop on refusal or mismatch; send test transcript. Next M08.6.2B integration with real neural update and causal tick trace before M08.6.3 autonomous scheduling, then optimize residency/burst prefetch based on measured evidence.

## Acceptance update

Owner trained replay exact both geometries; exact synthetic CI 17/17, 1314/1317 M08 and 2200/2203 full (three skips each). M08.6.2A accepted offline; see [causal tick integration](M08_6_2B_CAUSAL_TICK_ENGINE_2026_12_15.md). No physical scope.
