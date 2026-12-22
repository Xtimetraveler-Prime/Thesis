# M08.7.2C — passive PL performance attribution source candidate

2026-12-17 America/Denver; parent `ba5959e6f785f6a24cd762f80ca6086eac579e40`, existing [PR #96](https://github.com/Xtimetraveler-Prime/Thesis/pull/96). Owner requested continued development after the .2B host report. No native build, hardware access, original source changes, or new launch authority.

## .2B closeout at host scope

Owner's `~/Thesis_Evidence/M08/m08_option_b_overhead_host_20261217T133348Z.json`, 122717 bytes, SHA256 `1915f48f7e52507f45778d2719b4ca8546d4452bb2cc675ad60ab6339036bc92`, verified against uploaded exact bytes. All eight source SHA256s match the assistant's prior [host report](M08_7_2B_INSTRUMENTATION_OVERHEAD_AND_ORDINAL_CLOSEOUT_2026_12_17.md). Independently recomputed all 256 pairs, both service and outer delta identities, eight statistics groups per geometry, order split, callback counts, clock gap statistics and extent. Owner actual CLI passed both geometries and modeled deadline negatives. GCC Ubuntu 13.3.0, Linux x86-64. Compact/scaled median overhead 33.370/34.704 µs, nearest rank P95 57.711/76.097 µs; median outer 33.4375/34.813 µs, median raw clock gap 17/16 ns, negative deltas 4/13. Order medians baseline-first 40.8425/38.992 µs, profile-first 26.2875/23.2175 µs. Retain all pairs, no correction or bound on KV260 overhead; this closes the host experiment only. Target calibration remains outstanding. Parent CI at check 14/17 success, M08 PR 50064319950 and two push workflows in progress, no observed failure.

## Design and actual measurement boundary

The admitted native HPM control instantiates m08_option_b_axi_frame; that connects burst frame, frame engine, tick engine, accumulator and weight reader, all same accelerator clock. The scaled 16 single-port BRAM banks use distinct read and RMW commit cycles; the reader can begin the next request during a commit. The frame state can scan unselected axons while the accumulator clears or works. Consequently neither all active states nor AXI waits are additive independent times.

[Observer](../rtl/m08/m08_option_b_pl_profile.v) has 31 32-bit words (total, 18 mutually exclusive phases, 12 nested counts). Counts edges **after** accepted frame header and **before** the first result offer; excludes the header edge, all result-offer/hold/ACK cycles and earlier PS/secure checks. Includes input-loading gaps, not pure PL arithmetic time. No conversion from simulated cycles to target ns. Native clock receipt and actual integration required before such conversion. At a hypothetical 100 MHz, 32-bit saturation occurs at about 42.95 seconds; the original owner uses a 5-second deadline. This counter width is a source design choice, not evidence of a measured target clock. Test unit uses WIDTH=3 to exercise saturation without billions of edges.

| Exclusive phase index (word index = phase + 1) | Meaning |
| --- | --- |
| 0,1 | Frame LOAD without / with accepted bitmap row |
| 2 | Frame-engine START |
| 3,4 | Neuron count clear; tick dispatch including ACC_START |
| 5 | Accumulator CLEAR in scan/start/close scope |
| 6,7 | Residual external/prior-hidden scanning (may include waits for event admission; not isolated scan compute) |
| 8 | Accumulator ROW without accepted weight beat, including abstract request/reader/buffer wait; not pure DDR |
| 9 | Accepted weight beat, compact sum update or scaled bank read |
| 10 | Scaled RMW commit, which can overlap next reader activity |
| 11 | Tick CLOSE residual |
| 12,13 | CAPTURE wait / accepted group |
| 14 | Registered neuron calculation |
| 15,16 | UPDATE commit / trace backpressure |
| 17 | Final bookkeeping before externally visible result, potentially zero |
 
Priority: in scan/start/close, accumulator CLEAR, RMW, ROW take precedence over residual parent scan or close; other tick phases are disjoint. Thus total = sum of exactly 18 phase counts. The 12 overlapping counts (words 19–30): logical reads; AXI ARVALID&&!ARREADY; AR handshake; RREADY&&!RVALID; R handshake; RVALID&&!RREADY; scaled bank write; scaled bank read; weight beat consumption; accepted external event; accepted prior-hidden event; tick acceptance. RREADY wait is at observed source AXI interface, not isolated DDR service. No summing nested counts with exclusive phases. The observer cannot see downstream interconnect arbitration or PMU/secure service; actual HP/source separation and software overlap require additional review.

Snapshots: monotonic nonzero frame epoch, reset counts only on accepted new frame, one result epoch, immutable counts during matching held result, valid only after first offer edge while result still offered. Immediate ACK gives no visible snapshot (not an authorization to delay work). ACK invalidates, next accepted epoch starts fresh. Any observed accelerator fault/permit loss while active, monitor error, duplicate/out-of-order start, unexpected/withdrawn result, invalid phase or overflow invalidates; error sticky until genuine cold reset. No wrap; total bounds each subset counter. Outputs zero when invalid. Monitor-only fault, no feedback into accelerator, admission, fault/lifetime decision, AXI handshake, or numerical path. A native integration must review loss of authority on readout independently; this is not a new ABI.

## Source projection and verification

[Runner](../scripts/m08_option_b_pl_profile.py) verifies ten exact original Git blob IDs and 15 unique reversible insertion anchors. Adds only explicit one-way observation ports through accumulator, tick, frame, burst and AXI frame modules plus simulation testbench observation. Four unchanged dependency modules retain original bytes; no hierarchical synthesis references. Source candidate is staged in fresh temporary/external directory only, original accepted RTL and CSR decode unchanged. Source-only mode writes manifest and generated source, not a Vivado project or boot image. The existing native top/HPM, firmware and owners are **not** yet wired to this sideband. No new mapped registers, physical capture schema, target calibration or gate. Do not insert these sources into accepted native package blindly.

[Unit bench](../rtl/m08/tb_m08_option_b_pl_profile.sv) exercises snapshot partition, hold/ACK, next epoch, fault, max legal value, overflow, invalid phase, wrong/repeated epoch, duplicate start, unsolicited/withdrawn result, immediate ACK. [Tests](../tests/test_m08_option_b_pl_profile.py) include projection/reversal and external staging refusal, decoder conservation and malformed vector rejection. Actual replay is intended to compile baseline and alternate RTL separately using same original testbench stimulus and existing independent scalar oracle. Both geometries: populated trace-on, populated trace-off, empty trace-off, eight existing fault/debt scenarios per execution, 32 total across four baseline/candidate executions. Compare original observable execution cycle/traffic metrics exactly, retain original numerical parity checks. Candidate bench independently counts total and all six source AXI edge metrics, verifies identity and rejects terminal observation; reviewer additionally checks 25 loaded rows, 26 ticks, ceil(HIDDEN/16)+1 frame-scoped neuron clears and 26*(ceil(HIDDEN/16)+1) tick-scoped accumulator clears/captures/calculations/commits, oracle-derived external/prior-hidden events and logical beats, scaled bank read/write counts, trace separation and zero traffic for empty workload. Baseline run-frame cycles plus load-wait/accept must equal measured total. No claim of complete cycle-by-cycle signal equivalence or physical timing. Report records original/projected sources and fixture hashes, simulator version and raw counters/fractions.

Actual assistant verification: independently mirrored all 15 insertions against exact pinned Git blobs and reversed to original bytes, verified native HPM instantiation and checked owner source hashes. Executed extracted decoder/test_accounting using matching connector excerpt fingerprints/lengths, one test PASS including 14 malformed count cases plus unknown vector; not a full repository test run. No iverilog/vvp installed in assistant sandbox; apt repository DNS resolution failed. Actual RTL simulation and full Python projection suite NOT RUN here. Exact CI and owner-local test/report pending. No simulated cycles or performance split claimed until actual report. CI existing M08 PR installs Icarus and discovers these tests. Timeout is failure, never a pass. No new workflow or hardware work.

## Owner verification — PC only

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog
command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_option_b_pl_profile.py' -k PLSourceTests -v
OUT="$HOME/Thesis_Evidence/M08/m08_option_b_pl_profile_rtl_$(date -u +%Y%m%dT%H%M%SZ).json"
python3 scripts/m08_option_b_pl_profile.py --out "$OUT"
sha256sum "$OUT"
echo "$OUT"
```

Expected two source tests OK, actual RTL unit marker `M08_OPTION_B_PL_COUNTER_UNIT_PASS overflow_epoch_fault_snapshot`, six profile rows and `M08_7_2C_PL_PROFILE_RTL_PASS geometries=2 frames=6 fault_cases=32`. CLI runs unit and full original/candidate RTL simulations; no need to duplicate those via unittest. If simulator missing install Icarus through existing Ubuntu workflow; don't accept skipped simulation. If any conservation/parity/fault/timeout failure stop and share exact error. Report contains synthetic workload/model AXI latency only, not trained population performance. Optional source projection `python3 scripts/m08_option_b_pl_profile.py --source-out "$HOME/Thesis_Evidence/M08/m08_pl_profile_source_$(date -u +%Y%m%dT%H%M%SZ)"` (fresh directory); never a native package.

Next: validate actual results, then design guarded read-only snapshot transport at existing owner result boundary, explicit ABI/version and capture/reviewer, actual full HPM/native top integration, same-domain clock evidence, native route/resource/Fmax perturbation and target timing controls. Only exact new package under existing supervised single-release workflow may be considered for physical characterization. Preserve full96, all 18 consumed guards, original captures and failures, frozen twin, exact weights/TRAIN order, TEST seal, no warm rearm/allocation release or merge.

## Owner-local reviewer correction (2026-12-17)

At `bb35f2cc2cea8143afd2cd9de404b9c8b94129e6` the owner reported the actual counter unit PASS, then compact frame decode rejected `frame/tick/group conservation`; no accepted JSON was written. The original tick-engine IDLE-to-CLEAR transition occurs once per frame; subsequent ticks start from WAIT_TICK, preserving cumulative neuron counts. The accumulator enters CLEAR each tick. Correct exact expectations are neuron clear 3/64, accumulator clear and group capture/calculate/commit 78/1664. The old decoder incorrectly expected 78/1664 for neuron clear too. Corrected only the reviewer and source tests, not the observation taps or accepted RTL. Regression rejects the old expectation while conserving total cycles, for both geometries, and prints exact failed raw vector and observed/expected counts on future decode failures. Actual corrected full RTL replay remains pending; the original failure is retained as evidence, not reclassified as a pass.
