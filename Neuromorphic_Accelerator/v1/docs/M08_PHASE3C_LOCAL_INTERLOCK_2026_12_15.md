# Phase 3C — bounded local retained interlock prototype

2026-12-15 | parent `6742f64321e9a30ce218b38515a4f1011d4685bf`. Phase 3B accepted independently, Phase 3C standalone source/RTL study only. All 96 LIVE exchanges retained.

## Actual Phase 3B evidence

Owner native original 28,843,386 B SHA d701751716fd4a2b0a55e3b52069f613534d3fddbf1269eda8b89ba23cc6113a; report 836782 B SHA 40ba4fa3a0b9e2a48c190c4785191b404c45e3f649474e18711ddf53cd614f3e. Independently verified unique safe members and all 27/71/35/159 ledger entries of original, nested optimized/Test3 originals and source capture respectively. Reconstructed all 155 sources for each of three variants, all 465 manifest entries exact, exact two source deltas. Independent regex replay exact 4439 common rows, 59 Track B/92 exact-read/97 Track A variant rows and all 21 mixed IRQ pairs (1 earlier, 20 later). Exact PR M08 [job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49576816355/job/152657015456) 5/5 new tests pass, 1299/1302 M08, 2185/2188 full discovery (3 skipped each), M07 40. Other 16 returned workflows PASS; push M08 is not triggered by Phase 3 branch filter, PR is authoritative for this source check.

Actual captured pm_config.c:717–722 sets loaded before PmNodeInit then clears on failure; pm_core.c:1645 reviewed config call; xpfw_mod_em.c:144 readiness assignment; xpfw_mod_overtemp.c:51–65 three live AMS reads and initialization writers; xpfw_mod_common.c:135–142 GGS5 completion/task removal/readiness; xpfw_interrupts.c:221–243,265–286 one snapshot, IPI0 before later callbacks; xpfw_core.c:247–256 payload read failure exits before observer; xpfw_ipi_manager.c:140–147 replaces failure status with response-write status. These are actual source findings, not proof of all native/external writers or fault relevance. No recapture, native build or hardware replay.

## Bounded prototype

[RTL](../rtl/m08/m08_phase3_local_interlock.v) is standalone, not instantiated in any accepted top. One synchronous retention clock; cold reset only for test initialization, not a warm recovery mechanism. Admission requires existing authority, clean cut, operational reset deasserted, deadline and nonzero epoch; one attempt. New transaction admission, publication and result are guarded by matching epoch, monotonic nonwrapping sequence, bounds/token, local source/downstream faults, authority/reset/deadline loss, protocol shape and publication validity. Same-edge unsafe input denies new grants and retains first-cause bitset; restoration or another qualify never reopens. One abstract outstanding transaction, completion only exact epoch/sequence and exclusive request, even after fault; failed response retires matching debt but latches failure. Publication forbidden with outstanding debt, result forbidden before publication, no reuse after result. Published history cannot be undone. No raw AXI VALID gating, no real DMA completion guarantee or drain proof; the request inputs are synthetic single-cycle local events, not connected to secure CSR or a new external trust source. A real clock loss or between-edge pulse can escape the sampled model; the test deliberately documents this counterexample. No asynchronous crossing implemented. Retain actual barriers and external observations. This conservative single-publication prototype intentionally does not model full1024 repeated frames or general AXI concurrency.

[Real SV bench](../rtl/m08/tb_m08_phase3_local_interlock.sv) exercises healthy transaction sequence, 27 invalidations at three operation boundaries, five in-flight faults, wrong/bad/ambiguous completion, early publication/result, invalid qualification and simultaneous first cause, plus between-edge pulse counterexample. [Python harness](../tests/test_m08_application_control_phase3_interlock.py) compiles actual RTL with Icarus; expected 44 fault cases. No Icarus installed in assistant runtime, so simulation not yet observed; new exact PR CI/local verification required. Next Phase 3D: qualify the sampled local assumptions and separately evaluate CDC/clock/reset producer delivery; no removals or physical authority from this prototype.

## Owner-local verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog vvp
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase3*.py' -v
SIM="$(mktemp -d)"
iverilog -g2012 -s tb_m08_phase3_local_interlock -o "$SIM/interlock" rtl/m08/m08_phase3_local_interlock.v rtl/m08/tb_m08_phase3_local_interlock.sv
vvp "$SIM/interlock"
```

Expected 12 tests with no skips, M08_PHASE3_LOCAL_INTERLOCK_PASS fault_cases=44 invisible_pulse=1. Stop on test failure; no board connection, native vendor work, or previous evidence replay. Preserve thirteen guards.
