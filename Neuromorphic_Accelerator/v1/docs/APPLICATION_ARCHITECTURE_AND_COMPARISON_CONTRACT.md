# Application architecture and digital twin comparison contract

**Decision:** owner-approved 2026-12-02 performance-first application direction. This is the durable technical contract referenced by the [roadmap](../roadmap.md). It supersedes the fixed single-bank application assumption in the initial [application pivot](M08_APPLICATION_PIVOT_2026_12_02.md), without altering accepted numerical or physical evidence. Proposed optimizations are design targets, not measured results.

## Purpose and independent axes

The accelerator is not a fourth Loihi digital twin. For direct comparisons, reproduce the frozen workload's observable integer behavior, not the twin's architecture. An architecture is a computation method, a track is a trained network, a profile is an arithmetic/state contract, and a placement policy is a residency decision. Do not conflate them.

| Axis | Values | Definition |
| --- | --- | --- |
| Implementation / option | Frozen Loihi v3, accelerator Option A, accelerator Option B | Twin uses its original Loihi-inspired execution; A keeps weighted accumulation and routing on PS; B moves them to PL, PS encodes inputs and manages workload |
| Neural profile | General signed24 LIF; specialized full-decay MNIST | Configurable general dynamics vs an exactly equivalent admitted simplification |
| Workload track | Track A; Track B | Compact 42-neuron vs scaled 1,010-neuron original v3 models |
| Placement policy | On-chip resident, cached DDR, forced DDR paging; JTAG host paging historical control | Distinct backing/transfer costs; choose fastest legal residency by default |
| Execution strategy | Dense timestep traversal, event-indexed weighted accumulation, exact sparse neuron skipping where proven | Event ingress or indexed synapses alone do not establish avoided neuron updates |
| Measurement mode | Full service, PL compute/service, scoped debug/full trace | Distinct time boundaries and observation overhead; never mix denominators |

Option A and Option B must share an independently checkable neural computation contract, not necessarily identical physical memory layout. A deliberately retains actual PS work; B should reduce it. Either may use the general or specialized neural profile. Track A and B are separate models and are not themselves a matched acceleration pair.

## Frozen workload identities

| Property | Original signed16 regression | v3 Track A | v3 Track B |
| --- | --- | --- | --- |
| Structure | 32 recurrent neurons | 784→32→10 | 784→1000→10 |
| Computational neurons | 32 | 42 | 1,010 |
| Stored synapses | 5 recurrent edges | 25,408 | Read exact original frozen graph/weights; do not infer sparse storage from geometry |
| Steps | 4 | 25 injection + 1 drain | 25 injection + 1 drain |
| Semantics | signed16, 3/4 truncate-toward-zero leak | signed24 saturating, round-away Q12 decay, strict threshold | Same default frozen training dynamics; verify actual admitted model |
| Input / readout | 17 external events, full state oracle | Original 784-byte raw pixel quota/phase encoder; 10 output spike counts, first argmax | Same encoder and readout; original frozen B2.4 network |
| Accepted physical twin execution | Not a twin workload | 26 dispatches/image, 42 neurons | 702 dispatches/image, 27 logical cores / 3 resident slots |

Source authority: [v3 Track A freeze](../../../Loihi_Digital_Twin/v3/docs/P06_TRACK_A_SOFTWARE_BENCHMARK_FREEZE.json), [v3 Track B freeze](../../../Loihi_Digital_Twin/v3/docs/P06_B2_4_FROZEN_TRAINED_CHECKPOINT_AND_DDR.md), [matched population and timing contract](../../../Loihi_Digital_Twin/v3/docs/P08_B1_MATCHED_TRACK_A_LATENCY_CONTRACT.md), [v3 freeze/handoff](../../../Loihi_Digital_Twin/v3/docs/P08_B_NEXT_CHAT_HANDOFF_SEED_2026_11_05.md), [original v3 scalar neuron oracle](../../../Loihi_Digital_Twin/v3/src/loihi_twin_v2/p06_integer_oracle.py). The [v2 NxTF reconstruction](../../../applications/mnist_v2_nxtf/README.md) (4,218 neurons, 338,880 expanded connections, 100 ticks) is a later optional extension, not a current milestone dependency.

