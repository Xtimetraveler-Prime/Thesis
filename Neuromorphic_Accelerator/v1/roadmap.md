# Neuromorphic Accelerator v1 — research roadmap

**Updated:** 2026-12-14 (America/Denver)  
**Current gate:** M08.5.5 — Option A Track B admission and physical baseline (source admission implemented; exact trained verification pending)  
**Next gate:** M08.5.5 scaled model identity, exact source/C/RTL parity and distinct geometry/transport admission; keep all 96 lifetime exchanges

This is the authoritative current research plan, not a chronological lab notebook. Read the [architecture and comparison contract](docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) for terminology and design decisions and the [development history and handoff index](history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md) for implementation details, original evidence, troubleshooting and resumption instructions. Dated records are historical unless the current roadmap explicitly identifies them as active.

## 1. Research direction

Develop an independent, high-throughput FPGA spiking neural network accelerator on the KV260. Preserve the numerical behavior of selected trained networks while removing unnecessary constraints inherited from the Loihi digital twin. Virtualization extends the capacity of the accelerator; it should not force DDR traffic when state or weights fit in faster memory.

**Research questions:** How much performance does virtualization cost as working sets exceed on-chip capacity? How much can event sparsity, memory locality, caching, parallel processing and workload-aware specialization recover? How efficiently can an unconstrained FPGA architecture execute the same workloads as our Loihi v3 digital twin?

The intended contribution is a controlled evaluation of these interactions on real hardware, not a claim to have invented paging, sparse event processing, time-multiplexing or off-chip synapses. See [literature review](../../LitReview.md), [original architecture trade study](docs/M01_ARCHITECTURE_OPTIONS.md) and [prior-art configurations](docs/M07_PRIOR_ART_CONFIGURATION_COMPARISON.md).

## 2. Design principles

- **Numerical compatibility, not architectural emulation.** Keep the frozen trained weights, input encoding, mathematical dynamics, tick/route causality and readout when comparing against the twin. Do not reproduce its packet format, logical core size, memory layout or scheduling restrictions.
- **Optimize for the workload.** Maintain a general LIF path and a proven exact specialized path for the frozen full-decay MNIST networks. Remove unused operations and unnecessary state movement; optimize physical lanes, pipelines, event representation, accumulator and storage widths only under proven bounds.
- **Memory hierarchy first.** Keep useful working sets resident, use caching and double buffering where beneficial, spill only necessary data to protected DDR. Forced paging remains an experimental control, not the fastest default.
- **Move work toward PL.** Host-assisted Option A is a correctness and comparison baseline. Option B moves synaptic accumulation, event routing and scheduling into the accelerator. Distinguish event-indexed accumulation from actual neuron-update skipping.
- **Correctness before claims.** Validate against independent oracles; distinguish PC models, RTL simulation, native synthesis/route and physical execution. Retain necessary ownership, fault quarantine and recovery protections even when optimizing performance.

## 3. Workloads and architecture variants

The full definitions, supported semantics, experimental controls and timing boundaries are in the [architecture and comparison contract](docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md).

| Dimension | Meaning |
| --- | --- |
| General LIF profile | Configurable signed24 current/voltage decay, threshold, bias, reset, refractory and persistent state |
| Specialized MNIST profile | Exact simplified path for admitted full-decay, zero-bias/reset/refractory networks |
| Option A | PS encoding, synaptic accumulation and routing; PL neural computation |
| Option B | PS workload management and encoding; PL event/synapse accumulation, neural computation and routing |
| Track A | Frozen v3 compact MNIST, 784→32→10, 42 neurons, 26 ticks |
| Track B | Frozen v3 scaled MNIST, 784→1000→10, 1,010 neurons, 26 ticks |
| Original M06 fixture | 32 neurons, four ticks, five recurrent edges, 17 input events; signed16 correctness regression |

These are separate dimensions: Option A is not Track A, Option B is not Track B, and either option may use an admitted neural profile. Compare the same Track across implementations. Track A precedes Track B; the larger v2 NxTF reconstruction is a possible later extension, not a mandatory gate.

