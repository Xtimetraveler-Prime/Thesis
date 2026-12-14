# M08.5.4 — Phase 2D.2 physical acceptance and compact Track A closeout

2026-12-14. Ninth distinct Option A Track A full1024 matched physical experiment. Continues [OBR-only native acceptance and gate](M08_5_4_PHASE2D2_NATIVE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_14.md) and [Phase 2D.1 physical baseline](M08_5_4_PHASE2D1_PHYSICAL_ACCEPTANCE_2026_12_14.md). Accepted for the documented scoped cold experiment, exact numerical result and timing evidence. No general warm reuse or lifetime equivalence claim.

## Original evidence and independent review

Owner original `~/Thesis_Evidence/M08/m08_control_phase2d2_physical_p6FJBEYL/original_control_phase2d2_physical.tar.gz`, 84539483 B SHA256 `ca269805dcfb4ca6d714ae9375549a2da80917fdb65048512603a46f5f77fd8e`. 240 safe unique regular/directory members; 225/225 SHA ledger entries verified, ledger SHA `9055f14b2d75e3e431139f912380b6c4d058d61a5fcbdf7b98e2b862623cbbbe`. Terminal NPS1_TRACK_A_FULL1024_PHASE2D2_OBR_ONLY_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED; original pre-review false acceptance flag preserved. Owner revision `6af99283fa195599b36e3d7632f21706874f8e1a` and last functional revision `2c646443cfd6691bab6ba81c2c53244b02a9754a` each 18/18 push/PR CI PASS. [Owner actual real C/RTL PR job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49311348781/job/151729443661) 1157 tests, 1156 passed/one inherited skip, all five new gate tests pass.

Nested exact Phase 2D.2 native original SHA 88ccf513e7fbcc0bb0feb3c6ab0be41723e37df8ada14b5175fe00189a34e92c, 252/252 ledger; nested Phase 2D.1 native 245/245 and IRQ pack 248/248 ledger also reverified. All 175 archived native source inputs byte-identical; new launcher and test Git blobs independently matched owner revision (61698cfb188df245d596b5aa1c9f2f99b82e786b and a1f8116d5ebac12d48d55855a59d1f2d6f03be21), 177 total. Exact runner SHA 78f0dc7d1ef930b2bd1c4d5d4db3d65c23ca29bce3c49c8717e74b21d2edd20b and manifest SHA b0a8b0ab426217bc1a1c6599b7befed7d854253b92d08ebae40adf3290a0361a. All eight transported payloads match manifest and independently checked native LOADs/IRQ package, six staged DDR readbacks byte-identical (6595204 B). Unchanged bitstream, bound DT, binding. Quiet/exclusive UART, definitions-only Tcl syntax pass, XSDB exit0, no RCU/lockup warnings. Eight prior consumed guards byte-identical to native receipt. Ninth consumed guard `3b824a00ffc901a18d1ea0aff556356e75e34eaaf2200950d21c8ebc8ef3ef5a`; persistent name `m08_application_track_a_full1024_phase2d2_obr_only_attempt_88ccf513e7fbcc0bb0feb3c6ab0be41723e37df8ada14b5175fe00189a34e92c.json`. Preserve all originals and guards; no replay.

Reconstructed actual UART capture hex exactly (217088 B; SHA 8c5141c00abd3ae0fb580e8076fbe0aa421e0e99052c4397db2cd51407527b08; UART SHA 363299cf608cc8b360798ebb6a6f5b62399e8f318a210079be55da036efe5dae). Independently parsed 1024 little-endian 212-byte frames. Used exact nested frozen workload header SHA 50d0865a43a7d6d6401a11e35c578942331322a5ce679ab6f576868c227eaf98, original pixels, row-major effective weights, signed64 accumulation, phase=(t+17*i)%25 quota encoder, strict thresholds 32/8, previous hidden spikes, 25 injection ticks plus drain, first-index argmax. Independently recomputed all 10240 counts and 1024 predictions: exact. Every frame ID, status0, 27 commands, 329 reads, 162 writes, 125696 device-reported AXI bytes, eight exclusive scope sums and monotonic frame boundaries checked. MMIO scope count varies with polling, not a fixed number. No official TEST access.

## Matched physical timing

Prior values from independently accepted [Phase 2D.1 record](M08_5_4_PHASE2D1_PHYSICAL_ACCEPTANCE_2026_12_14.md), not a fresh reopen of its physical original. Current values recomputed from raw capture. Both single distinct sessions, same instrumented service scope, no calibration subtraction or run-level uncertainty estimate.

| Metric | Phase 2D.1 | Phase 2D.2 |
| --- | ---: | ---: |
| Mean ms/image | 245.415614 | 239.938720 |
| Median ms/image | 245.3961495 | 239.877284 |
| P95 ms/image (nearest rank) | 245.711947 | 240.522856 |
| Min/max ms | — | 239.347894 / 241.533995 |
| Sum service ns | 251305588979 | 245697249721 |
| Population span ns | 251307569988 | 245699194615 |
| Throughput images/s (span) | 4.074688 | 4.167698 |
| Mean pending ms/image | 198.817099 | 194.664881 |
| Mean transport excluding pending ms/image | 38.615443 | 37.245273 |
| Mean EL3 provider excluding exchange ms/image | 5.373660 | 5.422447 |
| Mean Linux outer minus provider ms/image | 0.273550 | 0.269004 |
| Other service ms/image | — | 2.337115 |
| Inclusive IPI us/exchange | 22.690419 | 22.162668 |

Mean service 2.231681% lower, median 2.248962% lower, throughput ~2.283% higher, 5608339258 ns service saved. Mean ~16.1249% lower and 1.192249x descriptive speedup versus matched diagnostic mean286.066768 ms; median ~16.1413% lower versus 286.049426 ms. Fastest observed compact variant. No statistical repeatability claim. No additional PL cost, same bitstream.

Decoded raw UART counter frequency 99999000 Hz, ARM seq297, final10715625, 111618 total LIVE including first/tail; service 111616 LIVE, 10715136 exchanges, 96 per LIVE, 109 service LIVE/image. Inclusive LIVE/exchange/pending ticks 24302615345/23747362341/19933484481; host SMC sum243304044126 ns. Inclusive IPI 96.653910% of whole service. Pending -4.152218 ms/image and other transport -1.370170 ms/image account for most observed saving, consistent with removing one MMIO read per polling iteration; pending includes remote service/notification/polling, not isolated PMU compute. Source/native scope remains conditional on documented non-destructive ISR read semantics and nonfaulting MMIO; omitted transaction cannot observe its own bus fault. No coalescing, no skipped readiness observations, no 49-exchange deployment.

## Decision

Owner approves [scaled Track B and Phase 3 sequence](M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md). M08.5.4 compact Track A closes with the accepted OBR-only matched baseline; no further speculative micro-optimization required now. Begin M08.5.5 in the next development session: source-first Option A Track B admission and numerical parity, then exact new native/physical gates and early descriptive comparison with frozen twin optimized authenticate-once median7225.137459 ms. Phase 3 hardware-assisted lifetime qualification study follows baseline; M08.6 moves accumulation/routing toward PL; formal comparison M08.7. No new functional work, branch, native build, board test or twin changes in this handoff.