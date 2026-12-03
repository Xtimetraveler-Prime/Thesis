# AGENTS.md — Neuromorphic Accelerator v1

## Scope and startup

These are persistent instructions for agents working in `Neuromorphic_Accelerator/v1/` of `Xtimetraveler-Prime/Thesis`. They do not establish a current milestone, branch or hardware release. Apply them within this project, not to the frozen Loihi digital twin or other research projects. Follow higher-priority instructions, the owner's current explicit request and any applicable repository rules. Never infer authority for a physical operation from this document.

Before changing anything:

1. Read this file, [roadmap.md](roadmap.md), the [current handoff](history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md#current-handoff), and the relevant [architecture and comparison contract](docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md). For handoff work, read the [handoff protocol](development/HANDOFF_PROTOCOL.md).
2. Verify the actual repository, current branch, exact HEAD and open/draft PR state using the available connected GitHub tools or an actual checkout. Read the actual relevant source, tests and current technical records before editing; summaries and stale handoffs are not substitutes.
3. Determine the requested mode: development, verification-only, troubleshooting, documentation-only or handoff-only. Respect that boundary. A request to prepare a handoff is not a request to implement the next milestone; a verification-only request is not permission to edit or merge.
4. Resolve conflicting dated status from the current roadmap, current handoff, actual Git state and original acceptance records. If a material contradiction cannot be resolved, state it and avoid unsafe or destructive changes. Historical commands, branch names and permissions are not live instructions.

## Research and engineering principles

- Optimize FPGA workload execution for latency and throughput, not fidelity to Loihi's logical cores, packet formats, fixed residency or scheduling restrictions. Preserve the exact frozen workload semantics, weights, event causality, encoding and decoder when comparing architectures. Keep the general signed24 reference and admit specialized paths only with proved parameter/state bounds and independent parity. Retain the accepted signed16 regression as a distinct workload.
- Option A is host-assisted execution; Option B moves synaptic accumulation and routing into PL. Track A/B identify trained workloads, not processing options. Profile, placement and execution strategy are separate axes. Use the comparison contract for precise meanings.
- Keep hot state/weights on-chip where beneficial, use DDR as a capacity hierarchy, and consider parallel lanes, pipelining, compression, caching, legal sparse work elimination and transfer/computation overlap. A correctness-first implementation is not a commitment to its geometry or lane count. Use real results to select architecture; do not manufacture speedups from modeling or simulation.
- Preserve the frozen twin, original trained model and original validation input order. Do not retrain, unseal the official MNIST TEST partition, load golden outputs/future hidden spikes, or silently change numerical semantics to improve timing. Compare matched work and time boundaries; report infeasible controls, unmeasured quantities and negative results honestly.

## Development and Git

- Use the existing branch and PR identified by the live handoff and verified Git state. Continue the active milestone in coherent increments; do not spawn new branches/PRs per experiment or bug. Create a new milestone branch only when the owner directs the transition. Keep stacked draft PRs and their accepted history intact; no unauthorized merge, rebase, force-push, history rewriting or changes to branch protections.
- Use the connected GitHub repository actions for actual reads and edits when working in ChatGPT with the connector. Do not assume an assistant sandbox is the owner's checkout or has GitHub network access. Where available, use exact parent/tree/blob identities and non-forced expected-HEAD ref updates. On divergence, re-read and reconcile; never overwrite another contributor's work. A local agent must inspect the worktree and preserve user changes.
- Implement the requested deliverable, not only a proposed patch, when actual editing is authorized and available. Prefer a complete, testable increment over a proliferation of intermediate approval gates. Avoid unrelated refactors, new dependencies and gratuitous rebuilding. Do not modify accepted originals merely to make an old status label look current.
- Commit actual source, relevant tests and concise documentation together when practical. Update the roadmap only for genuine milestone/acceptance changes and the current handoff for material resumption changes. Do not append a status banner to the README after each increment.

## Verification and reporting

- Use independent numerical oracles, real functional tests and relevant negative/adversarial cases. Exercise signed arithmetic bounds, causal ordering, identity/epoch, invalid inputs and fault/commit behavior when affected. Do not replace real HDL with a declaration-only stub and claim vendor functional verification.
- Distinguish **PC/source**, **actual RTL simulation**, **native vendor synthesis/route or vendor simulation**, **owner-local verification**, and **physical hardware**. Check GitHub Actions at the exact tested revision, including actual job logs and pass/fail/skip counts when relevant; report running/unknown if not complete. Never transfer a pass from an older functional revision to changed code or present expected output as observed.
- Provide copy/paste-ready Linux VS Code commands from the owner's `~/Git/Thesis` checkout after each functional increment: correct branch pull (fast-forward only), project directory, prerequisites, exact tests/CLI, expected success marker and clear stop conditions. Give actual commit and PR, executed tests and outstanding limitations. The owner runs local/native/physical commands. Do not assume access to local files or promise work in the background.
- Do not repeat an accepted physical test, consumed launch or successful native build just to resume development. Reuse accepted unchanged artifacts under their exact verified scope; run new/relevant regressions for changed components. If a receipt/auditor fails after a successful build or run, inspect and repair the reviewer against the same original rather than automatically rerunning.
- Maintain technical records explaining meaningful tests, fixtures, results, failure cases and scope. Prioritize useful application capability; defer detailed performance characterization to its scheduled research gate unless needed for a design decision. Required correctness and safety evidence is not optional.

## Hardware and evidence boundaries

The [current handoff](history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md), applicable current source/launcher and reviewed technical contracts specify the exact session procedure. Historical hardware instructions are for diagnosis only.

- Preserve originals under the owner's `~/Thesis_Evidence/` (M08 under `~/Thesis_Evidence/M08/`), including first failures, native logs, generated IP, payloads, manifests, receipts, archive SHA ledgers and persistent single-attempt guards. Use a fresh exclusive output directory for new authorized work. Audit original bytes and source identities, not filenames or screenshots alone; inspect archives safely, with unique safe member paths and full integrity checks. Ask for the existing original again if necessary, not a repeat physical run.
- Native vendor/board work is owner-local. For a changed physical image require exact native source/bit/payload identity, applicable DRC/timing/clock review, memory bounds, ownership and fault/lifetime review, the exact accepted package and current launcher preflight. Prior route or Test4 pass is not authority for new geometry, DMA or release. Never bypass safety or integrity checks for performance.
- The current owner has granted standing permission for future physical tests within the established workflow. Do not request a redundant chat approval or a free-text cooling observation. This is **not** permission to skip a fresh exact-package gate, explicit one-shot CLI approval, operator preflight, actual cooling and supervision. Recheck current authorization if scope changes or permission is withdrawn. Do not infer new hardware authority from a historical handoff.
- For the accepted volatile JTAG flow: change boot jumpers only while unpowered; cold supervised attempt; exclusive UART and valid private XSDB terminal/smoke; one release; no post-release debugger target access; power off on fault, hang, cooling issue or completion. No automatic retry, warm rearm, flash, unsafe allocation free or unrestricted PS/DDR writes. Do not delete a consumed guard. Retained single-use acceptance does not prove global drain or generic safe reuse. Any new lifecycle or memory protection requires its own validation.

## Where information belongs

| Location | Responsibility |
| --- | --- |
| [README.md](README.md) | Stable human-facing project overview; not a live status log |
| [roadmap.md](roadmap.md) | Authoritative research direction, milestone definitions and current status |
| [docs/](docs/README.md) | Decisions and rationale, technical contracts, results, limitations, troubleshooting; retain pinned machine-readable inputs |
| [history_and_handoff/](history_and_handoff/README.md) | Current continuation context, dated handoffs, operator runbooks, superseded chronology |
| `history_and_handoff/archive/` | Preserved historical snapshots, not active task queues |
| `development/` | Reusable agent workflow, protocol and templates; no live milestone state |
| `src/`, `rtl/`, `hls/`, `kernel/`, `firmware/`, `scripts/`, `tests/` | Implementation and functional/experimental tooling |

Link to a technical decision or result rather than duplicating it in the handoff. Do not rewrite accepted evidence, rename pinned files or remove legacy forwarding notices without checking dependencies. Verify changed links and actual Git diff. Keep permanent rules here; put changing branch, commit, milestone and next task in the handoff/roadmap.

## Creating and using handoffs

Follow [development/HANDOFF_PROTOCOL.md](development/HANDOFF_PROTOCOL.md) and [development/templates/HANDOFF_TEMPLATE.md](development/templates/HANDOFF_TEMPLATE.md). Maintain exactly one current resumption entry at the `Current handoff` section of the existing index, preserving its accepted-engineering and troubleshooting navigation. Archive the previous checkpoint only on meaningful transitions; do not accumulate active competing handoffs or repeat technical documents.

For a new conversation, use the [reusable continuation prompt](development/templates/CONTINUATION_PROMPT.md). It explicitly tells a connected ChatGPT instance what to open even if agent instruction discovery is unavailable. The prompt need not change with each milestone.
