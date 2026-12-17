# M08.7.1 ordinal reconciliation closeout and M08.7.2B host instrumentation overhead

2026-12-17 America/Denver. Parent `3b06e3c497110ca6509f378eddc23586d92d7189`, [PR #96](https://github.com/Xtimetraveler-Prime/Thesis/pull/96), existing branch. Owner reported all four .2A and two .1 tests passing at parent; requested overhead characterization. Existing accepted physical/runtime/owner/RTL/firmware, frozen twin, weights and TRAIN order unchanged. No native/board operation or new launch authority.

## .1 closure — exact uploaded derived report, original owner-local replay

Owner ran [reconciler](../scripts/m08_matched_ordinal_reconcile.py) successfully: 8 sessions, 10 comparisons. Original report preserved at `~/Thesis_Evidence/M08/m08_matched_ordinal_20261217T131323Z.json`, 481448 bytes, SHA256 `f7752579bc892e87932804c930e2ceed4d78301dc0410283131ea1d01da33575`. Uploaded identical bytes inspected independently; all 16 distributions, ten per-ordinal delta arrays, pair medians/ratios, eight span/throughput calculations, positive finite samples/geometry and previously pinned accelerator capture identities agree. Owner tool checked original outer archive and raw capture identities and A/B output equality; assistant did not independently reopen raw archive/journal/trace or rerun neural oracle. Compact twin owner-attested report-linked scope remains (not retroactive independent physical acceptance); scaled twin pinned report-linked scope remains. Original six-cell boundary audit [§5](M08_7_1_MATCHED_EVIDENCE_AND_TIMING_BOUNDARY_AUDIT_2026_12_17.md) is historical; .1 raw timing reconciliation complete within available accepted scope. Native utilization gaps remain explicit for .7.5, no zero imputation. All 18 guards retained.

| Session | Clock Hz | First1023 median ms | P95 ms | All1024 median ms | All1024 span images/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Option A compact | 1000000000 ns basis | 239.877079 | 240.522856 | 239.877284 | 4.167698 |
| Option A scaled | 1000000000 ns basis | 349.651837 | 358.015701 | 349.657957 | 2.867879 |
| Option B compact | 1000000000 ns basis | 84.282053 | 84.748148 | 84.282338 | 11.862109 |
| Option B scaled | 1000000000 ns basis | 93.631016 | 99.685407 | 93.6314565 | 10.655188 |
| Twin compact A2.1 pair1 | 99999001 | 35.702306666 | 41.966739248 | 35.706091704 | 27.742538 |
| Twin compact A2.1 pair2 | 99999001 | 35.694626589 | 41.957849159 | 35.697491618 | 27.749343 |
| Twin compact A2.1 pair3 | 99999001 | 35.669636340 | 41.910428685 | 35.678516428 | 27.750001 |
| Twin scaled auth once | 99999001 | 7225.137459123 | 7360.695643349 | 7225.231775065 | 0.138362 |

Accelerators trace off throughout; twin all1024 span contains selected trace 1023 and distinct sidecar boundaries. Do not equate clocks, security or trace across implementations. Compact A/B ratio of medians 2.846122875, median ordinal ratio 2.846621206, median ordinal A-B difference 155.576616 ms; scaled 3.734359104, 3.717753511, 256.090731 ms. Scaled twin/B 77.166069191 ratio of medians vs median ordinal ratio 77.146579020. Three compact twin/B ratios of medians 0.423605090/0.423513967/0.423217459; twin remains faster on compact. Separate physical sessions, not randomized paired cross-architecture speedups, not equal-security, no inferential confidence interval from images.

Newly preserved compact pair-report SHA256 / A2.1 raw timing SHA256 (observed in uploaded derived report, not independent origin signatures):
- pair1: `771b6615ac02e689758b32f0205564100fa5c25d7aa671ea29c2bcd4c771f110` / `76f311857a9c2e6817bbd2899002ec691a13f97b3877b05b533cdcb33cffea0d`
- pair2: `241d120534913c5a888c8551c5249eb457700d677d8bd5de96b11526fa5bb1c0` / `4f3db6b27eca48bfa7c56fd5f353a881b9197dd8135df1b6df885877f5c0fe3f`
- pair3: `3d6a590780b74aa7ea258ab68cbe5c4cec69d5d9f18f77ba308198b96b6739a8` / `fe7786178b07c59757a225cd54563b40fec360e388b54db9e57505ce9afe5f47`
- once: previously pinned report `06a007b73cb3ff31c02910224e28690215bded5bdb401973e6a0347e44d0d65a`; raw timing `ea11f499d99fbea8a5aa296daddbfd08736ae448289a458559207d10a333d248`.

## .2B design — controlled source/host characterization

[Actual portable C harness](../tests/m08_option_b_overhead_runtime_test.c) calls the actual accepted compact and scaled timed helpers and [instrumented candidate](../kernel/m08_option_b_profile.h), not a reimplementation. [Runner](../scripts/m08_option_b_overhead.py) compiles two binaries with cc C11 -O2 -Wall -Wextra -Werror -pedantic. Because the compact and scaled helpers have distinct include guards but share declarations, scaled host test includes scaled first and explicitly suppresses compact header; runner first proves byte-exact projection of only guard name/geometry check. No accepted header modification. Both use original independent bitmap/model fixture with synthetic pixels (not original TRAIN workload inference or actual PL). Matched two model sessions, 8 warmup pairs then 128 measured pairs per geometry, order AB/BA alternating, identical deterministic pixel pattern per ordinal. No sleep, no fabricated SMC/AXI delay, no external hardware. Logging after timing. Complete helper outer bracket separate from private service timer; includes profile serialization, final guard and wrapper costs excluded from internal service. Guard callback uses host raw clock as a simple deadline model, not actual Linux owner ktime/SMC. All 256 measured pairs pass numeric/traffic prefix equality and callback count parity. Model fixture immediately returns expected status, so no asynchronous poll latency or RTL interaction modeled. Baseline two meter reads, profile 1690, difference 1688; outer and guard clock calls not counted as meter reads.

Deterministic clock positive control per geometry: fixed 7 ns/sample and 11 ns/callback, exact event-array equality (kind/address/value/return code including all guarded reads, writes, LIVE, deadline), 2453 callback events (785 model MMIO, 32 LIVE, 1635 expiration checks, 1 deadline). Fake elapsed added = 1688×7=11816 ns exactly for service and outer. Tight fake 26980 ns deadline permits original baseline but causes profile to fail; capture cleared, quarantine exactly once, no further callbacks on retry. This demonstrates timing perturbation may change success at a boundary, not a physical deadline estimate or newly authorized retry. Full96 LIVE remains unchanged in original owner; no actual SMC or PMU path measured here.

[Tests](../tests/test_m08_option_b_overhead.py) include actual C both geometries, exact count/timing model checks, synthetic negative signed deltas retained, malformed transcript/order/sample count/calibration/truncation refusal. No timing threshold on noisy PC observations. Raw clock calibration 128 adjacent reads per geometry; gaps measure observation spacing, not all profiler cost. The report records signed paired differences, order-stratified medians, P95 nearest rank, raw per-pair data, host/compiler/flags, source and binary SHA256, provenance and explicit no device correction.

## Actual assistant-host results (not KV260)

Reconstructed exact source/test files from connected repository; all nine Git blob SHA1s verified against candidate tree before publication, no actual Git checkout or native toolchain. Linux 6.18.64 x86_64 glibc 2.41, cc Debian 14.2.0-19. Two focused Python tests passed (1.287 s); actual separate CLI run completed 256 measured pairs and two fake-deadline negatives. Fresh derived report `m08_option_b_overhead_host_assistant_20261217.json` SHA256 `21b0c56ee4e5798cfd494ec253058121802c79791203987d30dc042c2583b2aa` (supplied to owner in chat, retain externally). Executable SHA256 compact `dc7d4546c292e447abced149ffd3ef0f1dcf661a280498236fa0680ded02786b`, scaled `828bc38744385b30190194069021afd85e9aca2918d3131cd14f85c7d4704c6b`.

| Metric (microseconds unless noted) | Compact | Scaled |
| --- | ---: | ---: |
| Baseline service median | 121.345 | 121.461 |
| Profile service median | 175.340 | 166.0715 |
| Median paired service delta | 42.734 | 42.5085 |
| P95 paired service delta | 205.184 | 203.723 |
| Median paired outer delta | 42.834 | 42.553 |
| Baseline-first delta median | 42.648 | 42.5225 |
| Profile-first delta median | 44.1605 | 42.4835 |
| Adjacent raw clock gap median (ns) | 20 | 20 |
| Adjacent raw clock gap P95 (ns) | 30 | 30 |

Host model service is about 0.12 ms, far smaller than real 84.282/93.631 ms. Median paired host delta / original physical median gives only an illustrative scale of 0.05070% and 0.04540%, **not** an estimate/bound on actual target perturbation. Tail and negative paired differences retained (scheduler/load variation, no clipping), no subtraction from physical data. Shared host not dedicated or pinned, no target A53 clock calibration, no actual RTL/native/physical overhead or measurement reliability assertion. A low-cost clock on x86 does not establish its cost on target. Repetition of the original accepted physical baseline not necessary to close host experiment; future actual instrumented target must be assessed with same immutable work and protection, explicit matched timing cuts and separate calibration outside service. If target profile perturbation cannot be separated from intersession variation, report as unavailable instead of inventing correction.

## Next step

M08.7.2B host experiment complete, owner-local replication and exact CI pending. Parent CI observed 16/17 successful, M08 full read-only entry in progress (run 50060507508); owner six tests verified, do not repeat earlier hardware. Continue .2C source-first passive PL counters (FSM phase, read request/data wait, accumulation, neuron update and trace/backpressure where separable), conservation/overflow/fault/epoch checks, actual RTL simulation on both geometries, then exact native/physical gate only if justified. For target attribution, plan independent perturbation/calibration strategy including matching profile and control boundaries; do not claim actual FPGA compute from host polling. Preserve 96 LIVE exchanges, all 18 guards, original model, exact TRAIN order, sealed TEST, no release/warm reuse, no merge.

## Owner-local PC verification

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_overhead.py' -v
OUT="$HOME/Thesis_Evidence/M08/m08_option_b_overhead_host_$(date -u +%Y%m%dT%H%M%SZ).json"
python3 scripts/m08_option_b_overhead.py --out "$OUT"
sha256sum "$OUT"
```

Expected two tests OK and `M08_7_2B_HOST_OVERHEAD_PASS geometries=2 pairs=256 model_deadline_negatives=2`. Observed timing values will vary by machine and load; no performance threshold. Stop on nonzero exit, unexpected identity or callback/negative mismatch. Return JSON and terminal output. No board contact, no native vendor build, no accepted evidence rerun.
