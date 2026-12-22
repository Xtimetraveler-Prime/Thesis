# M08.6.4 — Option B scaled full1024 physical acceptance and M08.6 closeout

2026-12-16 America/Denver. **ACCEPTED** for the exact retained cold trace-off Track B population. Both Option B trained tracks now have independent traced-pilot and full-population numerical acceptance. M08.6 implementation closed; M08.7 matched evaluation remains. No new functional change or hardware operation in this review.

## Original and provenance

Owner uploaded original_option_b_scaled_population_physical.tar.gz (86,350,751 B), SHA256 b1d3152d2f49c593d6548ec5ce090a31033f3594b9bd659998348e79d0e91928. Actual 230 unique safe regular-file/directory members, 215 files and 214/214 ledger entries independently verified, ledger SHA 3976760d31f6b2a9931eeb30c4b9d3620a7c244c82f174241d82d3002cb3e720. Nested preparation 78,670,058 B SHA cd2224f0c53aa1a090f548dedc0c6cb868b597c116b05c79920bb53630f30d45, 248/248 ledger; cold preflight 368157 B SHA 30f30ca96ccdfb49faa8ba043e64e87fe71f4c96d6646c839dd39acad1304f8f, 186/186 ledger. 159 of 161 physical input sources byte-identical to preflight, two changed launcher/test blobs independently matched release tree (89736f6ce8c4ac5af67f2341430c06ea174ba2b0 and c7fa13951abd151621206d3d0c876a08a926ddd3). Owner release 566404127ba9186c86b0cca2873c95dfacfa81f5. Exact CI 17/17 completed success (8 push, 9 PR); [actual M08 PR job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49928399164/job/153885166331) 2359 tests, 2356 passed/3 skipped, actual RTL/runtime/lifetime markers observed. Owner-local focused test transcript not independently supplied. Last routed RTL revision 1e0d8cbe45bc350ab7446f461c94ce68bf738132, setup/hold +0.237/+0.011 ns, 16 RAMB18, repaired bit SHA 519640e3f9bc885b871642e7f49f48a27b168e73a878928d88f8f0a1227435f3. No new route or repeat of accepted pilot. Integrated vendor functional simulation was skipped at owner's direction, not claimed as pass.

Manifest SHA 2caf038db23916aebe25e98ff82df5b86bb2aa649f17cbc37dfc8eba6d30c9fa; runner bd3f14de3618a0d42c2ee50c551294235335fb1b4a408be5271fcf4ffaf26b86. Both byte-identical to preparation. All nine staged files match exact preparation bundle; all six actual readbacks match corresponding staged payloads, 7,901,812 bytes (debugger staging, not workload traffic). All three 136 B M08W snapshots SHA 596f76a8cffa965f5158a82939e8da88e4b5bf76909456d743cc1b2cee4a0242. Host exclusive UART, quiet 0B, private controlling PTY, XSDB exit0. Actual XSDB log JTAG USER/POR zero, FPGA configured, six readbacks, one release 16:11:43 then UART-only observation, structural completion 16:13:36 (~113s including boot and capture, not service). Actual Tcl gate rerun against original UART using tclsh PASS. UART 182553 B SHA 431e4733c364e2dbd9288ba740e5d0adc57927093c7c84121424b9b0d8c52bff; ordered CLAIM95, ARM297, raw timing cap1 mode0, terminal rc0 frames1024 retained1, capture and idle; no reported RCU/lockup/panic/SError. No independent observation of cooling/power or generic post-release safety beyond retained logs.

All 17 prior archived guard records byte-identical to preflight. Eighteenth consumed guard SHA c10dc5eedd127e956355f0ed68bb3f39177cb667c5102fdb7acacfc91fba7532, persistent filename m08_option_b_scaled_population_attempt_cd2224f0c53aa1a090f548dedc0c6cb868b597c116b05c79920bb53630f30d45.json. Binds exact prep/preflight, revision, 1024 frames, trace0, all96 LIVE exchanges and operator approval. Persistent disk copy not directly accessed; keep all 18 and original failure evidence. Original pre-review physical_acceptance=false and allocation_release_authorized=false are immutable; board_access=false is carried forward from offline result schema despite actual host execution, not evidence of no physical operation. This review accepts the scoped experiment only, not global drain, warm reuse or allocation release.

## Independent computation