## 4. Milestone overview

| Milestone | Objective | Status |
| --- | --- | --- |
| M01–M03 | Residency study, independent neural oracle and matched workload controls | Complete (PC) |
| M04–M06 | Arithmetic/HLS, event engine, canonical state residency and fault quarantine | Complete (offline) |
| M07 | Cache/scheduling policies and matched analytical ablations | Complete (PC) |
| M08.1–M08.4 | KV260 bring-up, physical neural/event execution and host-paged virtualization | Physically accepted |
| M08.5 | DDR-backed application capability, optimized neural profiles and Option A Track A/B | Active |
| M08.6 | Option B: FPGA-side synaptic processing and autonomous execution | Planned |
| M08.7 | Matched digital twin comparisons and performance characterization | Planned |
| M09 | Analysis, figures, limitations and thesis conclusions | Planned |

<a id="4-m07--schedulingcache-policy-variants-and-ablation-controls"></a>
M07 acceptance and detailed policy/ablation criteria are preserved in the [M07 acceptance review](docs/M07_ACCEPTANCE_REVIEW_2026_11_10.md) and [historical roadmap](history_and_handoff/archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_11_20.md). The anchor above preserves the existing README link.

### M08.5 — Application capability and host-assisted baseline

The protected DDR-backed signed16 Test4 is accepted. The remaining M08.5 work extends that foundation to application workloads without requiring the new implementation to reproduce its fixed single-bank geometry.

