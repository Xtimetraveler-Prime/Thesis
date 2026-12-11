# M08.5.4 — packed-live full1024 physical acceptance (2026-12-11)

## Scope and provenance

Actual owner original `~/Thesis_Evidence/M08/m08_application_track_a_packed_live_physical_69HqBh60/original_track_a_packed_live_physical.tar.gz`, 11867101 B, SHA256 ae8cb161d3dd704612217734f4b5e8579664d90a4b1bbf43ea1c41b40729b82e. Independently inspected 168 unique safe members, verified 155/155 ledger entries (ledger SHA c9846e8ee4539293b2898d9797b81047947077edfc1f542c6b7c861b2179dffa). Owner revision 32bcc3fa9c0c045cedcf2c84a83dd2c60e85d2d3, functional launcher d2af6eff61e2441478b487b1e49f9fefa06a02c0. Nested accepted native pack 6646322 B SHA d0aee651512b6baa85a3598148e2a6ee5be85119e7a902431e3ac02b00bc7b72, replayed 193/193 ledger, byte-identical to separately supplied original. All 112 inherited source inputs match nested pack; two additional launcher/test Git blobs a924282fb9d876cd1e6bcf6cefe6e060ba49e7f0 and 4616b868d5b7c833d3bf7177aa718f4bef2042eb match owner tree. All eight staged payloads, bit, manifest, binding, bound DT and loader match accepted native pack.

**New consumed guard SHA 268d0741eac48f233a7b8d88c95a45e4ce16f0378c49f2b4f3cef923c61236dc.** Prior guards byte-identical to earlier actual originals: trace-off 7331a435c31a37b30161115c066d6da6ed417123581fb4d7902e346885767735, trace-on 95b144f406f3c58dbf025c423fbc6af86113c55a85d65fc284c81ecf8abd7204, timeout 15520d40f0c5ba25a721894207e0cbee5c260f5868a5dc422f630fa0266c9bd1. Preserve all originals and guards; no retry or rebuild.

Exclusive /dev/ttyUSB1, quiet prelaunch 0 bytes/0 NUL, dedicated controlling PTY, XSDB exit 0. JTAG USER/POR zero; stage before/observed/after identical 136 B SHA 596f76a8cffa965f5158a82939e8da88e4b5bf76909456d743cc1b2cee4a0242. FPGA configured PCAP a0002fde. Six actual DDR readbacks exact (6394500 B boot staging, not inference traffic). One release 07:32:32, UART-only tail through 07:37:39 (307 s within 480 s observation). XSDB 3552 B SHA b64438e46de1c29f8a7770095c130bf08e219293fc1d58619c26fc9df1ea23e0; UART 182451 B SHA f120f1543327fdc738e62f9a4482540d1734decd4dae127955ed7b879e4d7706. HP0 XMPU3 ctrl=00000008 poison=00100000 lock=00000001 isr=00000000; startup qualification PASS, boot hashes verified, CLAIM op1 rc0 state1 seq95, ARM op3 rc0 state3 seq297, owner terminal rc0 frames1024 capture1 retained1, ordered INIT/capture begin/end/idle. No RCU stall, lockup or panic. Original result NPS1_TRACK_A_FULL1024_PACKED_LIVE_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED; original pre-review flags immutable. Accept specific retained single-use experiment, not generic authentication, warm rearm, global drain or allocation release.

## Numerical parity and traffic

Independent decode of 1344 UART hex lines: exact 86016 B capture SHA fee5c3a9fc29675f32762d1934e37c01c281d70652357792f51c8553d11e407a. All 1024 84-byte records independently parsed as 17 little-endian u32 fields and two u64 timestamps; every epoch/counter and archived review row matches. Extracted/hashes checked all four arrays from bound header: pixels 739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e, input weights 95ef0800241a23c71609e520aca933413c6ed57a4a127f114d8e0170a04e0560, output weights 3644b9a5c001b479592efdbef6e4b772182fc89cd74038019e571b15fb3700be, records 183d26f0252e1f9285ee2cec598cf24d6d5b120fc9c412abe4dfa98bba2f9a51. Independent NumPy signed integer matrix recurrence, phase=(tick+17*i)%25, 25 injection ticks plus final drain, strict threshold 32/8, signed24 saturation, prior hidden spikes for output, first argmax: all 10240 counts and 1024 predictions exact. Direct match to accepted trace-off capture; histogram 93,124,96,128,103,85,87,98,112,98. Not ground-truth accuracy or full per-tick trace. Manifest and reviewer identify hardware_trace=false, capture_trace=false, PACKED_LIVE, normal ABI 65537.

