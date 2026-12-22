# M08.7.2C — guarded Track A physical numerical failure and diagnostic timing

2026-12-22 America/Denver, handoff-only review. **Physical execution/capture complete; numerical and traffic parity FAIL.** M08.7.2 remains active. No source changes, native build, board operation or new release in this review.

## Exact original and execution boundary

Owner original `~/Thesis_Evidence/M08/m08_option_b_guarded_population_physical_a_D94ybNaR/original_option_b_guarded_population_physical.tar.gz`, 42,967,814 B, SHA256 `c96f93d06ef60648f84c04d10289e3b18592259cb41ec93fbacfe69a6a0c79bd`. Reopened actual bytes for this handoff: 263 unique safe members, 248 files, complete 247/247 checksum ledger. Embedded preflight SHA d80abd05d8bcf4d0955e9667950fe3c530986ffb224ac6741fc5b6864ecff3c4, 237/237 ledger; 194/195 archived source files identical, sole changed launcher Git blob a7b2dc5dbcf2d4a763712869d9a83b89086ae1cc matches actual owner revision. Physical sorted path/blob FNV64 606964a3c7dbc2fa; previous preflight all195 identities matched exact tree. Owner revision 3de626901fd7e0c90263e65afbf5fecb8380a6d0, functional release 4e5c9b9807491351133c02b6c6bf735bbee62fd2. All17 CI workflows successful on both, also fix bcd0b2db and preflight 792bfcf5 17/17. Actual owner-revision [M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50826051020/job/156860783280) logs 2415 tests, 9 skips; [real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50826050935/job/156860782372) logs 1529 tests, 8 skips; actual guarded top elaboration32/1000, portable owner C four frames/20 negatives and full96 lifetime markers. Local full suite transcript not independently reopened. Existing coverage did not catch this physical failure; elaboration is not trained-workload parity.

All nine transport files identical to preflight, all six DDR readbacks identical to transport (6591116 B), all three 136 B stage snapshots identical, XSDB exit0, dedicated PTY, exclusive /dev/ttyUSB1, quiet prelaunch, boot USER/POR0/0, FPGA configured, single release then UART only. Actual XSDB staging/release/complete times 07:56:17/07:56:48/07:59:18, not inference time. Ordered CLAIM95 ARM297, raw timing ABI, owner terminal rc0 frames1024 capture1 retained1, idle. Actual Tcl gate rerun against original UART PASS; 723386 B UART SHA8751845abda609afbd239048afc1eba42c3ebd694d8f354b8c55b4c2a058a738, 5504 lines independently decoded to identical 352256 B capture SHA81fb0462de466b8fdf0b26082de896b6150b77c14bda4dea1025fc4c9f4cfefa. Original application_session_result.json status INCOMPLETE_OR_FAILED, error numeric/traffic prefix mismatch, host_complete/physical_ddr_verified/arm_observed/attempt_reserved true, physical_acceptance/allocation_release_authorized/timing_measured false. Preserve these original flags; the independent diagnostic accounting below is not acceptance.

All18 earlier guard records byte-exact to nested preflight. Nineteenth guard consumed, archive attempt.json SHA256 002ce3c49a86143ba24052a051dbe4b3c5f86a221d7968f2bc2e1589a3331933, persistent filename `m08_option_b_guarded_population_attempt_01c303af8535e4b7014e011fd84f17e9a0d69b85d39c47946adbd4315da910b5.json`. Live disk not accessible here. Preserve all19 and verify live guard bytes before any future separately qualified attempt. Never retry this release or delete a guard.

## Numerical failure

Exact accepted compact baseline [physical record](M08_6_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_16.md), nested baseline capture SHA507e0c2f3d8bdb4f7c0df2aa46181175e9dbadc3316214330f6f73c4b0b4fdd4. Independently unpacked all1024 prefixes. All observed output counts and predictions zero; 93/1024 predictions match because reference class0, 7244/10240 individual counts match (zeros), **0/1024 complete 68 B numeric/traffic records match**. Frame1 actual prediction0 vs expected1 with class1 count25; reads1212 vs1413, bytes38784 vs42000. Actual archived guarded Linux workload header independently decoded to exact ordered pixels802816 B SHA739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e and NWB1 weight image26112 B SHA702fc63eb1686a1da03392a481b0db6d32ba0dbc1c632df1bb9476f85a0d8781 (prior actual linked-owner audit in Linux acceptance). This establishes staged Linux workload identity, not correct actual weight values consumed by PL.

| Metric | Accepted baseline | Guarded failed run |
|---|---:|---:|
| External events | 2509568 | 2509568 |
| Delivered hidden events | 190520 | 0 |
| Output spikes | 34467 | 0 |
| Read bursts | 2700088 | 2509568 |
| Write bursts | 0 | 0 |
| Accounted bytes | 83354496 | 80306176 |