| Sub-milestone | Deliverable / acceptance | Status |
| --- | --- | --- |
| M08.5.1 | Shared PC numerical model and exact frozen twin reference semantics; host-current/event-indexed parity | Source CI PASS; original trained checkpoint comparison not separately confirmed |
| M08.5.2 | General signed24 RTL reference plus exact workload-specialized neural profile; compare arithmetic, emitted spikes and state/readout; assess lane/pipeline candidates | Complete (source): general and specialized real RTL CI PASS, owner reports local PASS |
| M08.5.3 | Performance-oriented memory hierarchy and scheduler; protected DDR transport, variable geometry, partial pages, live prior-tick spikes, validated current ingress and native integration | ACCEPTED OFFLINE — prior NPS1/host/HPM owner-local PASS; native C runtime live RTL PASS, static owner/TF-A and native build candidate sources implemented; original Track A one-image native Linux, 100 MHz native Vivado route and exact bit/XSA export accepted; native boot-input DT and baseline BSP/FSBL accepted after exact header-refusal audit; protected FSBL, compatible retained PMU and exact binding accepted offline; native application BL31/inventory accepted offline; exact native package preflight accepted; two-byte DT transport alignment correction pinned before physical release |
| M08.5.4 | Physical Option A Track A; frozen model, per-tick and readout parity; support optimized residency where safe | ACCEPTED — [one-image full trace](docs/M08_5_4_TRACK_A_PHYSICAL_ACCEPTANCE_2026_12_10.md) and [four-image full trace](docs/M08_5_4_TRACK_A_POPULATION_2026_12_10.md) accepted (3,276 and 13,104 exact fields); [full1024 physical baseline ACCEPTED](docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md): 10,240/10,240 counts, 1,024/1,024 predictions, zero RCU warnings, median 284.213 ms/P95 284.521 ms, 3.518 images/s, trace-enabled PL/compact capture; trace-off source C/RTL PASS and owner-local PASS; [distinct native route and Linux ACCEPTED offline](docs/M08_5_4_TRACK_A_TRACE_OFF_NATIVE_ACCEPTANCE_2026_12_10.md), 15.39% LUT and 80% LUTRAM reduction; [exact export and binding inputs ACCEPTED offline](docs/M08_5_4_TRACK_A_TRACE_OFF_EXPORT_ACCEPTANCE_2026_12_11.md); [trace-off BL31/native package ACCEPTED offline](docs/M08_5_4_TRACK_A_TRACE_OFF_PACK_ACCEPTANCE_2026_12_11.md); [trace-off full1024 physical ACCEPTED](docs/M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md): 10240 counts/1024 predictions exact, median 284.484 ms/P95 284.782 ms, no measured latency benefit, unchanged 125696 B/frame; [packed-live source candidate](docs/M08_5_4_TRACK_A_PACKED_LIVE_SOURCE_2026_12_11.md) 56576 B/frame (-54.99%) demonstrated in real C/RTL simulation; [packed native route/kernel ACCEPTED offline](docs/M08_5_4_TRACK_A_PACKED_LIVE_NATIVE_ACCEPTANCE_2026_12_11.md): 14212 LUT, 11969 FF, clean 100 MHz route; [packed exact bit/XSA and binding inputs ACCEPTED](docs/M08_5_4_TRACK_A_PACKED_LIVE_EXPORT_ACCEPTANCE_2026_12_11.md); [packed BL31/native package ACCEPTED offline](docs/M08_5_4_TRACK_A_PACKED_LIVE_PACK_ACCEPTANCE_2026_12_11.md); [packed-live full1024 physical ACCEPTED](docs/M08_5_4_TRACK_A_PACKED_LIVE_PHYSICAL_ACCEPTANCE_2026_12_11.md): 10240 counts/1024 predictions exact, 56576 B/frame (-54.99%) physically confirmed, median 284.052 ms/P95 284.369 ms, 3.5203 images/s; only 0.152% median improvement vs trace-off at higher resource cost; [exclusive component timing source candidate](docs/M08_5_4_TRACK_A_PROFILE_SOURCE_2026_12_11.md) implemented; exact-functional push/PR real C/RTL CI PASS (5 focused tests; each M08 full discovery 1065 PASS/1 skip); owner-local source PASS; [native kernel/PID1 and binding-input candidate](docs/M08_5_4_TRACK_A_PROFILE_NATIVE_CANDIDATE_2026_12_11.md) implemented; [native profiling kernel/PID1 and binding inputs ACCEPTED offline](docs/M08_5_4_TRACK_A_PROFILE_NATIVE_ACCEPTANCE_2026_12_11.md): exact frozen arrays, 217088 B capture, same bit/DT and expanded Image footprint; [native BL31 profile package ACCEPTED offline](docs/M08_5_4_TRACK_A_PROFILE_PACK_ACCEPTANCE_2026_12_11.md): zero changed instruction words, exact binding and loader delta; [full1024 exclusive profile ACCEPTED](docs/M08_5_4_TRACK_A_PROFILE_PHYSICAL_ACCEPTANCE_AND_OPTIMIZATION_2026_12_11.md): exact population readout and scope coverage, median 284.815 ms, SMC 99.1785% of service, 109 calls/frame; [Phase 1 control-path audit and diagnostic source overlay implemented](docs/M08_5_4_CONTROL_PATH_AUDIT_AND_SESSION_CONTRACT_2026_12_11.md); [Phase 1A owner-local and CI PASS; Phase 1B bounded post-service snapshot and BL31-only build gate](docs/M08_5_4_CONTROL_SNAPSHOT_SOURCE_AND_NATIVE_GATE_2026_12_11.md) implemented; [diagnostic BL31 ACCEPTED offline and distinct physical gate implemented](docs/M08_5_4_CONTROL_SNAPSHOT_NATIVE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_11.md); exact retained binding, RX +4096 B, no protection change; [physical snapshot ACCEPTED; Phase 2A source study](docs/M08_5_4_CONTROL_SNAPSHOT_PHYSICAL_ACCEPTANCE_AND_PHASE2A_2026_12_11.md): 97.1965% service in IPI exchanges, 286.049 ms median; 96-to-49 exchange coalescing test-only pending fault proof, [Phase 2B PMU audit and exact-read native gate](docs/M08_5_4_PHASE2B_PMU_READINESS_AUDIT_AND_NATIVE_GATE_2026_12_11.md) implemented; no check removed; native review pending; [exact first-fault workspace recovery](docs/M08_5_4_PHASE2B_PMU_WORKSPACE_RECOVERY_2026_12_11.md) implemented after pre-compile provenance refusal; [optimized PMU native ACCEPTED and matched binding/package gate](docs/M08_5_4_PHASE2B_PMU_NATIVE_ACCEPTANCE_AND_BOUND_PACKAGE_2026_12_11.md) implemented; [matched native package ACCEPTED offline, distinct physical gate implemented](docs/M08_5_4_PHASE2B_PMU_BOUND_PACKAGE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_11.md); zero BL31 instruction delta, 38 RX binding/timestamp bytes only; [exact-read PMU physical ACCEPTED](docs/M08_5_4_PHASE2B_PMU_PHYSICAL_ACCEPTANCE_2026_12_11.md): 10240/10240 counts, 1024/1024 predictions, median 247.604 ms (-13.44% vs matched diagnostic), 4.038 images/s (+15.53%), unchanged protections; [Phase 2C source-only qualification study](docs/M08_5_4_PHASE2C_LIFETIME_QUALIFICATION_2026_12_11.md) implemented, all 47 omitted samples expose transient counterexamples, exact native source capture reviewed; [singleton IPI0 source/native candidate](docs/M08_5_4_PHASE2C_IRQ_FAST_PATH_2026_12_11.md), exact host differential PASS; [IRQ native ACCEPTED offline and matched package gate](docs/M08_5_4_PHASE2C_IRQ_NATIVE_ACCEPTANCE_AND_BOUND_PACKAGE_2026_12_11.md), native static fast path verified; [matched IRQ package ACCEPTED offline and distinct physical gate](docs/M08_5_4_PHASE2C_IRQ_BOUND_PACKAGE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_14.md), zero BL31 instruction delta; [Phase 2C physical ACCEPTED](docs/M08_5_4_PHASE2C_IRQ_PHYSICAL_ACCEPTANCE_2026_12_14.md), median 245.387 ms, 4.075 images/s, exact 10240 counts/1024 predictions; [Phase 2D fixed-route polling source/native gate](docs/M08_5_4_PHASE2D_FIXED_ROUTE_POLLING_2026_12_14.md) actual vendor differential PASS; [Phase 2D.1 native ACCEPTED offline, distinct physical gate](docs/M08_5_4_PHASE2D_NATIVE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_14.md), generic polling calls eliminated, RW unchanged; [Phase 2D.1 physical ACCEPTED](docs/M08_5_4_PHASE2D1_PHYSICAL_ACCEPTANCE_2026_12_14.md), exact readout, median245.396 ms, no meaningful timing improvement; [Phase 2D.2 OBR-only source/native gate](docs/M08_5_4_PHASE2D2_OBR_ONLY_SOURCE_AND_NATIVE_GATE_2026_12_14.md), conditional source differential PASS; [Phase 2D.2 native ACCEPTED offline and distinct physical gate](docs/M08_5_4_PHASE2D2_NATIVE_ACCEPTANCE_AND_PHYSICAL_GATE_2026_12_14.md), both OBR-only polling sites confirmed, RW unchanged; [Phase 2D.2 physical ACCEPTED and compact closeout](docs/M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md), exact 10240 counts/1024 predictions, mean239.939 ms, median239.877 ms, 4.168 images/s, 2.232% lower mean vs Phase 2D.1; nine consumed full1024 controls; retain all 96 exchanges |
| M08.5.5 | Physical Option A Track B; larger network, bounded allocation and frame reset, original matched validation population | ACTIVE — owner-approved next objective, [scaled baseline and Phase 3 sequence](docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md); [source admission and scaled C/RTL regression](docs/M08_5_5_TRACK_B_SOURCE_ADMISSION_2026_12_14.md) implemented; prior real C/RTL push/PR and 18/18 CI PASS; digest serializer corrected, corrected-head CI and exact trained owner parity pending; no native/physical admission; early descriptive comparison with frozen v3 Track B after acceptance |