Track A checkpoint SHA256 `0b0e8a2a9be3ceb19f206f8f55bfd8e73b52e7c2e39f271d7696c39fc9b6fd88`; effective weight SHA256 `1396f93d21f03b7cff6580ed9cc3176ce40a7afaf53254643120174572b9fe0b`. Original matched 1024 TRAIN-derived pixel pool SHA256 `739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e`. Original indices, labels and order are pinned by v3 source audit. Use the existing TRAIN-derived validation population, no retraining, reselection, test partition access or new accuracy claim. The first original image is a pilot, not a population accuracy estimate.

## Neural execution profiles

### General signed24 reference

The admitted P06 integer contract computes current-work from previous current plus signed64 weighted sum, saturates signed24 **before** decay, saves current after decay, then uses pre-decay current-work with independently decayed voltage and bias for the candidate voltage. Q12 decay is round away from zero; threshold comparison is strict greater-than; reset and refractory follow the original oracle. The existing `m08_application_lif24.v` and `m08_application_page24.v` are a single-lane source-tested baseline. They are not a final throughput decision. Preserve the separate accepted signed16 M06 RTL and oracle unchanged.

### Specialized full-decay MNIST

For the frozen Track A and default Track B neuron profile, current_decay = voltage_decay = 4096 (100% removal), hidden/readout thresholds 32/8, bias = reset = refractory_ticks = 0. The profile is eligible only after validating the actual deployment parameters and initial/current/refractory state invariants. With initial current zero and no refractory, every saved current is zero, prior voltage is completely removed, and:

```text
sum[t] = sum of admitted effective weights for actual incoming events
work[t] = sat24(sum[t])
spike[t] = (work[t] > threshold)
saved_current[t] = 0
saved_voltage[t] = 0 if spike[t] else work[t]
saved_refractory[t] = 0
spike_count[t] = spike_count[t-1] + spike[t]
```

For thresholds 32 and 8, comparing the unsaturated signed64 sum to the threshold also produces the identical spike decision; however, any observed membrane/current output must still implement the exact saturation/reset semantics. The first tick may not discard an arbitrary nonzero saved current. Reject or use the general path for an inadmissible parameter/state profile. Keep explicit epoch and prior-spike causality (hidden tick t feeds output tick t+1; final drain handling matches the original contract). No golden spike or future currents supplied to the device.

Potential optimizations: remove decay multiplication/rounding, unused bias/refractory logic and unnecessary previous-state loads. Keep actual spike counts, previous/current bitmaps and requested observable state; a trace mode can reconstruct or capture otherwise dead state. Prove the simplified path against independent scalar/general RTL, including signed saturation, threshold equality, negative weights, boundary tick, zero events and frame reset. This equivalence is not itself a measured speedup. Specialized profile remains planned until source, native and physical gates pass. Exact general dynamics still matter for other recurrent/persistent-state workloads.

## Performance-first architecture strategy

Start with the general engine as a correctness baseline; develop optimized specialization before application DDR integration. Evaluate physical lane counts, pipeline depth, arithmetic widths, AXI burst efficiency, BRAM/URAM capacity, critical-path timing and resource tradeoffs; choose using actual synthesis/route and workload measurements rather than fixing one sequential lane or seven-neuron pages as architectural law. Use bound-proven narrow accumulators/encoded weights only if exact signed24 behavior is preserved; the signed64 reference remains the check.