| Metric | Trace-on/off per frame | Packed per frame | Trace-on/off total | Packed total |
| --- | ---: | ---: | ---: | ---: |
| Commands | 27 | 27 | 27648 | 27648 |
| AXI reads | 329 | 194 | 336896 | 198656 |
| AXI writes | 162 | 27 | 165888 | 27648 |
| AXI bytes | 125696 | 56576 | 128712704 | 57933824 |

54.9898167% reduction in device-reported completed AXI bytes and transactions (70778880 B saved across full1024); reads -41.0334%, writes -83.3333%. Exact simulated target physically confirmed. Not external DDR instrumentation, bandwidth or energy.

## Matched physical comparison

Same frozen Option A Track A, eight lanes, 100 MHz PL, compact capture, scheduled owner and raw service timing scope. Packed arch_sys_counter 99.99 MHz, LINUX_KTIME_GET_RAW_NS. Positive ordered nonoverlapping intervals, nearest-rank percentiles. Trace-off decoded again from original, trace-on values from accepted record.

| Metric | Trace-on | Trace-off | Packed-live |
| --- | ---: | ---: | ---: |
| Minimum ns | 283735328 | 284124532 | 283654007 |
| Mean ns | 284223112.88378906 | 284498285.44921875 | 284067957.91015625 |
| Median ns | 284213368 | 284483990 | 284051856 |
| P95 ns | 284521445 | 284781868 | 284368654 |
| P99 ns | 284636867 | 284877029 | 284482666 |
| Maximum ns | 284750348 | 285073111 | 284820669 |
| Sum service ns | 291044467593 | 291326244300 | 290885588900 |
| Population span ns | 291045889502 | 291327666121 | 290887001314 |
| Sum inter-frame gaps ns | 1421909 | 1421821 | 1412414 |
| Span images/s | 3.5183455150393503 | 3.5149425169070345 | 3.5202673043978203 |
| LUTs | 12957 | 10963 | 14212 |
| FF | 9626 | 9044 | 11969 |
| LUTRAM | 840 | 168 | 168 |
| Setup/hold slack ns | +1.219/+0.015 | +1.597/+0.018 | +1.091/+0.013 |

Packed max inter-frame gap 14550 ns. Versus trace-off median -0.151901% (432134 ns saved), mean -0.151258%, P95 -0.145098%, throughput +0.151490%, span saved 440664807 ns. Versus trace-on median -0.056828%, throughput +0.054622%. Resource cost vs trace-off +29.64% LUT/+32.34% FF. Zero BRAM/URAM/DSP in all three. One session per design, no repeatability or significant speedup claim. Service includes per-image deadline setup, reset/config, encoding, PS accumulation/routing, PL commands, transfers, final readout, secure live check and compact commit; excludes initial ARM/allocation/na_init and final publication/serial. Span includes inter-frame gaps. No energy data.

## Acceptance and next decision

Owner revision CI 18/18, [push RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48803054776/job/150045970631) and [PR RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48803080375/job/150046059826) each 1060 PASS + one inherited skip, six launcher tests PASS. No separate owner-local test/preflight transcript; actual physical original inspected. **Packed-live physical full1024 ACCEPTED.** Three distinct physical configurations accepted; no further native/physical work in this handoff-only increment.

Large communication savings, essentially unchanged service, higher resource cost. Trace-off is the resource-efficient Track A reference; packed-live is a validated transport ablation, not an established latency winner. Next proposed M08.5.4 objective: component-level timing attribution, not another unmeasured traffic optimization. Existing path has at least 109 secure APP_LIVE calls/frame (four per command plus final check), but contribution unmeasured. Start with distinct instrumented trace-off profile (lower resource cost), preserve packed control. Source-first nonoverlapping exclusive buckets for secure lifetime/SMC, PS encoding/accumulation, page staging/copy/cache/barriers, command MMIO/wait, result acquire/decode, residual. Avoid nested double counting; report instrumentation overhead; distinguish PL execution from host-observed command wait. Preserve outer timing, independent oracle, protection/fault behavior, scheduling and numeric/counter contracts. Bounded records/serialization outside timed interval, test accounting and failure paths before new native/physical gates. No cadence/protection change before measurement. Track B M08.5.5 planned; Option B M08.6 and formal twin comparison M08.7 later. Proposed task only, not implemented or physical release.

References: [trace-on](M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md), [trace-off](M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md), [packed source](M08_5_4_TRACK_A_PACKED_LIVE_SOURCE_2026_12_11.md), [native](M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_ACCEPTANCE_2026_12_11.md), [package](M08_5_4_TRACK_A_PACKED_LIVE_PACK_ACCEPTANCE_2026_12_11.md), [contract](APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md).