### M08.6 — FPGA-side synaptic processing

| Sub-milestone | Deliverable / acceptance | Status |
| --- | --- | --- |
| M08.6.1 | Compact, versioned axon-indexed weights/CSR or equivalent; derive safe numeric widths, residency and DDR bounds | Planned |
| M08.6.2 | Parallel/pipelined PL event ingestion and weighted accumulation, exactly matched to frozen numerical reference | Planned |
| M08.6.3 | Integrated autonomous scheduling, tick barriers, routing, caching and legal sparse-update skipping; preserve both options, general/specialized paths and fault protection | Planned |
| M08.6.4 | Physical Option B Track A and Track B, complete frame and application population parity | Planned |

### M08.7 — Matched evaluation

Compare v3 digital twin, Option A and Option B on each same frozen model and population. Include fastest admitted configurations and resource/placement/sparsity controls where feasible; disclose differences in security, work and timing scope. Record end-to-end and PL timing, throughput, neural activity, transfer traffic, resource use and repeatability. Energy only if measured with a defensible meter. Do not infer physical performance from simulator counts.

M08.5 and combined M08.6–7 remain the two broad parent acceptance gates. Sub-milestones are development checkpoints, not a new gate for each bug. Detailed synthetic 32-neuron timing sweeps are deferred; the original experiment contract is retained as a reference, not an active prerequisite.

