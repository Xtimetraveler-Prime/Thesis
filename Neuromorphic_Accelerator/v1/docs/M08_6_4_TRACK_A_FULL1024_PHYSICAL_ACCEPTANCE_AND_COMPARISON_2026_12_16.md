# M08.6.4 — Option B Track A full1024 physical acceptance and comparison

2026-12-16 America/Denver. **ACCEPTED for the exact cold, retained, trace-off timed population experiment.** Track A physical deliverables complete (earlier traced ordinal0 plus this population); M08.6.4 remains ACTIVE for Track B. Documentation and handoff only; no further functional changes, native runs, physical actions or merge.

## Original evidence and independent verification

Original owner `~/Thesis_Evidence/M08/m08_option_b_population_physical_bbHo5BRa/original_option_b_population_physical.tar.gz`, 68336880 B SHA256 `edd936b222d70b7b1c2a1f1d12f4f86292a4df065202a15448ee15999608e897`. Actual archive 210 safe unique regular/directory members; 194/194 ledger entries independently verified. Actual nested pack/preflight/completion/native TF-A/pilot pack/Linux ledgers 156/164/10/197/143/84 all exact. Exact original pack f4c51da65ae6a2da09615bda1699733f19367b789844324c84609ee52a62ead3, preflight cf9a5601cbe09e6b73dde0960301c6f742285902fade9adbd7a99a7c3db1e8c5, completion 33b3940e4259ea761c1b914bb1bfae5fe8930b0eb73bf4f6e34ffe9b8fc990cf. 141/142 physical source files match actual nested accepted preflight; independently recomputed preflight sorted path/blob FNV64 aggregate e2d70d11e927bdca matching previous exact tree comparison. The sole changed launcher Git blob b2d8c1246417743443c45ad7e0bde2d3ac807201 matches exact release tree; physical test blob ee5dea818b0bc3b9abd7aff58a6e253d76708655 likewise. Physical source aggregate dc07dece66d0babb. Actual owner release 6a4ac2ab279d89a30d13c0b90f7feea5f284150e **17/17 CI PASS** (check conclusions verified; job log detailed counts not reopened; [M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49824543532/job/153515814207), [real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49824543744/job/153515815531)). Previous qualification [record](M08_6_4_TRACK_A_POPULATION_COLD_RELEASE_2026_12_16.md).

Actual candidate bundle nine files byte-identical to accepted offline package. Runner SHA 9925ddc58c6627aa1e081b5cd4db35a2d4b2d9c18f6ebb5f7600b5762fab3180, manifest SHA d1bab26f93ac1540e860345c05bc6e76ebc445226a12f859ce177fd9eca2bbbf. All eight payload SHA/length entries exact; six DDR readbacks byte-identical to corresponding verified bundle files (6328948 B). Three exact 136-byte M08W snapshots (before/observed/after). Host exclusive UART /dev/ttyUSB1, quiet empty prelaunch, dedicated PTY, XSDB exit0; log boot mode USER/POR 0/0, configured FPGA, six verified reads, one FSBL release then UART-only observation; no post-release target access indicated. UART startup qualify PASS, boot payload hashes verified, CLAIM95 then ARM297, timing marker raw ns 84 B/frame cap1 mode0, terminal rc0 frames1024 capture1 retained1, complete capture, idle no commands. No reported terminal/lockup fault. Actual original Tcl gate rerun using tclsh against original UART PASS. UART 182553 B SHA 70503c4b1865e7c7a6c8a51b5bee8caf6f44fd1308ca2e01b9e8c010a4f81920. XSDB timestamps (seconds resolution, not service timer): staging starts 07:55:23, release 07:55:54, structural capture complete 07:57:37; ~31s staging and ~103s release-to-complete including boot/publication/UART. Neither is pure inference service.

All 14 historical guard records equal original preflight bytes. Fifteenth consumed attempt SHA `e87b72d129c2b98c4fac06e8f49d671131dd9645e8b8e735358d78427ce4bee3`, persistent filename `m08_option_b_population_attempt_f4c51da65ae6a2da09615bda1699733f19367b789844324c84609ee52a62ead3.json`. Exact guard binds release revision, original pack/completion/preflight/runner/manifest/oracle and session. Persistent owner disk not directly accessible; preserve all 15, check live disk bytes in next exact gate. Original physical_acceptance=false and allocation_release_authorized=false flags remain untouched: this independent record accepts only the scoped experiment, no general reuse/drain or allocation release.

## Numerical and traffic parity

