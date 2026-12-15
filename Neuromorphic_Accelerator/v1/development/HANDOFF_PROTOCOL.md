# Handoff protocol

**Purpose:** transfer the actual state of Neuromorphic Accelerator v1 to a new development session without losing work, reopening completed gates, or turning human-facing documentation into an agent log. This is a reusable procedure, not the current task queue. Persistent development rules are in [AGENTS.md](../AGENTS.md); the [roadmap](../roadmap.md) defines current research status.

## 1. Choose the session mode and establish provenance

When the owner requests a handoff, checkpoint or new-chat prompt, do handoff preparation only unless the owner also explicitly requests implementation. For ordinary development, keep the current checkpoint accurate after material progress; do not generate a new historical handoff for every reply.

Inspect actual repository state before writing:

- Repository, scoped project directory, current branch, exact HEAD, draft/open PR and any stacked dependencies.
- The last functional revision and the precise revision associated with each CI, owner-local, native or physical result; distinguish later documentation-only commits. Record dirty/uncommitted work if observable; never discard it or assume the owner's worktree is clean.
- [Current roadmap](../roadmap.md), [current handoff](../history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md#current-handoff), [comparison contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), changed source/tests and relevant original acceptance or failure records.
- Latest owner report and exact uploaded artifacts where relevant. If an archive cannot be inspected, say so. Distinguish user-reported local PASS from independent evidence review.

Use live connected GitHub actions or an actual checkout, not memory alone. Record disagreements, pending jobs and inaccessible local files explicitly. Never treat the date of a historical handoff as proof that its instructions are current.

## 2. Classify and record information once

Before updating the handoff, place durable information in its correct home:

| Information | Action |
| --- | --- |
| Changed goal, milestone or acceptance boundary | Update the relevant roadmap row and current-gate paragraph; do not add a separate milestone for every bug |
| Architecture change, rationale, mathematical contract, measured result, unique troubleshooting fix | Write or update the focused technical record under [docs/](../docs/README.md); link to actual source/evidence and scope |
| Accepted/failed original owner artifacts | Keep untouched; link to the review and original path/hash as needed |
| Current development position, pending test, next concrete action, exact branch/commit/commands | Update the current handoff |
| Reusable process, instruction or template | Update the appropriate file in `development/` or AGENTS.md only when the process itself changes |
| Superseded task queue or substantial earlier checkpoint | Preserve in `history_and_handoff/archive/` if it has unique continuation context; Git history already preserves routine edits |

Do not duplicate large logs, complete architecture contracts, prior native manifests or raw evidence in the handoff. Do not append to the README. Link to canonical files, not legacy pointers, and avoid changing older technical acceptance labels or pinned originals to match later human acceptance.

## 3. Write a single current checkpoint

Use the [handoff template](templates/HANDOFF_TEMPLATE.md). Its sections are a checklist and starting structure, not a requirement to inflate the document.

**Canonical entry:** [history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md](../history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md#current-handoff), section `## Current handoff`. Replace the current checkpoint content in place. Preserve the stable heading, accepted engineering foundations, troubleshooting navigation, development workflow references and historical index unless a focused update is needed. Do not create competing current handoff files, prepend endless date banners, or move the checkpoint outside the agreed directory structure.

A usable checkpoint contains the exact inspected revision, actual active milestone, mode, what changed, bounded acceptance state, pending work, relevant files, practical commands, and one next implementable objective with success criteria. Record the work that should **not** be repeated and why; cite the acceptance record rather than restating all hashes. Include the relevant execution boundary (PC, simulation, native, physical) and explicit stop condition. If the task is blocked, identify the blocker and the smallest safe action that resolves it. If the owner asked only for verification, state that mode and do not direct the next session to implement.

When a previous checkpoint contains unique operational context likely needed later, preserve it in a dated immutable historical snapshot under `history_and_handoff/archive/`, for example `HANDOFF_M08_5_2_2026_12_02_<short-functional-revision>.md`. Mark it historical, include the source revision and link to the current index. Rebase and validate its relative links; preserve exact originals through pinned Git links. No new archive is required for routine edits or mere chat changes; do not copy the whole index for every increment.

## 4. Verification labels and authority

Use precise labels. A source simulation is not physical hardware, and a changed design does not inherit the old bitstream's route, timing or safety acceptance.

| Status | Meaning |
| --- | --- |
| NOT RUN / NOT MEASURED | No such result; not zero or failure |
| PENDING | Job or owner verification still outstanding |
| PASS — scope stated | Actual pass at the stated exact revision, tool and boundary |
| OWNER REPORTED PASS | Owner reported success; do not present as independent review if no original inspected |
| FAIL — scope stated | Actual failure, preserve original evidence and narrow diagnosis |
| ACCEPTED — scope stated | Acceptance recorded at the required review boundary; does not confer generic hardware authority |
| BLOCKED / UNAVAILABLE | Specific missing prerequisite or infeasible control, with reason |

For CI, report actual run IDs/links, revision, conclusions and relevant counts. If source tests are complete but exact trained input/native/physical verification is pending, state each separately. Original evidence can retain pre-review labels after later documented acceptance. Cite the acceptance decision rather than altering the original.

For physical work, follow [AGENTS.md](../AGENTS.md) and current reviewed session-specific controls. Keep standing owner authorization distinct from the exact new-package gate and cold CLI approval. A handoff is not a release receipt and must not authorize automatic retries. Preserve consumed guards, exact pack identities and outstanding ownership/lifetime limitations. Do not ask for an already accepted experiment again solely for context.

## 5. Validate and publish the checkpoint

Before committing:

1. Confirm the roadmap's active milestone, the checkpoint's next action, and the actual Git/PR state agree; if not, resolve or state the discrepancy. Do not advance milestones on an unverified claim.
2. Confirm every required file/path and command actually exists at the target revision; use exact flags from the source. State prerequisites, expected (not observed) output and when to stop. Do not place live owner-local secrets, raw artifacts or unsupported local paths in the repository.
3. Check changed Markdown links and the intended diff. Preserve historical records, prior original evidence, source files unrelated to the requested mode and machine-readable contracts. On a documentation-only handoff, do not initiate a native build or physical run.
4. Commit on the verified active branch with a non-forced update, keeping the draft PR and earlier accepted history. If the head changed during work, reconcile before updating. Check actual new HEAD and CI state after publishing; do not claim a result before it exists.
5. Give the owner the commit, what changed, remaining uncertainties, the single next action and local verification or pull commands appropriate to this increment. If there is a blocker, say what remains unavailable and why.

A checkpoint may record the exact **inspected parent/functional revision** rather than its own eventual commit SHA (a file cannot contain the hash of its own commit). Report the actual resulting handoff/documentation commit in the final response. The next instance must verify current HEAD; later documentation-only commits need not change the recorded functional revision. Never attempt repeated self-hash commits.

## 6. Produce the continuation prompt

Use the [stable continuation prompt](templates/CONTINUATION_PROMPT.md) as written for normal development. It names the repository/project and the exact persistent entry points, not a hard-coded milestone, commit or historical task. The changing state belongs in the canonical checkpoint.

If the owner explicitly wants a restricted new-chat mode (verification-only, troubleshooting-only, documentation-only, or handoff-only), copy the same prompt and replace the final action paragraph with the specific mode and stop condition. State that restriction in the checkpoint; do not change the reusable default prompt to preserve a transient request.

For a handoff request, deliver the prompt ready to copy, the current checkpoint path, the actual commit and a short statement of pending work. Do not start the next functional task unless separately requested.

## 7. Resume in a new session

Read AGENTS.md, roadmap, current checkpoint and relevant technical contracts from the actual branch, then inspect source and CI. Verify any pending result using the existing original, actual logs or exact owner command. Continue the next authorized coherent increment; do not re-ask known information, repeat accepted runs, revive an older task queue, or merge without direction. If the tools cannot read or modify the repository, disclose that limitation and give a grounded next action instead of claiming a phantom commit.

## Basis of this protocol

The current [handoff index](../history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md), [consolidated November 20 handoff](../history_and_handoff/M08_NEXT_CHAT_HANDOFF_CONSOLIDATED_2026_11_20.md), [December 1 first-fault handoff](../history_and_handoff/M08_5_NEXT_CHAT_HANDOFF_TEST3_FIRST_FAULT_2026_12_01.md), [original Test4 acceptance](../docs/M08_5_TEST4_FULL_PHYSICAL_ACCEPTANCE_2026_12_02.md) and [architecture contract](../docs/APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) establish the working method. Older records are historical, not active instructions; this protocol incorporates the later owner-approved single-branch workflow, application-first scope and standing physical permission with retained exact cold-session controls.
