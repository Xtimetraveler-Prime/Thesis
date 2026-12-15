# M08.6.2B — causal 26-tick fixed-profile RTL, offline

2026-12-15 | parent `fdde323f81c53a7636a86def68350784531bac0d`. M08.6.2A accepted in offline scope: owner trained replay exact markers A941 rows/1838 beats/168 sums, B2232 rows/57846 beats/4040 sums, ten fault cases each. Owner transcript finish 69151000/1870991000 ps, not measured FPGA performance. Exact [PR M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49593385690/job/152716653803) synthetic markers both geometries, two new tests PASS, 1314/1317 M08, 2200/2203 full discovery (3 skips each), inherited M07 40, all17 CI PASS. Owner transcript only for trained run. No native/physical authority.

[Engine](../rtl/m08/m08_option_b_tick_engine.v) instantiates unchanged reader, accumulator and [general signed24 LIF](../rtl/m08/m08_application_lif24.v), 16 lanes. Deliberately fixed full-decay profile only: fresh zero current/refractory and counts, decays4096, thresholds32/8, bias/reset/refractory config0. No arbitrary state/parameter admission; voltage is observable but has no influence next tick. General arithmetic source preserved; arbitrary profile not supported by this wrapper. Frame ID nonzero strictly increasing, per-tick frame and sequence match, external bitmap only; reject nonempty tick25. Frame clear groups, start accumulator, scan external bitmap and previous hidden bitmap, close, update groups with existing LIF, retain current hidden spikes in separate bitmap, swap only after readout group accepted. No hidden events supplied by caller. 25 injection plus one drain, first-index argmax, final dropped hidden bitmap. Per-group provisional observations include signed32 received/current/voltage, u16 refractory, u8 count/spike, zero tail; not a physical trace ABI. Consumer backpressure stalls tick barrier. Fault invalidates whole frame, including prior provisional output; no result grant during fault. External deadline/authority, memory identity, actual AXI/CDC and native/physical evidence remain separate. No claim of resource fit or speedup; single row reader and bitmap scan are correctness baseline.

[Replay](../scripts/m08_option_b_tick_replay.py) uses exact admitted NWB1 images or synthetic matrices, deterministic synthetic 784-byte pixels (only 96 nonzero positions), existing quota encoder, and frozen [P06 independent scalar oracle](../../../Loihi_Digital_Twin/v3/src/loihi_twin_v2/p06_integer_oracle.py). Destination-major current sums computed independently of RTL; prior hidden events generated independently by oracle, **never supplied to DUT**. Testbench receives only 26 external bitmaps and weights, expected data separate TB comparison memory. Each geometry verifies 26 ticks, 26*(hidden+10) neuron records, six fields each, final counts/first argmax/dropped bitmap, request/response and trace backpressure, fresh-frame reset, seven negative cases (trace fault, zero epoch, wrong epoch, wrong tick, nonempty drain, fault with retained response, unsolicited response). [Tests](../tests/test_m08_option_b_tick_engine.py) include strict threshold, negative voltage and one-tick causality oracle directed case. Synthetic weights/pixels are not official TEST or frozen population, no accuracy claim. Trained-weight replay also uses synthetic pixels, not a matched frozen-image result. No golden values in deployable design. Next M08.6.3A external bitmap storage/frame scheduler and exact frozen TRAIN image replay, then memory service/burst/residency optimization and integration. Sources: [application contract](APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), [NWB1 provenance](../../../LitReview.md#h1-nwb1--axon-major-weight-storage-exact-precision-and-memory-layout), frozen scalar oracle and previously developed LIF; no third-party algorithm adopted.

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
python3 scripts/m08_option_b_tick_replay.py --images "$OUT/nwb1"
```

Expected 13 focused tests OK, no skips. Markers hidden32 ticks26 groups78 neurons1092 fields6552 fault_cases7; hidden1000 ticks26 groups1664 neurons26260 fields157560 fault_cases7; trained replay final M08_OPTION_B_TRAINED_CAUSAL_TICK_REPLAY_ONLY_KEEP_96. New tests and replay pending, no native or board. Preserve 96 exchanges, thirteen guards and sealed TEST. Stop on mismatch.

## Owner verification update

13 focused tests OK in42.016s; both trained causal markers exact, finish520981000/4220201000 ps. M08.6.2 locally accepted; exact CI16/17 PASS, final M08 pending at inspection. See [autonomous frame](M08_6_3A_AUTONOMOUS_FRAME_2026_12_15.md). No physical authority.
