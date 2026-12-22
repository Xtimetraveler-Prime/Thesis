# Phase 3D.1 — retained fault bridge and ordered invalidation study

2026-12-15 | parent `75785000d45a7837cf682129bcda1cae693c317c`. Phase 3C accepted for standalone RTL scope: owner transcript marker 44 fault cases, invisible_pulse=1, finish at 2070000 ps. Exact [PR M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49578860637/job/152664377217) real RTL PASS, 1300/1303 M08 and 2186/2189 full discovery (three skips each), inherited M07 40 PASS. 16/17 returned workflows PASS; [M06 push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49578845549/job/152664324437) failed apt update Microsoft Ubuntu resolute repo HTTP403, corresponding PR PASS. No repeat of accepted native/physical runs.

[Bridge](../rtl/m08/m08_phase3_fault_bridge.v) retains a source-clock sampled fault or planned invalidation in one-way state; two-flop level synchronizers transfer that state and return acknowledgement only after the unchanged [Phase 3C consumer](../rtl/m08/m08_phase3_local_interlock.v) has latched its fault. A source-side mutation permission is conditional on explicit intent and returned acknowledgement, not merely on request or timeout. Permission is not connected to actual writers; no global drain claim. One-bit challenge/echo round trip prevents qualification until source clock responds, detects absent/stopped source using destination clock and sticky cycle timeout. Watchdog detects absence of progress only within its assumed timeout; it does not prove clock rate, distinguish delay from loss, or detect its own destination clock loss. All crossings single-bit registered levels (except combinational AND of registered destination ack predicates); ASYNC_REG attributes do not replace native CDC/MTBF/placement checks. Both retention resets must be part of same genuine cold attempt, with synchronized release per domain. Independent reset, reconfiguration, source event shorter than source sampling, and destination clock loss are outside demonstrated guarantees. Source operational reset is sampled as invalidation, not a clear. TIMEOUT_CYCLES positive, default32; synthetic clock ratios only, no actual time bound established.

[Bench](../rtl/m08/tb_m08_phase3_fault_bridge.sv) combines the real unchanged interlock with the bridge. Eight scenarios per clock ratio: healthy repeated challenge and result lifecycle; retained source pulse; planned invalidation/ack and debt retirement; sampled operational reset; absent source at startup; stopped source after qualification and restart; explicit propagation-window grant counterexample; sub-source-cycle invisible pulse. Three clock ratios (half-periods 7/5,5/7,11/3 ns) in [test](../tests/test_m08_application_control_phase3_fault_bridge.py). The propagation window shows why spontaneous faults cannot be considered atomic across domains; planned writers must wait for acknowledgement before mutation, not just emit a notice. Even then memory already in flight is not revoked retroactively. This is not an integrated AXI controller, actual PMU producer, clock/reset qualification or physical proof. No accepted protections or 96 exchanges removed. New test/CI not yet observed. Next Phase 3D.2: evaluate reset/clock/producer coverage and exchange-reduction eligibility against these counterexamples; if no proof, retain 96 and advance Option B rather than pursue speculative optimization.

## Local verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_control_phase3*.py' -v
SIM="$(mktemp -d)"
for PAIR in '7 5' '5 7' '11 3'; do
    read -r S D <<< "$PAIR"
    iverilog -g2012 -s tb_m08_phase3_fault_bridge \
      -Ptb_m08_phase3_fault_bridge.SRC_HALF="$S" \
      -Ptb_m08_phase3_fault_bridge.DST_HALF="$D" \
      -o "$SIM/bridge_$S-$D" rtl/m08/m08_phase3_fault_bridge.v \
      rtl/m08/m08_phase3_local_interlock.v rtl/m08/tb_m08_phase3_fault_bridge.sv && \
    vvp "$SIM/bridge_$S-$D" || break
done
```

Expected 13 tests OK, no focused skips; three markers M08_PHASE3_FAULT_BRIDGE_PASS cases=8 cdc_gap=1 invisible_source_pulse=1. Counterexamples intentional. No board or native vendor operation. Preserve thirteen guards.