Reconstructed all 1344 UART hex lines independently; 86016 B capture SHA 507e0c2f3d8bdb4f7c0df2aa46181175e9dbadc3316214330f6f73c4b0b4fdd4, exact archived binary. Independently unpacked 1024 little-endian <17IQQ> records; all 17408 compact words equal original host-only oracle (370801 B SHA ae14354c1d70b887de351cea82b273a07b0ac97c19eef639000f1bdaf6e5a2f1). Compact 69632 B SHA d90e3aebe7a2d6af2c4b27a18d16bd4ca1b0032453dfe6ffe59d94ae2fe3c64d.

Independent NumPy signed64 matrix recurrence from actual nested Linux workload C arrays: original 26112 B weight image SHA 702fc63eb1686a1da03392a481b0db6d32ba0dbc1c632df1bb9476f85a0d8781 and original 802816 B pixels SHA 739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e; verified NWB1 internal payload digests, source-major signed8 rows, hidden 784x32 and readout 32x16 stride (10 destinations). Actual encoder active iff floor((phase+1)*pixel/255)>floor(phase*pixel/255), phase=(t+17*i)%25; 25 injection + drain; full decay strict thresholds32/8, prior hidden causal delay, first argmax. Recomputed independently from raw bytes, all 10240 output counts and 1024 predictions exact; all event totals and per-image traffic exact. Scratch initial approximate rounded-quota encoder did not match, corrected to exact original floor-difference formula before acceptance; no change to DUT or original reference. 2509568 external events,190520 delivered hidden,2700088 read bursts,0 write bursts,83354496 accounted bytes. Histogram [93,124,96,128,103,85,87,98,112,98] equals accepted Option A aggregate, not by itself proof of per-image parity. Both independently accepted against frozen semantics; earlier Option A raw archive not reopened. No full internal trace in this population; traced pilot separately accepted. Original TRAIN-derived ordered validation, no labels/official TEST accuracy experiment. No expected output staging.

## Measured raw monotonic service

Recomputed from all timestamps (positive, nonoverlapping, <=5s); all 1024 individual durations match archived reviewer JSON. Timer source Linux ktime_get_raw_ns, arch_sys_counter active. Scope [timed source](M08_6_4_TRACK_A_TIMED_POPULATION_SOURCE_2026_12_15.md) and actual [helper](../kernel/m08_option_b_timed.h): starts before per-image deadline setup/reset/encoding, includes nb_run, PL weighted accumulation/routing, results, final full LIVE and private numeric record commit, ends before final guard check/timestamp serialization. Initial allocation/claim/ARM/init, final tail sentinel, sysfs publication, UART, JTAG and boot excluded. cond_resched outside image interval; span includes gaps. Not PL-only or external end-to-end job time.

| Metric | Result |
|---|---:|
| Frames | 1024 |
| Mean ms | 84.301264763672 |
| Median ms | 84.282338 |
| P95 nearest rank ms | 84.748148 |
| Min / max ms | 83.702387 / 85.292194 |
| Population SD ms | 0.254447125 |
| Sample SD ms | 0.254571457 |
| Population CV % | 0.301831 |
| Sum service ns | 86324495118 |
| Span ns | 86325293348 |
| Gaps ns | 798230 |
| Max gap ns | 13910 |
| Span images/s | 11.862108546472 |
| Ordinal0 ms | 83.923960 |
| First1023 median / P95 ms (twin ordinary-frame subset) | 84.282053 / 84.748148 |
| Last ordinal1023 untraced ms | 84.644897 |

Gap fraction 0.000924677%; only one session, no repeatability or thermal uncertainty estimate.

## Descriptive comparison (same Track A model/pixels)

Sources reopened: [optimized Option A Phase2D.2](M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md), [twin compact three-pair record](../../../Loihi_Digital_Twin/v3/docs/P08_A3_2_3_FINAL_PHYSICAL_REPEAT_RESULTS.md), [pilot comparison](M08_6_4_TRACK_A_PHYSICAL_ACCEPTANCE_AND_POPULATION_ORACLE_2026_12_15.md). Older originals not newly reopened; twin raw six-session aggregate remains user-attested/descriptive, not independently sealed here.