## 5. Accepted results and current checkpoint

| Foundation | Accepted scope |
| --- | --- |
| On-chip physical event execution | Original M06 fixture, 17 raw FIFO events, 512 exact values; all neurons advance, not sparse skipping |
| M08.4 physical host paging | Six logical neural pages / one resident 256B bank, 24 dispatches, 512 exact comparisons; host backing, not DDR |
| M08.5 Test4 physical DDR | Same original fixture, protected single-use session, 75 commands / 25 captures, 512 exact checks (128 host input, 384 PL neural), 63,744 sentinel bytes |
| M08.5.1 PC application model | Independent general signed24 numerical model and synthetic full Track A differential |
| M08.5.2 general RTL | 252 pages / 1,764 neuron updates against independent twin scalar reference; synthetic 26-tick trace, malformed/overlap rejection; 18/18 CI, owner reports local phase passed |
| M08.5.2 specialized RTL | Three synthetic Track A frames plus signed64 stress; 104 ticks / 4,368 lane updates, 17 tile fault cases, actual Icarus differential against unchanged general RTL and frozen oracle; [source record](docs/M08_5_2_FULL_DECAY_SOURCE_2026_12_03.md); owner reports local PASS Dec 9 |
| M08.5.3 resident scheduler | 42/1010-neuron synthetic geometries, 3/8/16 lanes, trace on/off, 312 ticks / 113,776 updates, 58 fault cases; real Icarus PASS; [technical record](docs/M08_5_3_RESIDENT_SCHEDULER_2026_12_09.md); owner-reported local PASS |
| M08.5.3 bulk transport | Four synthetic frames, 104 ticks / 29,536 updates, 108 frame/tick commands, 27 negative cases plus default deny; real retained AXI + resident scheduler Icarus PASS; [technical record](docs/M08_5_3_BULK_APPLICATION_TRANSPORT_2026_12_09.md); owner-reported local PASS, no physical DDR claim |
| M08.5.3 NPC1 HPM control | Three synthetic frames, 78 ticks / 28,444 updates, 81 commands, 15 negative cases plus default deny; real HPM + retained AXI Icarus PASS (push); [technical record](docs/M08_5_3_APPLICATION_HPM_CONTROL_2026_12_09.md); owner-reported local PASS; physical ownership/provider not established |
| M08.5.3 host runtime | Actual Python host over HPM RTL, 3 synthetic frames, 78 ticks, 28,444 updates, 81 commands, 17 terminal faults; both RTL CI PASS; [technical record](docs/M08_5_3_APPLICATION_HOST_RUNTIME_2026_12_09.md); owner-reported local PASS; physical backend not established |
| M08.5.3 NPS1 provider | Separate secure ARM/descriptor, portable C provider 3 layouts/55 negatives, changed HPM and host suites both RTL CI PASS; [technical record](docs/M08_5_3_APPLICATION_PROVIDER_2026_12_09.md); owner-reported local PASS at prior boundary; corrected XMPU encoding in next increment; physical allocation not established |
| M08.5.3 pre-Vivado native application | C host runtime real RTL PASS, 3 synthetic frames / 78 ticks / 28,444 updates, 18 terminal faults; static owner, TF-A service and offline native build candidate sources; [technical record](docs/M08_5_3_APPLICATION_PRE_VIVADO_2026_12_10.md); original one-image native Linux receipt reviewed; see next row |
| M08.5.3 native application route | [Linux acceptance and native route candidate](docs/M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md); pinned original Track A weights and one-image native Linux build reviewed; application PS/PL top and route-only runner 18/18 CI PASS; native route ACCEPTED (100 MHz, WNS +1.219 ns, WHS +0.015 ns, 0 DRC/methodology, 12,957 LUTs / 9,626 FF); exact checkpoint bit/XSA export ACCEPTED; native baseline BSP/FSBL, DT, protected FSBL, compatible PMU and binding accepted offline; application BL31 and inventory accepted offline; original package preflight accepted, word-aligned DT transport correction pinned |
| M08.5.4 physical Track A | [Full1024 accepted original](docs/M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md): exact sampled full traces and complete population readout, reported 27,648 commands/128,712,704 AXI bytes, raw monotonic service median/P95 284.213/284.521 ms; no RCU warnings; trace-enabled PL, compact capture. |

