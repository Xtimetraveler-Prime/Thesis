# M08.6.4 — Option B Track A physical pilot ACCEPTED; population reference

2026-12-15, America/Denver. Owner revision e1e38c40ecd21b372d3fb4c21ae2d9414f624cfc; 17/17 exact GitHub checks PASS. PR #96 remains open/draft/unmerged. Independent acceptance of one cold traced frame only; original flags preserved. No new board release, timing, generic drain or allocation release.

## Original receipt and independent review

Owner original `~/Thesis_Evidence/M08/m08_option_b_track_a_physical_SDQ2KxYA/original_option_b_track_a_physical.tar.gz`, 32586868 B SHA256 `dce6bce068eaf16031a7eb40266ceb8f46aa7b67a66fea25a6d97cb43073f01b`. Safe unique 190 members, 174/174 ledger entries; nested exact accepted native pack 143/143 and capture oracle 122/122. All overlapping pack inputs, transport bundle and loader byte identical; new launcher/test Git blobs dd91ce24f23a59645733c233dae4b2a3125b688f and 62250d3c9746f1c8b9bf281abce8ed0faf6d890d match release tree. Original replay SHA f6a9dd9d443866f9ef3160982c6114b5d966698a82cdfc937ee9e16b22600dbe. All thirteen previous guard bytes present, thirteenth SHA 98c5778d70059b2582fedf298b6e604804d081f25238f187ef4e2ef2f3f15b2c. Fourteenth consumed attempt SHA efead031abf98a7fb986d6344f942f08c0a3b6dec580057f50c01006bc3ca6ec; persistent guard `m08_option_b_track_a_attempt_3ae27376c296bfb1f5e890aa381eac83cd79af421a77e18cae6aaff89a1ba186.json`. Persistent owner disk not accessible; preserve all guards and originals, no repeat.

Actual XSDB exit0, quiet exclusive UART, boot 0/0, three exact M08W stage snapshots, six DDR readbacks byte identical (5477004 B), exact FPGA configured. One release, UART-only observation afterward, CLAIM seq95/ARM seq297, retained owner frames1 capture1, idle no commands. 61086 B UART, actual offline Tcl nbo1_accept re-executed PASS, no scheduling fault detected. 411 hex lines reconstructed exact 26276 B capture SHA 5ad535bb282fadd8cb069911b58fb8e0ec495ff5ca4c981d8c00c2bd5bc08935, byte identical to original host oracle.

Extracted exact nested header pixels SHA 5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3 and weight image SHA 702fc63eb1686a1da03392a481b0db6d32ba0dbc1c632df1bb9476f85a0d8781; independently recomputed signed64 matrix recurrence with original phase encoder, prior hidden routing, full-decay strict thresholds32/8, 25 injection ticks plus drain. All 1092 rows / 6552 fields byte exact; counts [0,25,0,0,0,0,0,0,0,0], prediction1. External1212 and delivered hidden201; reads1413/writes0/42000 bytes (1212*32+201*16), matching exact accepted trained RTL replay. No expected outputs staged. One-image correctness only, not classification accuracy or population parity.

## Descriptive comparison

Prior sources reopened as accepted records, not fresh raw physical archives: [Option A matched pilot](M08_5_4_TRACK_A_PHYSICAL_ACCEPTANCE_2026_12_10.md), [compact optimized](M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md), [scaled full1024](M08_5_5_TRACK_B_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_15.md), [twin compact repeat](../../../Loihi_Digital_Twin/v3/docs/P08_A3_2_3_FINAL_PHYSICAL_REPEAT_RESULTS.md), [twin scaled](../../../Loihi_Digital_Twin/v3/docs/P08_B45_FULL1024_QUANTITATIVE_CLOSEOUT_AND_B46_HANDOFF_2026_11_05.md).

| Matched Track A ordinal0 | Option A | Option B |
| --- | ---: | ---: |
| prediction / output counts | 1 / same | 1 / same |
| trace fields | 3276 | 6552 |
| lanes | 8 | 16 |
| target routed clock MHz | 100 | 100 |
| read bursts | 329 | 1413 |
| write bursts | 162 | 0 |
| accounted AXI bytes | 125696 | 42000 |

66.585% fewer bytes, 329.483% more read bursts, no writes. Counters device-reported, not external bus measurements; smaller event-driven row reads replace larger current/state transfers. Traffic scopes are architectural, not an isolated memory microbenchmark. Option B trace expands to received/current/voltage/refractory/count/spike, not twice as many neuron updates.

| Physical service median ms | Track A | Track B |
| --- | ---: | ---: |
| frozen twin original | ~35.7 | 13034.111501 |
| frozen twin authenticate-once | unavailable | 7225.137459 |
| Option A fastest accepted | 239.877284 | 349.651837 |
| Option B | unmeasured | not run |

Compact twin user-attested three paired sessions; Option A compact full1024 P95 240.522856 ms, throughput 4.167698 images/s span. Option A scaled ordinary 1023 P95 358.015701 ms, all-image service throughput 2.867879 images/s. Descriptive compact Option A median ~6.7x slower than twin; scaled Option A ~20.6638x faster than auth-once twin median. Different integrity/protection, timer/tracing and work scopes; no matched repeated performance comparison or pure PL claim. Option A compact service inclusive IPI 96.653910%; retain 96 exchanges/LIVE. XSDB release-to-capture ~6 seconds includes boot and UART; not inference latency. Simulation cycles not physical time. No energy claims.

## Development increment: population oracle (PC only)

New [population oracle](../scripts/m08_option_b_track_a_population_oracle.py) generates an exclusive JSON report from exact original NWB1 Track A layer pins and 802816-byte TRAIN pool pin. Independent full-decay recurrence for every original ordinal, derives expected compact 68-byte frames, counts/predictions and actual-event-based traffic. Optional existing capture comparison rejects any mismatched frame/word or wrong extent; no physical acceptance or timing authority. Never stage the report or expected outputs into DUT. Four synthetic focused tests PASS in assistant scratch using exact archived weight/memory modules; separately ran new frame function on actual original bound pilot pixels/weights and matched all first 16 capture words (last trace flag intentionally 0 for compact format). Full pool not mounted; owner-local full1024 report and exact new CI pending.

Next: qualify full population oracle, then implement a distinct timed trace-off Track A owner/capture contract (whole-image raw monotonic service, per-frame order and complete compact numeric/traffic parity), separately review runtime trace capability versus selection, retained ownership and native Linux/TF-A binding. Avoid changing accepted pilot inputs/launcher merely to resume. Track B 100MHz failed route remains separate, requires justified timing repair and adversarial fault/commit tests; no unchanged reroute or hardware. No new physical grant, no twin change, no TEST/retrain or merge.

Owner commands (PC only): see current handoff. Expected marker M08_OPTION_B_TRACK_A_POPULATION_ORACLE_ONLY, 1024 frames, 69632 compact bytes, physical_authorized/physical_acceptance/timing_measured false. Preserve new report external to repository; no expected outputs in native package.
