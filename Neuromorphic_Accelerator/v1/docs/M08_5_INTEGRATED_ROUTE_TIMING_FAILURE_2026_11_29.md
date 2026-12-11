# M08.5 — v2 native routing completed, timing failed; recover reports before timing changes (2026-11-29 local)

> **Superseded next-step instructions:** recovery completed and actual timing paths analyzed; see [pipelined snapshot timing refinement and v4 commands](M08_5_PIPELINED_SNAPSHOT_TIMING_REFINEMENT_2026_11_29.md). Do not repeat v2/v3.

## Observed owner result (immutable original)

Original owner run `~/Thesis_Evidence/M08/m08_m085_fixed_integrated_v2_20261129T233036Z_xNY0ZaBK`, code SHA `cdb0bf06dd4fb8e98bf5aa754c2f935f297ccb08`. Uploaded original archive `original_fixed_integrated_v2_route.tar.gz` SHA-256 `58c7ed68aa978a17ca70f0182ae432bcfdcb2a6186e791f9a3f4ee5c7a1e5201`, original ledger SHA `4944fd3f516276315a7698cad0a6c4c6c7cf032fdb732b4c6bedb026446f7411`. Independently inspected safe unique member paths, verified all 29/29 ledger entries and exact file set, compared 17/17 actual archived source/builder/runner Git blob hashes to exact owner revision. No original evidence modified.

V2 fixed-literal wrapper corrected the v1 parameter-readback failure. Actual BD observation: enabled fixed child aperture 0x7fef0000, 100MHz PL0, HPM0 128 → AXI-Lite 32, accelerator AXI4 128 → HP0 128, address maps as proposed, independent symbolic authority. Synthesized and retained actual hierarchy: neural engine 1556 registers, resident bank 304, bounded page engine 6164, observer 446. **Synthesized** system 14339 LUTs / 16034 FFs, accelerator hierarchy 11715 LUTs / 13575 FFs; not routed utilization. BD warned reset symbolic input is asynchronous (BD 41-1348); no physical reset/CDC clearance.

Actual native logs: placement and routing completed; Route 35-16 Router Completed Successfully; route_design completed successfully; route time 3171.17s, impl wait 01:01:54. Last router post-physical-optimization timing estimate WNS -3.819 ns, TNS -12110.706 ns, WHS 0.000 ns, THS 0.000 ns. Timing 38-282 critical warning explicitly says timing requirements not met. Native automatic detailed timing, route status, DRC, methodology, bus skew, clock utilization reports and routed checkpoint were generated in project/impl_1. Original runner excluded project from archive, then failed its own exact STATUS substring guard before copying reports/opening routed design. Actual run STATUS string was not printed, so precise reason for nonmatch is unknown. **Routing succeeded; timing FAILED; final diagnostic receipt incomplete.** Router estimates are not independently collected final STA or internal register slacks. No route status count/DRC signoff yet. Do not repeat v1 or v2 synthesis/route.

The log reports congestion level 5 during routing, and physical optimization of bridge/page_snapshot, fault, fence, work sequencer and admission nets. These indicate candidates to inspect, not exact startpoint/endpoint attribution. Previously accepted OOC +0.450/+0.062 ns was an earlier timing-refined retained engine, not this fixed integrated system; no direct isolated comparison. Do not change neural computation, aperture, fault/STOP fences, or 100 MHz target based on router net names alone. Need final native timing path details first.

## New source adjustment

- `scripts/m08_m085_recover_integrated_v2_reports.py` is a no-Vivado read-only recovery of the exact original owner project. Pins original path basename/revision/ledger and verifies all 29 original hashes, exact source snapshots, file set and native route/timing/exit markers. Copies actual existing native timing, route status, DRC, methodology, clock utilization, bus skew and available ancillary native reports/run log into exclusive fresh receipt, fingerprints routed DCP (not included), verifies source bytes before/after, records native timing summary if recognizable, preserves raw reports even if parser cannot identify table. New report/checkpoint hashes are newly observed; these files were excluded from original uploaded ledger, not retrospectively attested by it. Does not invoke Vivado, reroute, write original, or generate bitstream. No board activity.
- Separate v3 future native builder/runner/reviewer, leaving v1/v2 byte-for-byte unchanged. Records actual wait return code, run STATUS, PROGRESS, and copies native runme.log; requires fresh nonempty routed DCP and actual route-completion marker, then closes project and opens checkpoint for reports instead of treating a STATUS substring as the truth. Collects full timing and DRC/route/CDC reports before hierarchy guard; records same-clock PL0 register-to-register and global setup/hold slacks separately, including negative results, and explicit nonnegative flags. Nonnegative does not mean physical signoff. No timing exceptions, invented authority, bitstream or physical DMA. Source tests use actual Python and Tcl with synthetic project APIs to test the guard only; not native Vivado replay. Native v3 not yet run; no timing optimization is claimed.
- Next timing change will be selected from original actual path endpoints, logic/routing split and timing groups. Recover first, do not spend another hour rerouting unchanged RTL. Preserve accepted CPU-only allocation, prior OOC and all original experiments. M08.5 ACTIVE.

## Exact owner commands — workstation only

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --format='%H%n%s'
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_integrated_route_recovery.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -B scripts/m08_m085_recover_integrated_v2_reports.py
```

Upload the exact `M085_ORIGINAL_V2_RECOVERY_ARCHIVE=...` printed by the new recovery script. No Vivado needed. If the original project has been moved/deleted, report the error; do not rerun or synthesize without review. If a report is missing, send actual files remaining, not invented or edited outputs. Future v3 builder `bash scripts/run_m08_m085_fixed_integrated_v3_pc.sh` exists, **do not run now**; wait for original path diagnosis and actual timing refinement. Physical release still requires protected HPM0 control, retained kernel ownership, actual HP0/AFI route, final integrated native signoff and bounded pattern test. No programming/reboot/DT edits/physical FPGA DMA/merge.
