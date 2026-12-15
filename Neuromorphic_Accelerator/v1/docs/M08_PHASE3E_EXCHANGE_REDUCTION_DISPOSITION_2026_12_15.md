# Phase 3D.2/E — exchange reduction disposition

2026-12-15 | parent `03551590b9f909d7322e165733be28f1a97ac883`. Owner reported all three Phase 3D.1 Icarus runs PASS (7/5 finish 4670000 ps, 5/7 5922000 ps, 11/3 3546000 ps), 24 scenario executions including expected CDC-gap and invisible-source-pulse counterexamples. Exact PR CI was still running at inspection; job log not yet available. No rerun of accepted physical/native work.

## Decision and scope

The Phase 3B source audit and Phase 3C/D.1 experiments identify a conditional retained fault bridge, not an equivalent lifetime witness. Source-side synchronous capture can miss a transient, CDC exposes a propagation window, watchdog depends on destination clock and common cold-reset continuity, planned mutation permission requires actual participating writers, and abstract transaction debt is not AXI drain. Native CDC/MTBF/timing/reset and complete PMU/PS/kernel producers are unproved. No actual producer binding, no barriers removed, no generic allocation release. Retain all 96 exchanges, all 48 actions and existing owner, ABI and publication checks. Do not treat the sampled baseline as continuous protection either.

[Actual provider](../firmware/tfa2025_2/m08_application_provider.h): nps_owner, nps_read and nps_barrier each perform two lifetime calls; ARMED LIVE calls owner, health and status, totaling 48 actions and 96 logical slots. [Eligibility audit](../scripts/m08_application_control_phase3_eligibility.py) pins unchanged source and maps both sides of every action; enumerates 43 predicates × 96 possible individual omitted slots = 4128 hypothetical single-sample counterexamples. This extends Phase 2C's 47 omitted post-action slots to all 96 independent omissions, not a measurement of physical event incidence.

[New C test](../tests/m08_application_control_phase3_eligibility_test.c) includes actual unchanged provider fixture and PMU lifetime protocol. Two admitted geometries 32/1000 hidden, lanes8 trace0; normal CLAIM/ARM sequence297; healthy LIVE observes publication. For each of 96 logical slots per track, inject aggregate readiness loss only at that sample. Baseline must deny, latch terminal state, preserve publication=false, complete exactly floor(slot/2) actions and deny further LIVE/ARM. Paired counterfactual uses a TEST CALLBACK returning success for exactly the omitted lifetime exchange; all other samples and provider actions unchanged, remaining 95 actual PMU protocol exchanges and sequence392, published=true. The omitted slot loss is synthetic; no claim of native timing or exhaustive physical faults. Expected 192 detections, 192 counterfactual misses, 2 healthy. No production code changed. The new C and source tests and exact CI remain pending.

Recommend closing Phase 3 as a qualified negative optimization result after focused/CI verification. Phase 3F native/physical experiment not justified for the unbound prototype; no reduced protection to measure. Proceed to M08.6.1 axon-indexed weights, compact format, proven signed widths and memory hierarchy for both tracks, retaining 96 exchanges per LIVE. Option B may reduce number of host-visible operations, but no speedup estimate without matched measured evidence. Keep current branch/PR until owner explicitly directs another transition; no merge. Preserve thirteen consumed guards and frozen TRAIN/TEST boundary.

## Verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase3*.py' -v
python3 scripts/m08_application_control_phase3_eligibility.py > /tmp/m08_phase3_eligibility.json
python3 -c 'import json; r=json.load(open("/tmp/m08_phase3_eligibility.json")); print(r["status"],r["logical_single_omission"],r["removed_observations_authorized"])'
```

Expected 15 focused tests OK, C marker M08_PHASE3_SINGLE_OMISSION_C_PASS healthy=2 detected=192 missed=192 slots=96 tracks=2; report baseline_denies=4128, single_omission_admits=4128, removed=0. No native work or hardware connection. Stop on refusal or test failure.
