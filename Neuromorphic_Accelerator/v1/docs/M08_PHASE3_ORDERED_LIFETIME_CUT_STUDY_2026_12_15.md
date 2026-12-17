# Phase 3A — source visibility and ordered lifetime-cut study

2026-12-15 | integrated Option A baseline `6a568bfe7adb4cc32829824b617c34daa059979a`. Phase 3 is source-only before M08.6. No firmware/RTL/kernel changes, no deployment, no physical permission.

Read actual PMU adapter and repair source, lifetime header, EL3 provider and custom service, PS route table, PL secure authority and static kernel owner. The adapter samples config, EM, overtemperature and common readiness plus GGS/OCM final-record words on LIVE. Delivered event hooks invalidate before vendor dispatch, unknown IPI after payload read; neither covers unseen, delayed or read-failure events. Existing authority observes PL-local operational reset, source/downstream faults and cuts, generation and publication; it cannot prove PMU policy, external PS writer exclusion, kernel DMA allocation or asynchronous clock-loss continuity. The EL3 owner callback explicitly trusts the static kernel; barriers are actual ordering actions, not cacheable values. Route register readbacks are not locks. Preserve exact 48 bracketing actions and 96 exchanges.

[Source study](../scripts/m08_application_control_phase3.py) pins ten actual source blobs and emits 43 logical PMU fields plus 48 action rows, with candidate writer, reset scope, source domain, current partial/not-established visibility and missing proof. All rows retain their observations. 43 fields are not 43 bus reads. Candidate writers are proof obligations, not an exhaustive native writer inventory. The model separates fault producer counters from consumer observations. A modeled cut denies stale epoch, invalid producer or absent source, fault counter mismatch, retained fault, reset/clock invalidity, stale request sequence, missing ordered cut, bounds/token/deadline/protocol or premature result. Failure is sticky; no requalification or retroactive undo of publication.

Differential 43 fields × 47 previously omitted logical slots: baseline detects 2021 by construction; conditional ordered delivered and pending/lost events should each deny 2021 when the source has actually counted the loss. Critically, 2021 invisible transient histories admit exactly like healthy history; this is a counterexample to replacing LIVE with PL-only authority, not a hazard rate. Atomic cut and source coverage are unproved assumptions. No real producer transport, clock-domain bridge, latching, DMA or result gating is deployed. Six focused tests cover inventory, conditional differential, all four producer fault paths, epoch/order/admission, publication and first-fault retention. New CI pending; expected counts not claimed as observed. Next: locate actual retained PMU vendor source capture and exact external writer/reset paths, decide which PL-local signals can be retained under independent clock/reset and which PS/PMU observations must stay; prototype a separate synthesizable interlock only with explicit producer ordering and CDC assumptions. Never weaken accepted Option A.

## Local verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git switch main
git pull --ff-only origin main
git switch --track origin/agent/neuromorphic-accelerator-v1-phase3-lifetime
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase3.py' -v
python3 scripts/m08_application_control_phase3.py
```

Expected six tests OK, M08_PHASE3A_STUDY_ONLY_KEEP_96, four conditional counts of 2021 and zero authorized removals. Exact-head CI and local verification pending. Do not run physical experiments or rebuild accepted originals.