| Metric | Frozen v3 twin compact | Option A optimized Phase2D.2 | Option B current |
|---|---:|---:|---:|
| Physical ordinary median ms | ~35.7 | 239.877284 (all1024) | 84.282338 (all1024) |
| Mean ms | not available in cited aggregate | 239.938720 | 84.301265 |
| P95 ms | not available in cited aggregate | 240.522856 | 84.748148 |
| Population span s | not available | 245.699194615 | 86.325293348 |
| Span throughput images/s | not available | 4.167698 | 11.862109 |
| Runtime trace | selected final frame excluded | off | off |
| Secure exchanges/LIVE | different integrity/control | 96 | 96 |
| Processing lanes | different architecture | 8 | 16 |
| Accounted read bursts/frame | not directly comparable | 329 | mean2636.8046875 |
| Accounted writes/frame | not directly comparable | 162 | 0 |
| Accounted AXI bytes/frame | not directly comparable | 125696 | mean81400.875 |

Option B median 2.846116x speedup, 64.864394% reduction; P95 2.838090x; span throughput 2.846202x, +184.6202%, span saving159.373901267s. Compared to diagnostic Option A median286.049426ms, ~3.394x (historical scope). Still ~2.36x slower than original compact twin ~35.7ms (first1023 B median84.282053ms). Twin A2.1 medians35.7023/35.6946/35.6696ms, A2.2 35.7234/35.7163/35.7220ms; not an equal-security or paired-session comparison. Twin uses A53 CNTVCT/CNTFRQ, different scheduler, protection and instrumentation. No inferred twin throughput from inverse median; no isolated PL latency or energy claim. Option A and B Linux service broadly aligned, both protected; architecture, lanes, control cadence and data movement jointly change. Cannot isolate speedup due solely to moving synaptic processing.

Option A total bytes128712704 vs B83354496, saved45358208 B (35.239884%). B median bytes79584, nearest-rank P95 127664, min20768 max182960; not every image saves bytes. B total reads 2700088 vs A336896 (8.014604x), zero vs 165888 writes. More smaller active-axon reads replace state/current transfers; traffic counters are device protocol accounting, not external measured bus bandwidth. Ordinal0 prior matched comparison remains 42000 vs125696 B (66.585% fewer). B accepted route 100MHz WNS+0.116/WHS+0.012ns, 10865 LUT/10254 FF, no DSP/BRAM/URAM; [route record](M08_6_3C6_NATIVE_LINUX_AND_TRACK_B_ROUTE_2026_12_15.md). Do not assume Track B closes.

## Activity dependence and next research implication

Pearson r across this single population: external events0.997386842, delivered hidden0.124818647, read bursts0.998190871, bytes0.998052558 against service ns. Univariate least-squares descriptive fit service_ns = 83479928.803 + 311.489116*reads (R²0.996385014); bytes fit intercept83.506839ms, slope9.759430ns/byte, R²0.996108909. Read/byte predictors largely collinear; extrapolated zero-read intercept not a measured fixed overhead, slope not isolated DDR latency. At mean reads, fit activity-dependent term ~0.821ms (<1% mean), suggesting relatively fixed service dominates. Prior Option A inclusive IPI 96.653910% is actually instrumented; no corresponding B stage meter, cannot transfer percentage or assert B time is exactly IPI. Next optimization candidate after Track B correctness: profile B secure/control/PL spans with unchanged protections, investigate residency/cache and command cadence only with equivalent proof. Do not reopen Phase3 reduction decision or cut 96. Performance improvement observed while retaining full lifetime protocol; no causality or statistical speedup inference.

## Track B context and next gate

[Accepted Option A scaled result](M08_5_5_TRACK_B_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_15.md): same scaled model ordinary1023 median349.651837ms, P95 358.015701ms, all1024 span throughput2.867879 images/s vs frozen original B4.4 twin13034.111501ms and primary auth-once7225.137459ms (20.6638x descriptive ratio), unchecked7222.415632ms. Option B scaled unmeasured; do not extrapolate compact result or compare different tracks as matched speedup. Next implementable objective: Track B timing repair at 100MHz on existing branch. [Original failed route](M08_6_3C6_NATIVE_FAILURES_AND_KERNEL_MACRO_FIX_2026_12_15.md): WNS -1.208, WHS +0.016, TNS -15602.125ns, 49349 endpoints, PS RVALID via source observer quiet/authority_live/engine permit to CSR readback and accumulator CE/R. Preserve original failed DCP, no unchanged reroute/clock waiver. Source-first localized/staged fault-permit audit, immediate admission denial and commit quarantine, AXI debt, no new ownership release, adversarial real RTL for both geometries, then fresh native route only after source and exact CI pass; must retain nonnegative setup/hold, no loops/critical DRC and exact numerical/fault behavior. Preserve accepted Track A artifact; shared RTL modifications require regressions, not repeat accepted physical run. Track B native/physical gates subsequent. M08.7 formal comparison remains planned. This analysis/handoff performs no new development beyond records.
