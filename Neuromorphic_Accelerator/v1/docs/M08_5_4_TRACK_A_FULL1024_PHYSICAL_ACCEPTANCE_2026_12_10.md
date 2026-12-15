# M08.5.4 — full1024 physical Track A baseline ACCEPTED (2026-12-10)

## Acceptance and provenance

Actual owner original `~/Thesis_Evidence/M08/m08_application_track_a_population_recovery_physical_WDCuTXIQ/original_application_track_a_population_recovery_physical.tar.gz`, 98,157,748 bytes, SHA256 `676f5c700463796ae91a84d9c0427f073849744e7eb1e2bdbdce6ab814aa2cb4`. Independently inspected 147 unique safe regular-file/directory tar members and all **134/134** ledger entries; ledger SHA f8da6ef8633b42a3b8d61bf0f36933f6406c0ab0d6871883d521ba5206fa67dd. Owner revision 03c87e9651f1d45544abdc383bea561ddc80db00; functional revision 950708d087b853883f5a37961aec0ef675446975. 95 archived source inputs: 93 byte-identical to the exact previously independently accepted native pack (including its pinned source chain), two launcher/test Git blob IDs independently verified at owner revision: 6eefebc41b9b3303f102eadd84f3407283dbb8b5 and 1e9ed8e015b63d9b37e5668a4fdfd1644efcfb20. Nested 93,027,862-byte native pack SHA 11a540e784def3ee5b63a5b457a8d8109455bbf590aeab4bf4edb1b06140bf25 is byte-identical to the separately uploaded accepted original (173/173 ledger). All eight transport payloads and bit exactly match that pack, same manifest/binding/loader. Prior timeout guard SHA 15520d40f0c5ba25a721894207e0cbee5c260f5868a5dc422f630fa0266c9bd1 preserved. **Successful recovery attempt guard SHA 95b144f406f3c58dbf025c423fbc6af86113c55a85d65fc284c81ecf8abd7204 is now consumed.** Preserve both guards, the earlier one-/four-image guards, timeout original and separate two-NUL refusal original; do not rerun or overwrite them.

Host actual HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED, exclusive /dev/ttyUSB1, empty initial and second prelaunch windows (0 NUL bytes), XSDB started once and exit 0. JTAG modes USER and POR zero; exact stage snapshots before/observed/after (136 B, SHA 596f76a8cffa965f5158a82939e8da88e4b5bf76909456d743cc1b2cee4a0242), FPGA configured and PCAP_STATUS a0002fde, all six actual DDR readbacks byte-identical to accepted transport (6,394,500 B, not inference traffic). DT exact bound prefix + two zero pad bytes. XSDB log 3,468 B SHA 3af5e98a15374b26613f8421f91df505e99300b82ab4f199e5e252a45574e814. One release at logged 15:22:31 and UART-only tail, capture completion 15:27:38 (307 s including boot/inference/serial), within 480s cap. UART 182,451 B SHA b2315ca247fc4e0b8952621828470c7584280b679cbede0112fb36ea65e40d5c; HP0 XMPU3 ctrl=00000008 poison=00100000 lock=00000001 isr=00000000; startup qualification PASS, payload hash verification, actual CLAIM op1 rc0 state1 seq95, ARM op3 rc0 state3 seq297, unique ordered owner terminal rc0 frames1024 capture1 retained1, INIT, CAPTURE_BEGIN, CAPTURE_END, IDLE_NO_COMMANDS. No panic/fault, RCU stall/starvation or lockup warning in retained UART. Original result NPS1_TRACK_A_FULL1024_RECOVERY_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED; original false pre-review physical_acceptance and allocation_release_authorized flags immutable. This document establishes independent acceptance of the measured retained single-use workload only; no generic process authentication, global drain, allocation release or warm-rearm claim.

## Independent numerical review

Direct decode of actual 1,344 hex lines, 172,032 hex characters, exactly 86,016 B, SHA 8eae2aa637238cd58e268bd9144561721e5b627aec43c38cd49ac4a3761544ad, equals supplied binary. Each 84 B record is 17 little-endian u32 fields plus two u64 raw ns timestamps. Independent signed-integer matrix recurrence across 1024 images, extracted original 25,088 + 320 weights and 42 records from exact accepted bound header SHA 887de8b010a78cdc51b7a47b62b272ff127174fefaac55bdeea58afd405ccb33; all 802,816 pixel bytes SHA 739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e. Verify admitted full-decay zero-state records, phase-crossing encoder (t+17*i)%25 for 25 injection ticks + one drain, signed24 saturation, strict thresholds 32/8, prior hidden spike causal output routing, fresh frame state, first-argmax tie convention. Independent result: all 1024 consecutive epochs, 10,240 output counts and 1024 predictions exact; all per-frame counter fields and raw timing rows match actual archived review. First four counts exactly reproduce accepted four-frame full-trace physical run. Predictions histogram digits 0..9: 93,124,96,128,103,85,87,98,112,98. This is output parity with the independent numerical reference, not ground-truth classification accuracy. Full-population capture is compact, no per-tick traces; prior one-/four-image tests establish sampled full trace parity (3,276 and 13,104 exact fields).