Reconstructed 1344 UART hex lines to 86,016 B SHA 12d008abb83241ac3022e78d352f959a21a6b35ffa6244f4f8550ded75ab0d23, exact archived capture. All 1024 little-endian <17IQQ> records; all 17,408 compact words byte-identical to host-only oracle. Independently recomputed from actual nested Linux header: NWB1 806656 B SHA de18977dcb438f0696a67868c8c183f36660af073bea125f10a945aa30019c90, original ordered 802816 B pixels SHA 739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e. Signed8 source-major 784x1008 stride (1000 destinations), 1000x16 stride (10 destinations). Floor-difference quota encoder phase=(t+17*i)%25, 25 injection + drain, full decay zero state, prior hidden spikes only, strict thresholds32/8, first argmax. Matrix recurrence uses float32 only for exact bounded integer dot products (max magnitude < 2^24, also within signed24); all per-frame counters independently calculated from actual events and 16-beat/4KiB burst segmentation. Compact result 69632 B SHA 9ae08e7f08e3361970a80808f6cbeb6126885e9fbe54184b49d2e51fd2f7cb97. Exact 10240 counts and 1024 predictions, epochs, trace flag, commands and counters. Prediction histogram [91,128,94,129,100,90,89,105,105,93]. 2,509,568 external events, 1,482,522 delivered hidden events, 1024 commands, 12,071,568 reads, zero writes, 2,553,364,896 accounted bytes. No golden outputs staged, no classification accuracy against labels, no official TEST access. Full per-tick trace only separately accepted pilot, not population.

## Actual timing

Raw Linux monotonic ns, positive ordered nonoverlapping intervals under 5s. Service includes deadline setup/reset/encoding, PL accumulation/routing, final LIVE and numeric commit, excludes initial allocation/ARM/init and final tail/publication/UART/JTAG/boot; inter-frame gaps outside individual service but inside span. See [timed helper](../kernel/m08_option_b_scaled_timed.h). No independently instrumented PL-only or external job timer.

| Metric | Result |
|---|---:|
| Frames | 1024 |
| Mean ns | 93850134.17480469 |
| Median ns | 93631456.5 |
| P95 nearest rank ns | 99685407 |
| P99 nearest rank ns | 101646066 |
| Min / max ns | 86265713 / 106542196 |
| Population SD ns | 3264669.268548446 |
| Sum service ns | 96102537395 |
| Span ns | 96103420314 |
| Inter-frame gaps ns | 882919 |
| Span images/s | 10.655187886698215 |
| First1023 ordinary median / P95 ns | 93631016 / 99685407 |
| Final untraced ordinal1023 ns | 98394874 |

First ordinal0 88.872569 ms. Pearson r with external events 0.999816, hidden deliveries 0.121069, read bursts 0.997917, bytes 0.999901. Single-population correlations, not causal attribution or repeatability. Accounted bytes/span ~26.57 MB/s, not external bus bandwidth.

## Descriptive comparison and remaining evaluation

Use the best previously accepted full population Option A controls, not solely the historical trace-enabled compact baseline or scaled one-frame pilot. See [compact comparison](M08_6_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_16.md) and [scaled Option A comparison](M08_5_5_TRACK_B_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_15.md). Prior raw originals not reopened in this review; historical accepted records provide figures.

| Track | Frozen twin historical ordinary median ms | Option A median ms | Option B median ms | Option A / B span images/s |
|---|---:|---:|---:|---:|
| A compact | ~35.7 | 239.877284 (1024) | 84.282338 (1024) | 4.167698 / 11.862109 |
| B scaled | 7225.137459 (auth-once, 1023) | 349.651837 (1023) | 93.631016 (1023) | 2.867879 / 10.655188 |

Compact B vs optimized A median ratio 2.8461x, scaled B vs A 3.7344x, scaled span throughput ratio 3.7154x. Scaled twin vs B ordinary median ratio 77.1661x; compact B remains ~2.36x slower than compact twin. Different security/timing/trace implementations; no equal-security, paired-session or causal speedup claim. Comparing B geometries: 42 vs 1010 neurons (24.05x), 25408 vs 794000 weights (31.25x), median 84.282338 vs 93.6314565 ms (~11.09% increase); not a matched workload speedup or general complexity law. Scaled A accounted 2729705472 bytes and 3511296 writes versus scaled B 2553364896 bytes and zero writes; device protocol counters, no external bandwidth measurement. Preserve 96 exchanges/LIVE; no reduction without proof. M08.6.3 cache evaluated offline, negative cycle result; no claim physical cache gain or general sparse neuron skipping. Retain general/specialized paths and accepted Option A. M08.6.4 and M08.6 development closed for the reviewed scope. M08.7 begins with PC-only service-boundary and evidence-matrix audit, then determine missing measurements/feasible controls, PL timing and repeatability, resource use, traffic/activity, energy only if defensibly measured. Formal thesis conclusions M09. No further physical release, new build or merge in this closeout.