Favor on-chip spike bitmaps, counters, shared parameters, resident hot state and hot weight rows. Make DDR an overflow/backing hierarchy with compact layout, caching, dirty-only writeback and overlapped transfers where safe. In Option A PS accumulates weighted currents from real prior PL spikes; Option B uses actual event-indexed weight fetch and PL accumulation/routing. Input generation, output readout and final trace costs must be labeled. Repeated full state loads/saves and per-page PS MMIO handshakes are not required in the fast mode. The existing protected 64KiB DDR pool is a tested bound, not a general application allocation; Track A weights at signed32 alone require 101,632 bytes. Any expansion/alternative mapping must validate bounds, ownership, isolation and lifecycle, and retain fault containment. Do not weaken checks merely to win a comparison.

Parallelism, sparsity, caching and memory residency are testable design choices. A high-throughput specialized design may need no persistent current/voltage DDR at all on these tracks. To study neural-state virtualization itself, retain the signed16 correctness regression and an appropriate persistent-state matched workload, and use forced residency controls where meaningful. Do not claim the full-decay tracks alone establish the benefit of sparse persistent-state skipping.

## M08.7 planned comparison matrix

| Workload | v3 twin baseline | Accelerator Option A | Accelerator Option B |
| --- | --- | --- | --- |
| Track A original model and 1024 input population | Existing accepted original physical v3 records | Planned physical | Planned physical |
| Track B original model and 1024 input population | Existing accepted original physical v3 records | Planned physical | Planned physical |

For each accelerator option, compare general versus specialized if both feasible, fast natural placement versus forced paging or constrained residency as appropriate, and event-indexed vs dense update controls under fixed semantics. An on-chip configuration too large to fit is **unavailable**, not extrapolated. Separate synaptic sparsity, source activity, actual neuron updates/avoided updates, working set and locality. Additional synthetic sweeps are deferred until useful for the research question. Historical six-cell signed16 controls are in [M08.5 matched experiment contract](M08_5_MATCHED_EXPERIMENT_CONTRACT.md) (historical statuses superseded by Test4 acceptance), not mandatory before application development.

Require identical model, effective weights, input sequence, 26 ticks, per-frame reset and readout, independent full numerical parity or separately declared sampled trace scope. No comparison of A-model with B-model as matched compute speedup. Keep official TEST sealed. Use physical timing in actual clock domains; report whole-image service including reset, encoding, routing, memory transfers, neural work, readout/result commit; separately report PL-only and PS control spans if instrumented. Exclude initial bitstream/ELF download and post-service JTAG retrieval from image service, and isolate trace collection overhead; record what is included if old twin and new Linux service boundaries differ. Do not claim equality of timer scopes by name alone.

Report latency distribution (median/P95), throughput, achieved clocks, LUT/FF/BRAM/URAM/DSP, actual transfers/stalls, active/skipped work and repeatability. Energy only with defensible meter. Original v3 [B4.5 closeout](../../../Loihi_Digital_Twin/v3/docs/P08_B45_FULL1024_QUANTITATIVE_CLOSEOUT_AND_B46_HANDOFF_2026_11_05.md) provides distinct original/once/unchecked single-session baselines; [freeze record](../../../Loihi_Digital_Twin/v3/docs/P08_B_NEXT_CHAT_HANDOFF_SEED_2026_11_05.md) records the canceled paired study. Treat single-session medians as descriptive, not statistical paired speedup. Report security/integrity differences (including prior unprotected v3 paths) instead of silently equating them. No new twin programming or retraining implied. No speed, power, resource reduction or application accuracy claim from the current accelerator PC/RTL source.

## Milestone placement

M08.5.1 reference semantics; M08.5.2 general and specialized profiles; M08.5.3 memory hierarchy and scheduler; M08.5.4/5 Option A physical Track A/B; M08.6.1 storage, M08.6.2 PL synaptic pipeline, M08.6.3 integration/caching/scheduling, M08.6.4 Option B physical Track A/B; M08.7 comparison; M09 analysis. Current statuses live only in [roadmap](../roadmap.md). Document optimization decisions, proof scope and actual test results in subsequent dated records rather than expanding the roadmap.
