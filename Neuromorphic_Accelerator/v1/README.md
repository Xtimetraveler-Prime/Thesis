# Neuromorphic Accelerator v1

A research FPGA accelerator for spiking neural networks (SNNs), developed on the AMD/Xilinx Kria KV260. The project investigates how to execute neural workloads as efficiently as possible while preserving exact numerical behavior and extending capacity beyond on-chip memory.

The central questions concern **neural-state virtualization, sparse event execution, memory locality, hardware parallelism and FPGA resource limits**. Unlike the frozen [Loihi v3 digital twin](../../Loihi_Digital_Twin/v3/), this accelerator is free to optimize its physical architecture, memory layout and scheduling. The objective is numerical compatibility with shared workloads, not another Loihi emulator.

## Start here

| Need | Reference |
| --- | --- |
| Research questions and project lineage | [Thesis overview](../../README.md) |
| Current milestones, next experiment and acceptance criteria | [M01–M09 roadmap](roadmap.md) |
| Neural profiles, Options A/B, Tracks A/B and planned comparisons | [Application architecture and comparison contract](docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) |
| Resume development, current branch and local verification | [Current handoff](history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md#current-handoff) |
| Technical decisions, results and troubleshooting | [Technical documentation index](docs/README.md) |
| Development history, runbooks and archived plans | [History and handoff index](history_and_handoff/README.md) |
| Exact signed16 LIF semantics and event ordering | [M02 reference contract](docs/M02_PROVISIONAL_LIF_CONTRACT.md) |
| Matched synthetic workloads and measurement definitions | [M03 experimental contract](docs/M03_WORKLOAD_AND_MEASUREMENT_CONTRACT.md) |
| Physical KV260 implementation and accepted DDR-backed inference | [Successful bitstream methods](docs/M08_KV260_SUCCESSFUL_BITSTREAM_METHODS_2026_11_20.md), [Test4 physical acceptance](docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) |
| Prior-art comparisons | [Thesis literature review](../../LitReview.md), [M07 prior-art configuration comparison](docs/M07_PRIOR_ART_CONFIGURATION_COMPARISON.md) |

The roadmap is authoritative for current status. The handoff is the entry point for continuing development; dated runbooks and historical documents are not active task queues or physical authorizations.

## Architecture in brief

The design separates neural arithmetic from event scheduling, synaptic accumulation and memory residency. Each component can be optimized independently, subject to exact numerical behavior, tick/route causality and memory ownership.

The development foundations are:

1. **Independent numerical contract.** The M02 dense and queued references establish exact LIF updates, signed synaptic accumulation, recurrent delays and event ordering. Quiet-neuron behavior is checked explicitly.
2. **Workload and traffic controls.** M03 generates reproducible, role-isomorphic synthetic networks that vary activity locality while preserving neural work, and estimates state/synaptic traffic without treating it as a physical DDR measurement.
3. **On-chip prototype.** M04 audited reusable arithmetic; M05 built an FPGA-targeted signed32 rolling/event-oriented inference path with original HLS/RTL verification and host-facing stream/control experiments.
4. **Virtualized state.** M06 established a canonical 64 KiB scratch-backed image with bounded resident slots, page fills, dirty evictions and original HLS AXI reads/writes through original AMD SmartConnect/width converters **in offline simulation**.
5. **Fault/commit boundaries.** M06 guard RTL detects AXI error responses, a watchdog poisons epochs with missing acknowledgment, and trace/metrics quarantine releases output only after successful completion. The simulated recovery test uses an explicit testbench-owner reset and entire image rewrite; it is not automatic hardware rollback.
6. **Cache and service policies.** M07 added direct vs LRU, four-way logical M03 controls, fixed-byte-budget locality sweeps, experimental causal history eviction and source-only queue/event-batching/synapse-record sensitivity. M06 software state transfers used assumed cycle costs and modeled backpressure, not measured DDR timing. [M07 acceptance](docs/M07_ACCEPTANCE_REVIEW_2026_11_10.md).
7. **Physical FPGA foundation.** M08 independently verified signed16 neural computation, raw event ingress, host-backed paging and protected PS/PL DDR-backed inference on KV260. The original fixed single-bank workload is a correctness anchor, not an optimal memory hierarchy.
8. **Application architecture.** A general signed24 PC model and RTL page engine support the numerical semantics used by the v3 MNIST networks. The research direction adds exact workload specialization, parallel/pipelined computation, on-chip residency/caching where beneficial and accelerator-side synaptic processing.

### Application profiles and comparison

| Dimension | Variants |
| --- | --- |
| Neural execution | General LIF; planned exact full-decay MNIST specialization |
| Processing partition | Option A: host-assisted synaptic accumulation and routing; Option B: FPGA-side accumulation and routing |
| Workload | Track A: frozen 784→32→10 MNIST network; Track B: frozen 784→1000→10 network |
| Memory | On-chip residency, cached DDR, forced paging as an experimental control |

Options describe **where work is performed**; tracks describe **which trained network is evaluated**; profiles describe **how its required neuron semantics are implemented**. Compare the same frozen network and input population across implementations. Virtualization extends capacity rather than forcing unnecessary external memory accesses. Full definitions and measurement boundaries are in the [architecture and comparison contract](docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md).

### What has been verified

| Milestone | Accepted result | Evidence |
| --- | --- | --- |
| M01 | PC-only block/individual/hybrid residency tradeoffs; block grouping selected provisionally | [M01 design options](docs/M01_ARCHITECTURE_OPTIONS.md) |
| M02 | PC-only exact integer LIF reference and independent event-queued cross-check | [M02 tests](docs/M02_TESTS_EXPLAINED.md) |
| M03 | PC-only synthetic workloads, safe-sparse equivalence and four-way analytical traffic | [M03 contract](docs/M03_WORKLOAD_AND_MEASUREMENT_CONTRACT.md) |
| M04 | HLS engine numerical/interface reuse audit and bounded host candidate; no M04 synthesis required | [M04 audit](docs/M04_HLS_ENGINE_AUDIT.md) |
| M05 | Offline signed32 on-chip inference and original integrated HLS/RTL simulation | [M05 accepted evidence](docs/M05_ACCEPTANCE_REVIEW_2026_11_09.md) |
| M06 | Five original Vivado 2025.2 HLS+AMD owner PASS archives: G3.3 32 neurons × 4 ticks, one-slot neural/state parity; G4 read/write SLVERR, held-B watchdog, simulated restore and postcommit publication | [M06 accepted evidence, SHAs and nonclaims](docs/M06_ACCEPTANCE_REVIEW_2026_11_10.md) |
| M07 | PC-only cache policy and locality/capacity/batching ablations; modeled M06 service and assumed FIFO/queue timing | [M07 scope-limited acceptance](docs/M07_ACCEPTANCE_REVIEW_2026_11_10.md) |
| M08 physical event ingress | Original 32-neuron, four-tick network: 17 fabric FIFO events, 512 exact input/neural checks | [Original physical acceptance](docs/M08_D3D2E_OWNER_PHYSICAL_ACCEPTANCE_2026_11_20.md) |
| M08.4 host-paged state | Six logical 256-byte neural pages / one resident bank, 24 dispatches, 512 exact comparisons; JTAG-host backing, not PS DDR | [Original host-paged acceptance](docs/M08_4_FIRST_OWNER_PAGED_NEURAL_PHYSICAL_2026_11_20.md) |
| M08.5 DDR-backed state | Protected single-use physical Test4: 75 commands, 25 captures, 512 exact numerical checks (128 host input, 384 PL neural) | [Original Test4 acceptance](docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) |
| M08.5 application foundation | General signed24 PC model and RTL page engine, synthetic Track A differential against independent v3 reference; 252 pages / 1,764 neuron updates in RTL regression | [Application pivot and source verification](docs/M08_APPLICATION_PIVOT_2026_12_02.md), [current roadmap](roadmap.md) |

**Scope:** PC models, actual RTL simulation, native synthesis/route and physical execution are distinct evidence levels. The physical signed16 DDR result does not establish physical MNIST, sparse neuron skipping, measured DDR bandwidth, acceleration, energy or safe general warm reuse. The full trained-model and optimized application acceptance gates are tracked in the roadmap. The original M06 watchdog is a directed simulation test threshold, not a physical memory-service deadline.

## Source and development workflow

| Path | Purpose |
| --- | --- |
| `src/neuromorphic_accelerator_v1/` | Independent neural, residency, workload and traffic models |
| `hls/` | FPGA-oriented neural engines, Vitis HLS projects and source |
| `rtl/` | Neural arithmetic, transport, control, memory/residency and fault-containment RTL |
| `kernel/` | Linux device ownership, memory and accelerator session interfaces |
| `firmware/` | Protected boot and platform integration sources |
| `scripts/` | Host model runs, toolchain/owner experiment runners and evidence packaging |
| `tests/` | Unit, regression, negative-contract and testbench source tests |
| [`docs/`](docs/README.md) | Technical decisions, numerical/interface contracts, results and troubleshooting |
| [`history_and_handoff/`](history_and_handoff/README.md) | Development checkpoints, verification runbooks and superseded history |
| [`roadmap.md`](roadmap.md) | Current research plan and acceptance gates |
| `.github/workflows/` (repository root) | No-board milestone CI workflows |

Before continuing development, read the current handoff and confirm the actual Git branch and revision. Do not switch to main or create a new branch/PR simply to resume an existing milestone. Use the established branch/PR workflow and preserve uncommitted work. Exact pull and targeted verification commands for the active checkpoint are maintained in the handoff.

From an updated checkout of the intended revision, the following is a general **offline** source-verification example, not a request to repeat already accepted tests:

~~~bash
cd ~/Git/Thesis/Neuromorphic_Accelerator/v1
git status --short
git log -1 --oneline
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application*.py' -v
~~~

For a broader host regression when relevant (without hardware):

~~~bash
python3 -m unittest discover -s tests -v
~~~

Python 3 and Icarus Verilog (`iverilog`, `vvp`) support the host/RTL regressions. Declaration-only stubs do not simulate actual HLS or AMD behavior. Genuine vendor synthesis/route and physical tests use the separately documented owner-local Vivado/Vitis flow (accepted native version 2025.2). Original generated IP, bitstreams, raw logs and evidence under `~/Thesis_Evidence/` stay outside Git and are not overwritten.

For functional increments, document the actual test purpose, fixtures, outcomes, negative cases and scope limitations in technical records. Verify exact-HEAD CI and distinguish it from native or physical evidence; use original immutable evidence for hardware claims. Update the roadmap's status only when justified and the current handoff when resumption details change. No merge without explicit owner direction.

<a id="next-m07-and-later-physical-validation"></a>
## Research evaluation and physical validation

Development proceeds from shared numerical semantics to optimized application execution, then matched measurements against the frozen digital twin. M07 cache/scheduling and locality controls remain useful experimental foundations, not an unfinished prerequisite. M08 develops host-assisted and FPGA-side Track A/B inference; M09 analyzes virtualization cost, sparse work, locality, timing and resource tradeoffs with appropriate uncertainty. The [roadmap](roadmap.md) controls the exact sequence; the [comparison contract](docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) defines matched measurement boundaries.

**Physical safety:** no archived JTAG/DDR instructions authorize a new physical operation. A changed image requires exact native review, the existing protected cold one-shot session workflow, operator preflight/supervision and actual cooling; no automatic retry, unsafe allocation release or post-release debugger access. Previously accepted runs remain immutable. The official MNIST TEST partition stays sealed; use the original frozen TRAIN-derived validation population for the planned comparisons. See the [current handoff](history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md) for detailed requirements.

## Project origin and history

The original Loihi-inspired [v3 digital twin](../../Loihi_Digital_Twin/v3/) established physical FPGA/PS architecture and measurement foundations and is frozen for comparison. This accelerator does not copy its logical-core restrictions or claim silicon fidelity. Cite [YANA, SENECA, HiAER-Spike and other prior art](../../LitReview.md) and keep comparisons scientifically matched.

Detailed status chronologies no longer belong in the project introduction. The [previous README archive](history_and_handoff/archive/README_CHRONICLE_THROUGH_2026_12_02.md) preserves the full November 19–20 status history, original observations and former verification guidance. Earlier M05/M06 history is available at the [SHA-pinned earlier README](https://github.com/Xtimetraveler-Prime/Thesis/blob/33916fffd4f5935aac9ec060a0e62d92977b3c05/Neuromorphic_Accelerator/v1/README.md). Technical evidence remains in [docs](docs/README.md); development chronology is in [history_and_handoff](history_and_handoff/README.md).
