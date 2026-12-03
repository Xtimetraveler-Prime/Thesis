# Technical documentation

This directory is the durable engineering and research record of Neuromorphic Accelerator v1.

**Keep here:** architecture decisions and their rationale, numerical and hardware interface contracts, independent verification methods, accepted and failed experimental results, root-cause analyses and troubleshooting solutions. A mixed document with unique substantive engineering information remains here even if it also includes historical commands or has “handoff” or “runbook” in its title. Machine-readable JSON contracts and pinned source/evidence inputs stay in their existing locations.

**Keep elsewhere:** next-chat task queues, development status histories, operator-only verification recipes and superseded roadmap snapshots belong in [history_and_handoff](../history_and_handoff/README.md). The [roadmap](../roadmap.md) alone governs the current research direction and milestone status. The [current handoff](../history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md#current-handoff) is the resumption entry point, not a second roadmap.

## Recommended technical entry points

| Topic | Record |
| --- | --- |
| Research architecture, execution profiles, options, tracks and comparison plan | [Application architecture and comparison contract](APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) |
| Initial architecture and numerical semantics | [M01 architecture options](M01_ARCHITECTURE_OPTIONS.md), [M02 LIF contract](M02_PROVISIONAL_LIF_CONTRACT.md), [M03 workload contract](M03_WORKLOAD_AND_MEASUREMENT_CONTRACT.md) |
| Engine and residency engineering | [M04 HLS audit](M04_HLS_ENGINE_AUDIT.md), [M05 acceptance](M05_ACCEPTANCE_REVIEW_2026_11_09.md), [M06 acceptance](M06_ACCEPTANCE_REVIEW_2026_11_10.md), [M07 acceptance](M07_ACCEPTANCE_REVIEW_2026_11_10.md) |
| Physical foundations | [KV260 bitstream methods](M08_KV260_SUCCESSFUL_BITSTREAM_METHODS_2026_11_20.md), [host-paged acceptance](M08_4_FIRST_OWNER_PAGED_NEURAL_PHYSICAL_2026_11_20.md), [original Test4 DDR acceptance](M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) |
| Fault diagnoses and repairs | [Troubleshooting index](../history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md#troubleshooting-and-lessons-learned) |
| Earlier experiment controls | [Original six-cell signed16 contract](M08_5_MATCHED_EXPERIMENT_CONTRACT.md), [measurement baseline](M08_5_MEASUREMENT_BASELINE_2026_12_02.md) (historical status superseded by current roadmap) |

## Relocated files

Short files headed “Relocated development record” are transitional **legacy link pointers**, not additional technical records. Canonical full documents live in the new directory. Keep these pointers until inbound old links and local tools have been verified; do not use them as machine-readable artifacts or pinned content. Original Git revisions and operator evidence remain unchanged. The [migration map and review notes](../history_and_handoff/README.md#migration-map) document all moves.