Test4 and all nine accepted full1024 Track A originals must not be repeated. Native application route and physical MNIST established for reviewed configurations including trace-off and packed-live; packed device-reported traffic reduction physically confirmed. Externally instrumented DDR traffic, substantial/repeatable latency speedup, component timing attribution, global drain and general safe warm reuse not established. Accepted controls are not the final optimized implementation.

**Next development action:** [Owner-approved scaled Track B and Phase 3 sequence](docs/M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md). M08.5.4 closed with [Phase 2D.2 physical acceptance](docs/M08_5_4_PHASE2D2_PHYSICAL_ACCEPTANCE_2026_12_14.md). Verify [Track B source admission and scaled C/RTL regression](docs/M08_5_5_TRACK_B_SOURCE_ADMISSION_2026_12_14.md), exact original frozen model/population and independent numerical parity; then distinct geometry/transport and memory/deadline qualification, native and one/few-image physical gates before full1024. Compare against existing optimized twin descriptively with security/timing scopes disclosed. Then Phase 3 hardware-assisted lifetime study before M08.6 PL synaptic processing; retain 96 exchanges until replacement obligations are proved. Formal matched evaluation remains M08.7. No prior physical replay, frozen twin changes, official TEST access or merge. See [current handoff](history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md#current-handoff).

## 6. Documentation and working method

| Reference | Purpose |
| --- | --- |
| [Architecture and comparison contract](docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) | Definitions, exact workload semantics, performance strategy and future comparisons |
| [Development history and handoff index](history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md) | Current resume point, accepted evidence, known issues/fixes, source/local workflow |
| [Application pivot](docs/M08_APPLICATION_PIVOT_2026_12_02.md) | Initial application PC/RTL decisions and original model run commands (dated) |
| [Original Test4 acceptance](docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) | Physical DDR evidence, hashes and limitations |
| [Historical roadmap through Dec 2](history_and_handoff/archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_12_02.md) | Complete displaced chronology, old status text and links |
| [Historical roadmap through Nov 20](history_and_handoff/archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_11_20.md) | Earlier chronology and troubleshooting |

Work on the existing development branch and draft PR #95; keep earlier draft PRs #93/#94 and the frozen twin intact. No merge without explicit direction. Each functional increment includes actual tests, honest CI/native/physical status and reproducible owner-local commands. New hardware images require native timing/DRC/source and payload validation, the existing cold one-shot workflow, supervised cooling and retained originals; no automatic retry, post-release debugger access or unsafe memory reuse. Details and historical recipes are in the handoff index; no old runbook authorizes a new session.

Keep this file concise: update the current gate and milestone status, put detailed architecture decisions, experiments, results and troubleshooting in [docs](docs/README.md), and development handoffs, verification runbooks and superseded timelines in [history_and_handoff](history_and_handoff/README.md). The README remains a separate future content cleanup.
