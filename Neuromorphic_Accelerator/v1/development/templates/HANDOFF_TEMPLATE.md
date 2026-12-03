# Current handoff template

Use with the [handoff protocol](../HANDOFF_PROTOCOL.md) and [AGENTS.md](../../AGENTS.md). This file contains placeholders, not live project state. Copy the body below into the current handoff section of [the canonical index](../../history_and_handoff/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md#current-handoff); keep its `## Current handoff` anchor and other index sections. Remove instructional placeholders, omit irrelevant sections or explicitly mark NOT APPLICABLE, and adjust relative links to the destination. Do not copy this template into a competing active handoff.

---

## Current handoff

**As of:** <local date/time and zone if useful>  
**Session mode:** <development / verification-only / troubleshooting / documentation-only / handoff-only; restrictions and stop condition>  
**Repository:** `Xtimetraveler-Prime/Thesis`  
**Project:** `Neuromorphic_Accelerator/v1/`  
**Branch / PR:** <actually verified branch; PR number/link; open/draft state; stacked dependencies if relevant>  
**Inspected HEAD:** <full SHA at inspection; if about to commit a handoff, label it as pre-handoff HEAD>  
**Last functional revision:** <full SHA; distinguish later documentation changes>  
**Current milestone:** <exact roadmap ID and acceptance scope>  
**Next milestone:** <roadmap ID or not yet authorized>

### Objective and completed work

<One concise paragraph: research purpose of this increment and what actual functionality changed. Link technical rationale/result records rather than copying them. List only key source/test paths and real implementation decisions that affect resumption. Distinguish proposed choices from implemented behavior.>

### Verification and acceptance

| Boundary | Revision / run / original reference | Actual status and scope | Outstanding work |
| --- | --- | --- | --- |
| PC / source | <exact revision and tests> | <actual result or NOT RUN> | <relevant pending item> |
| Actual RTL / vendor simulation | <simulator/tool, actual tests, count, skip if any> | <actual result; identify stubs vs real vendor> | <pending or N/A> |
| GitHub Actions | <exact SHA and run/job links> | <actual pass/fail/pending counts> | <pending or N/A> |
| Owner-local | <owner report, exact revision if known> | <reported vs independently inspected> | <pending or N/A> |
| Native build/route | <actual original artifact or record> | <exact accepted scope, timing/DRC if relevant> | <pending or N/A> |
| Physical hardware | <original accepted/failed archive reference> | <actual observed scope; no inherited authority> | <pending or N/A> |
| Application/measurement | <model/population/timing scope> | <parity, measured vs expected, or NOT MEASURED> | <pending or N/A> |

<Keep prior accepted baselines as short links; note any failure, skip, missing original or pre-review labels that could confuse the next session. No fabricated result or timing. Use NOT APPLICABLE for irrelevant boundaries.>

### Outstanding issues and do-not-repeat constraints

- <Known blocker or unresolved decision, supporting evidence, safe next step.>
- <Accepted work not to repeat, original reference and reason; consumed physical attempt/guard where relevant.>
- <Scope limits: no new hardware release, unproven lifecycle, frozen models, no merge, or other current constraints. Refer to AGENTS and exact session contracts; do not recreate permanent rules.>

### Next concrete development task

**Goal:** <one specific implementable objective in the active milestone; if verification-only, one verification objective instead.>  
**Relevant files:** <actual paths to inspect, with source/test/technical reference and why each matters. Keep this small.>  
**Implementation/verification sequence:** <ordered steps; source-first where appropriate; required negative checks; owner-native/physical work only when justified and within the exact gate.>  
**Acceptance / stop condition:** <observable independent parity/test result, explicit unresolved boundary, owner confirmation if required, or stop upon failure. Do not prematurely close a milestone.>

### Owner-local verification

<Copy exact commands from checked source and live branch. Include prerequisites, expected success marker, required evidence only when relevant, and stop-on-failure guidance. Do not request redundant work. For documentation-only changes, only pull/inspect if needed.>

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
# Confirm current branch; do not switch away from uncommitted work.
git branch --show-current
# Replace placeholder with the verified branch, not main or a historical branch.
git pull --ff-only origin <verified-active-branch>
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
# Insert exact targeted offline test commands for this increment.
```

**Expected (not observed):** <actual documented marker/count from the relevant tests or CLI.>  
**If it fails:** <preserve output; stop at the failing boundary; no automatic native/hardware replay.>  
**Original artifact / owner dependency:** <existing local path, hash and reference only if required; mark unavailable/unknown if not checked. No new physical authorization inferred.>

### References for resumption

<Link only to the current roadmap, applicable technical contracts/decision records, relevant tests and accepted or failed originals. Keep stable instructions in AGENTS.md and development/HANDOFF_PROTOCOL.md. Add historical snapshot link only when meaningful.>

---

The new handoff commit SHA is reported after publishing, not embedded as a self-reference. Use the [stable continuation prompt](CONTINUATION_PROMPT.md) in the next chat.