| Reported counter | Per frame | Total |
| --- | ---: | ---: |
| Commands | 27 | 27648 |
| AXI read bursts | 329 | 336896 |
| AXI write bursts | 162 | 165888 |
| AXI bytes | 125696 | 128712704 |

All independently expected; device-reported, not externally instrumented AXI measurements. Trace-enabled hardware, compact wire capture, 32 hidden + 10 output neurons, 8 lanes, 100 MHz accepted routed design. No new route or rebuild. No full-population trace-off or latency speedup claim.

## Actual timing results

Clocksource sole switch to arch_sys_counter before owner; reported timer 99.99 MHz, LINUX_KTIME_GET_RAW_NS. Independently decoded all start/end values, positive service and ordered non-overlapping intervals. Exact integer ns values except mean and median (median average of middle two), percentile nearest rank.

| Metric | Value |
| --- | ---: |
| Minimum service ns | 283735328 |
| Mean service ns | 284223112.88378906 |
| Median service ns | 284213368 |
| P95 service ns | 284521445 |
| P99 service ns | 284636867 |
| Maximum service ns | 284750348 |
| Sum service ns | 291044467593 |
| Population first-start to final-end ns | 291045889502 |
| Sum inter-frame gaps ns | 1421909 |
| Max inter-frame gap ns | 14210 |
| Span throughput images/s | 3.5183455150393503 |

Max at frame 738; range 1.015020 ms. Timing includes per-image deadline setup, reset/configuration, encoding, PS accumulation/routing, PL commands, memory transfers, final readout, secure live check and compact commit. Excludes timestamp serialization, initial ARM/allocation/na_init, final sentinel/publication/sysfs/UART; inter-frame scheduling excluded per-frame but included in span. Kernel raw monotonic ns, not independently calibrated A53/PL cycles. Successful run has zero RCU/lockup warnings; previous incomplete timeout had five RCU stalls and only 501 complete records. Extended observation and inter-frame cond_resched are supported by successful execution; this is not a controlled causal ablation or repeatability study. Do not pool incomplete prefix timings with this baseline. UART quiet preflight was empty; the two-NUL tolerance was not exercised on this physical run.

## Verification and continuation scope

At functional revision 950708d, all 18 GitHub workflows completed successfully (9 push + 9 PR). Actual [push M08 integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48661037661/job/149561703148) and [PR M08 integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48661049066/job/149561744552) each ran 1013 tests, 1012 passed + one inherited skip, all ten focused launcher methods passed with real Icarus 12.0. Physical result at later documentation-only owner revision 03c87e9. No new source implementation in this acceptance/handoff increment.

**Acceptance:** original full1024 Option A Track A trace-enabled compact timed physical baseline accepted; M08.5.4 remains active for trace-off/residency work rather than claiming optimized performance. Proposed next objective: audit actual native geometry, trace flag propagation, per-frame host work and transfer paths; develop a distinct trace-disabled Track A configuration with source-first exact parity and protection checks, preserving original model/inputs and timing boundaries. Decide whether existing resident behavior suffices before adding residency changes; do not infer optimization from compact wire capture. New native and physical results require separately reviewed artifacts. Formal matched twin comparison remains M08.7: audit service boundaries, trace mode, protection differences, labels and single-session repeatability before any speedup or accuracy claim. No rerun of consumed accepted package, no TEST access/retraining or frozen twin changes; no merge or new branch without explicit direction.

Historical related records: [four-frame physical](M08_5_4_TRACK_A_POPULATION_2026_12_10.md), [timeout](M08_5_4_TRACK_A_POPULATION_TIMEOUT_2026_12_10.md), [recovery Linux](M08_5_4_TRACK_A_POPULATION_RECOVERY_NATIVE_2026_12_10.md), [recovery native/physical gate and prelaunch refusal](M08_5_4_TRACK_A_POPULATION_RECOVERY_PHYSICAL_2026_12_10.md). Those launch instructions are historical, not authorization to repeat this run.
