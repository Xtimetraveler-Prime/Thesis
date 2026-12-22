# M08.6.3A — autonomous frame submission and frozen-input replay

2026-12-15 | parent `406da5481615156ccf663bb3c8d0e574ac5399e1`. Owner 13 focused tests OK in42.016s; actual trained causal markers A1092 rows/6552 fields, B26260 rows/157560 fields, seven fault cases each, finish520981000/4220201000 ps. Synthetic and trained owner replay PASS. Exact CI16/17 completed PASS at inspection, [M08 PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49595713245/job/152724995998) still running; no claim of its completion. M08.6.2 locally accepted; CI closeout pending. No native/physical authority.

[Frame engine](../rtl/m08/m08_option_b_frame_engine.v) wraps unchanged causal tick engine, reader, accumulator and LIF. One nonzero increasing frame header selects trace mode, then25 sequential 112-byte rows (784 bitmap bits plus112 zero padding bits), bound to frame ID. All rows captured in local 25×784-bit array (2450 raw bytes) before launch. No weight access while partial frame loaded; reject wrong epoch, index, duplicate row, nonzero padding. Automatic launch after row24, internal sequence0..25 with implicit empty drain; no external tick command or supplied hidden events. Trace enabled forwards provisional 16-byte/valid-neuron observations under backpressure; trace disabled consumes internally, suppresses trace_valid/data, same computation and final counts. Existing 12-byte candidate DDR trace estimate was not a deployed ABI; this interface's 16-byte observations would need separate capacity/transport qualification. Results provisional, fault invalidates whole frame, retained memory debt cannot be cleared by warm recovery. No actual AXI/CDC/deadline/authority, authenticated binding or new physical mapping. This is a complete fixed-profile *offline computational* frame path, not a deployed accelerator. Data loading is 25 handshakes after one header, not a claim of one physical DMA transaction or fewer lifetime exchanges.

[Bench](../rtl/m08/tb_m08_option_b_frame_engine.sv) runs the same input with trace on and off, compares every traced record and both final counts/prediction/dropped hidden bitmap, confirms identical abstract request count, then a fresh all-zero frame with no requests. Three frames,78 ticks per geometry, no host tick commands. Eight faults per geometry: repeated/zero epoch, wrong load epoch/index, duplicate row, padding, fault during partial load and retained response fault. [Replay](../scripts/m08_option_b_frame_replay.py) uses exact four NWB1 image pins and exact 802816-byte TRAIN-derived pixel pool SHA256 739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e; select ordinal0 default, optional exact ordinal1023 later, no reselection or official TEST. Frozen scalar oracle and quota encoder unchanged; expected records are simulation-only. [Tests](../tests/test_m08_option_b_frame_engine.py) use synthetic input/weights and validate bitmap geometry, wrong pool identity and ordinal; real Icarus pending. No population accuracy/performance claim. Next memory service optimization (burst and residency), then native integration with existing lifetime protections and physical qualification. Sources: existing [NWB1 literature review](../../../LitReview.md#h1-nwb1--axon-major-weight-storage-exact-precision-and-memory-layout), [application contract](APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [prior causal tick engine](M08_6_2B_CAUSAL_TICK_ENGINE_2026_12_15.md). No new external algorithm or copied RTL. Retain96, thirteen guards, frozen twin and sealed TEST.

## Owner verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b*.py' -v
find "$HOME/Thesis_Evidence" "$HOME/Git/Thesis/Loihi_Digital_Twin/v3/artifacts" -type f -name p07_a4_pixels_raw.bin -print
read -r -p "Exact original p07_a4_pixels_raw.bin path: " PIXELS
sha256sum "$PIXELS"
python3 scripts/m08_option_b_frame_replay.py --images "$OUT/nwb1" --pixels "$PIXELS" --ordinal 0
```

Expected16 focused tests OK; hidden32/1000 markers frames3 ticks78 host_tick_commands0 neurons1092/26260 fields6552/157560 fault_cases8. Final frozen marker ordinal0 plus actual selected pixel SHA. Stop on mismatch. Do not regenerate original inputs or rebuild native or connect board. 

## Acceptance update

M08.6.2 and M08.6.3A exact CI17/17 PASS each; owner frozen ordinal0 exact both tracks, SHA256 5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3. See [cache comparison](M08_6_3B1_WEIGHT_CACHE_2026_12_15.md). Offline accepted only.
