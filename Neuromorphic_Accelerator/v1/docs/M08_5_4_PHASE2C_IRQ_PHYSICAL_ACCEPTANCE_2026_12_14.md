# M08.5.4 — Phase 2C singleton IPI0 physical acceptance

2026-12-14. Seventh distinct full1024 Option A Track A physical control, following [exact package acceptance](M08_5_4_PHASE2C_IRQ_BOUND_PACKAGE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_14.md). Compare against [Phase 2B physical acceptance](M08_5_4_PHASE2B_PMU_PHYSICAL_ACCEPTANCE_2026_12_11.md).

Original owner archive `~/Thesis_Evidence/M08/m08_control_phase2c_irq_physical_11vWDYAu/original_control_phase2c_irq_physical.tar.gz`, 82059798 B SHA256 08ae544f77f39837a5db717b5680fd09d409f62fd5f66be67c0db95c1e431728. Safe 226-member archive, all 211 ledger entries verified, ledger SHA fe9d8628966a49b1f8789e4f6f36850166b8d740f122734a0ac9f62466a75ae0. Exact owner 4ffff987161515f3df22de9f78f4bd60706371e7: 18/18 workflows green; [actual PR real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49297646365/job/151681216264) 1135 tests, 1134 passed/one inherited skip, all four new physical-gate tests pass. Nested exact accepted package SHA b2fc5b9a54e8c779c1d9ae9a52c275bcd7d0fdeac3478a712eb5b8cd98f31c0b, 248/248 ledger hashes verified; all package input bytes match physical receipt (163 plus two launcher/test inputs), all eight physical bundle payloads and six actual DDR readbacks match package, 6595204 staged bytes. No RCU/lockup warnings, XSDB exit 0, quiet/exclusive UART recorded, all six prior guards retained. Seventh guard SHA fafc7826361df7e01ceb16d312acb99442680ccb513b955f0458072e80254a77; preserve permanently.

Reconstructed actual 217088-byte capture from original UART hex; capture SHA 96c93dff657951bbaf284c8db710f77df4555e6808c90744d8b47c8fd7d89e78, UART SHA 37e5522e1b8271ec4fbede5ac8ec1517f1d0249a752cfecb7a8c259dc94115cd. Independently recomputed all 1024 predictions and 10240 output counts from nested exact frozen workload header SHA 50d0865a43a7d6d6401a11e35c578942331322a5ce679ab6f576868c227eaf98, using signed64 integer matrix products, original phase quota encoder (phase=(tick+17*i)%25), strict thresholds 32/8, previous hidden spikes, 25 injections plus drain and lowest-index argmax. All match. Actual raw frame IDs, commands27, reads329, writes162, bytes125696 and status0 per frame match; exact per-frame start/end, eight scope sums and sample accounting verified. Accepted for matched numerical and timing evidence, not general reuse or arbitrary safety proof. No rerun.

| Metric | Phase 2B | Phase 2C |
| --- | ---: | ---: |
| Mean ms | 247.622866 | 245.403337 |
| Median ms | 247.603802 | 245.387064 |
| P95 ms | 247.929210 | 245.696607 |
| Min/max ms | 247.172223 / 248.222702 | 245.032011 / 245.982640 |
| Sum service ns | 253565815039 | 251293017142 |
| Population span ns | 253567802473 | 251294983702 |
| Throughput images/s | 4.038368 | 4.074892 |

Mean improvement 2.219529 ms/image (~0.896%); about 1.009x speedup. Single distinct run each, no run-to-run uncertainty estimate; Phase 2B comparison uses prior recorded raw aggregates, not a fresh reopen of its physical archive. Same instrumentation and service boundary, no overhead subtraction.

Counter frequency 99999000 Hz, ARM sequence 297, final 10715625; service window 111616 LIVE, 10715136 exchanges; inclusive LIVE/exchange/pending ticks 24862488999/24313985852/20297525692. Service SMC sum 248907171315 ns. Phase 2C mean pending 198.220007 ms, transport excluding pending 39.223636 ms, provider excluding exchange 5.356530 ms, Linux outer minus provider 0.273237 ms, other 2.329928 ms; inclusive exchange mean 22.691480 us. IPI pending plus transport ~96.7565% of total service. Pending is not isolated remote PMU compute. Phase 2B pending 201.061597 ms and transport 38.558145 ms, so most net saving associated with pending. No new resource cost, same PL. Keep all 96 observations. Next owner-approved [Phase 2D fixed-route A53 polling](M08_5_4_PHASE2D_FIXED_ROUTE_POLLING_2026_12_14.md); no previous physical or native repeat.