Actual external count also matches independently computed per-frame pixel quota. All 5019136 logical weight reads/accepted R beats/consumed beats and 2509568 AR accepts conserve; these count transactions, not data content. Root cause unknown: weight payload addressing/data/initialization/cache visibility, accumulator/hidden firing/causal delivery, source projection vs native synthesis/implementation are hypotheses, not established facts. Do not treat a successful counter check as proof of correct inference.

## Diagnostic measured timing only

Recomputed all1024 timestamps, per-frame exclusive sums, exact calls (0,1,25,32,700,3,27,55,1,1), sample formula, ABI0x20000/epoch and actual archived validate_words work/cycle/traffic invariants against observed prefix and independent pixels. The acceptance reviewer itself correctly rejects the numerical prefix; diagnostic extraction did not weaken or modify it. All records pass diagnostic accounting.

| Service metric | Accepted baseline | Failed guarded diagnostic |
|---|---:|---:|
| Mean ms | 84.301264764 | 84.429181812 |
| Median ms | 84.282338 | 84.410074 |
| P95 ms | 84.748148 | 84.887099 |
| Min ms | 83.702387 | 83.854978 |
| Max ms | 85.292194 | 85.429755 |
| Span s | 86.325293348 | 86.457054346 |
| Span images/s | 11.862109 | 11.844031 |

Median delta +0.127736 ms (+0.152%); NOT a measurement of instrumentation overhead because missing neural work and changed routed implementation confound comparison. No accuracy claim; official TEST sealed.

| Exclusive PS bucket | Mean ms | % aggregate service |
|---|---:|---:|
| Secure LIVE inclusive | 82.798590 | 98.068687 |
| Status polling | 0.856402 | 1.014344 |
| Input writes | 0.358851 | 0.425032 |
| Encoding | 0.285529 | 0.338188 |
| Residual | 0.062180 | 0.073647 |
| Result read/check | 0.037697 | 0.044650 |
| Guarded snapshot read/validation | 0.027254 | 0.032280 |
| Control writes | 0.001613 | 0.001911 |
| Private commit | 0.000906 | 0.001073 |
| Deadline setup | 0.000159 | 0.000188 |

32 full LIVE calls/image, 96 exchanges per LIVE retained; inclusive bucket is not isolated IPI latency. PL exclusive aggregate phase shares: load_wait98.783442%, logical_row_wait0.996361%, external_scan_residual0.130868%, weight_beat_consume0.071214%, prior_hidden_scan_residual0.012027%, remaining0.006088%. Median nominal100MHz-derived PL frame68.810095 ms, load wait67.988165 ms, per-frame non-load median0.818385 ms. Not isolated arithmetic latency or measured clock; PL and PS spans overlap and cannot be added. Diagnostic strongly motivates later secure control/PS scheduling optimization, contingent on correct matched inference; no lifetime reduction authorized.

## Next investigation (not implemented)

Source-first, no board. Compare actual archived projected 18 RTL sources and actual guarded Linux overlay against the **accepted compact implementation's own exact original** (prior compact accepted before scaled RMW repair) and current pinned original source; distinguish baseline source drift, observer taps and guarded CSR projection. Review [PL observer](../scripts/m08_option_b_pl_profile.py), [readout](../scripts/m08_option_b_pl_readout.py), [native projection](../scripts/m08_option_b_guarded_native.py), [owner projection](../scripts/m08_option_b_guarded_owner.py), accumulator/tick/frame/weight reader/burst/AXI and actual native Tcl, kernel weight pool initialization and visibility. Use actual TRAIN-derived ordinal0 pixels and NWB1 weights (not expected output as stimulus); independent frozen oracle and exact full 26 ticks. Develop integrated real RTL differential regression on exact projected compact native path with trace-off and diagnostic trace as separate controls; verify first divergence (address/returned bytes, signed accumulation, threshold, hidden bitmap and next-tick delivery), numerical and traffic parity, guard/counter behavior, both geometries as applicable and negative tests. If functional replay passes, inspect actual synthesized/routed implementation or vendor simulation against exact source/bit identity before selecting a repair; do not speculate root cause or blindly reroute. Only rebuild affected artifacts after a demonstrated change; new independently reviewed package/preflight and distinct one-shot guard required for any new physical run. Preserve frozen twin, TRAIN order, TEST seal, full96 protocol, 19 consumed guards, no warm rearm/free/merge. Existing accepted uninstrumented results stand; scaled guarded route still pending. No final performance attribution or M09 advance.

Original archived route, Linux, export, boot inputs, protected FSBL, native TF-A and preflight are nested/referenced in the failed physical original. If unavailable in new chat, ask owner for this existing original (and relevant prior accepted compact artifact if necessary), not another run. This handoff reread originals and diagnostic accounting, not full historical native source simulation or local disk checks.
