# M08.5.4 — Phase 2D.1 physical acceptance (negative timing result)

2026-12-14. Eighth distinct Option A Track A full1024 matched physical experiment. Continues [native acceptance](M08_5_4_PHASE2D_NATIVE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_14.md) and [Phase 2C physical acceptance](M08_5_4_PHASE2C_IRQ_PHYSICAL_ACCEPTANCE_2026_12_14.md).

Original owner archive `~/Thesis_Evidence/M08/m08_control_phase2d_physical_dVc7IUKO/original_control_phase2d_physical.tar.gz`, 83292481 B SHA256 3b4bc65328918b3f795272c3a9e2254829ecbe4516d9dd1d48f87068d33e81fa, 233 safe unique members, 218/218 ledger, ledger SHA 5e3006e8822f1e801498ba2676964cc9752d0a8c881d21b589bc96f4499edc8e. Owner 59fd47f0bf0b6890311d6ea29996b4cac8345768, all 18 workflows passed, [PR real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49304958067). Nested exact accepted Phase 2D.1 native 245/245 ledger and IRQ package 248/248 ledger reverified. All 169 prior source bytes identical, two new launcher/test Git blobs d53a318a282f8ea89d9abf17ee38880913a0053b and 6917360172d767d31eb0ce6a89356df0dcb7c842 verified against owner tree. 171 total. Eight transported payloads independently verified against manifest and native/IRQ package, six DDR readbacks exact, identical bitstream/bound DT and binding. XSDB exit0, exclusive UART, no warnings, same seven prior guards. New eighth consumed guard SHA 7d7797ea91d3d356022f4b099d1f8ec006188df744f934ab5fe8119727e67390. Preserve permanently.

Actual UART hex reconstructed exactly 217088 B capture SHA 10fc1a6ca4df593f266fa46fe324a3917259fb8b1b24078efe29ffa778f782a5, UART SHA 7dcefb57eac116aea20e353237b22bdc5a098c36f9a613822ad6bf65271c5b36. Independently recomputed all 10240 output counts and 1024 lowest-index argmax predictions against nested frozen header SHA 50d0865a43a7d6d6401a11e35c578942331322a5ce679ab6f576868c227eaf98. Exact encoder phase=(t+17*i)%25; active iff floor((phase+1)*pixel/255) differs from floor(phase*pixel/255), 25 injection ticks plus drain; signed64 integer matrix products with admitted full-decay thresholds 32/8 and previous hidden spikes. All match. Independently reconstructed service durations, eight exclusive buckets sum exactly to service per frame, total and population span exact. Accepted matched numerical/timing evidence, not a performance improvement or general reuse proof.

Reopened original Phase 2C archive and its 211/211 ledger in this review. Both single runs, same measurement scope/instrumentation. No across-run variance estimate.

| Metric | Phase 2C | Phase 2D.1 |
| --- | ---: | ---: |
| Mean ms | 245.403337 | 245.415614 |
| Median ms | 245.387064 | 245.3961495 |
| P95 ms | 245.696607 | 245.711947 |
| Sum service ns | 251293017142 | 251305588979 |
| Population span ns | 251294983702 | 251307569988 |
| Throughput images/s | 4.074892 | 4.074688 |
| Mean pending ms/image | 198.220007 | 198.817099 |
| Mean transport excluding pending ms/image | 39.223636 | 38.615443 |
| Mean provider excluding exchange ms/image | 5.356530 | 5.373660 |
| Mean Linux outer minus provider ms/image | 0.273237 | 0.273550 |
| Inclusive IPI us/exchange | 22.691480 | 22.690419 |

Mean service +0.012277 ms/image (+0.005003%), no meaningful measured benefit. Transport -0.608193 ms/image, pending +0.597093 ms/image nearly offset; not evidence of separate causal component speedups. Frequency 99999000 Hz, ARM seq297, final10715625; service 111616 LIVE, 10715136 exchanges, inclusive LIVE/exchange/pending ticks 24863106513/24312849185/20358667366. IPI inclusive 96.7471% of whole service. Pending includes PMU execution, notification and polling. Keep negative result and retain both prior variants. Phase 2D.1 becomes adjacent matched baseline for next one-read study, not a claim that it is faster than Phase 2C. No repeat.

Next [Phase 2D.2 source/native study](M08_5_4_PHASE2D2_OBR_ONLY_SOURCE_AND_NATIVE_GATE_2026_12_14.md), retain all 96 readiness exchanges and protection contract.
