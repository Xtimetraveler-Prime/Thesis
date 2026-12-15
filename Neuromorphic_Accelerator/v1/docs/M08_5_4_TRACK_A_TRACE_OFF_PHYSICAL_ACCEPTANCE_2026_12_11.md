# M08.5.4 — full1024 physical trace-off ACCEPTED (2026-12-11)

Original `~/Thesis_Evidence/M08/m08_application_track_a_trace_off_physical_wAb2inQc/original_track_a_trace_off_physical.tar.gz` 11370360 B SHA256 27779e25aafbc87e8a222211d749cb15d6743b1a2d4e6de202a76cb69dd46245, owner revision 917265cbe1d5aeb231d5e235689370f7eae8fb6c. 156 safe unique tar members, 143/143 ledger entries; nested accepted pack 6303342 B SHA 8451845334204ffa23bf08be3b155dbba5b19f075e00c7fccba69ec395ef2870, 183/183 ledger. 102 source inputs byte-identical to nested native pack, two added launcher/test Git blobs 6d4d287c2fb847cc69ecceead1f82a8fcb0e2ce9 and 52c9744af9e1ecbbd5938c0643d942630020bca8 match owner tree. Baseline guard SHA 95b144f406f3c58dbf025c423fbc6af86113c55a85d65fc284c81ecf8abd7204 retained; **new guard SHA 7331a435c31a37b30161115c066d6da6ed417123581fb4d7902e346885767735 consumed**. Do not rerun or overwrite either.

Host actual exit 0, exclusive /dev/ttyUSB1, empty initial and second quiet windows, JTAG user/POR modes zero, FPGA configured PCAP a0002fde; all three 136 B stage snapshots exact SHA 596f76a8cffa965f5158a82939e8da88e4b5bf76909456d743cc1b2cee4a0242; all eight transport payloads and bit exact nested pack, all six actual DDR readbacks byte-identical (6394500 B). One release at 06:22:27 and UART-only tail to 06:27:34 (307s within 480s budget). XSDB SHA f2ff8878e98767570f538b87acb7f692cfe133671423cc6e5d88866227d1d4c0; UART 182451 B SHA e509090793503731a9c630c674a0f3dc68c1ed9940238e943e6e0b038297a0be. HP0 XMPU3 ctrl 00000008 poison 00100000 lock 00000001 isr 00000000; startup qualify PASS, boot hashes verified, CLAIM op1 rc0 state1 seq95, ARM op3 rc0 state3 seq297, ordered terminal rc0 frames1024 capture1 retained1, capture/init/idle. No RCU or lockup warnings. Accepted retained single-use only; no allocation release, warm rearm, global drain or generic process authentication.

Independent direct UART decode of 1344 hex lines equals actual 86016 B capture SHA 4e899df8d87cdad4b534982d76c1dfaa2a3436a72971fe94100deb8910ad712c. Independently extracted frozen arrays from bound header: pixels 739006f0..., input weights 95ef0800..., output weights 3644b9a5..., records 183d26f0... match previously accepted full identities. Independent integer matrix recurrence (25 phase-crossing injections + final drain, strict thresholds 32/8, signed24 saturation, prior hidden causality, first argmax) reproduces all 10240 counts, 1024 predictions and histogram 93,124,96,128,103,85,87,98,112,98. Not ground-truth accuracy. All 1024 epoch/counter records correct: 27 commands, 329 reads, 162 writes, 125696 bytes/frame; device-reported totals 27648, 336896, 165888, 128712704; not externally measured bandwidth. Actual manifest hardware_trace=false and capture_trace=false; archived uart_numeric_review.json hardware_trace=true is inherited hardcoded metadata in shared population reviewer, not actual trace mode. Preserve original; new review uses manifest/profile and independent decoding, do not rewrite evidence.

## Matched physical timing comparison

Same accepted Track A, 100 MHz, 8 lanes, compact wire capture, same service boundary and raw clock (arch_sys_counter 99.99 MHz). Both one-session measurements, not repeatability or causal noise attribution.

| Metric | Trace on | Trace off |
| --- | ---: | ---: |
| Minimum ns | 283735328 | 284124532 |
| Mean ns | 284223112.88378906 | 284498285.44921875 |
| Median ns | 284213368 | 284483990 |
| P95 ns | 284521445 | 284781868 |
| P99 ns | 284636867 | 284877029 |
| Maximum ns | 284750348 | 285073111 |
| Sum service ns | 291044467593 | 291326244300 |
| Population span ns | 291045889502 | 291327666121 |
| Span images/s | 3.5183455150393503 | 3.5149425169070345 |

Median +0.0952%, P95 +0.0915%, throughput -0.0967%: no measured latency benefit; practically similar single-run results, not proof of equivalence distribution. Resource savings from accepted native route: LUTs 12957 ->10963 (-15.39%), FF 9626 ->9044 (-6.05%), LUTRAM 840 ->168 (-80%), scheduler LUTs 5136 ->3316 (-35.44%). No energy measurement. No inferred latency from resources or modeled byte counts.

Exact owner revision CI 18/18, real RTL [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48788338151/job/149994443407), [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48788347892/job/149994475918) each 1035 PASS + one inherited skip, six launcher tests PASS. No separate owner local transcript. Physical trace-off control ACCEPTED. Continue [packed-live result transport](M08_5_4_TRACK_A_PACKED_LIVE_SOURCE_2026_12_11.md) as distinct source candidate; M08.5.4 remains active. No rebuild/rerun of either consumed physical configuration, no frozen twin/TEST/retrain/merge.
