# M08.5.4 — distinct Track A trace-off source increment (2026-12-10)

Preserve the [accepted full1024 trace-enabled baseline](M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md). No native/physical release, measurement or change to the frozen twin or accepted pinned source chain.

[Source preparer](../scripts/m08_application_track_a_trace_off.py) admits the exact original full1024 workload via the existing four-frame/pool replay and accepted header SHA. It stages the header (only APP_TRACE changes), original native top (only TRACE changes), and accepted scheduled timed owner (only compile-time APP_TRACE assertion changes). Original top Git blob and scheduled owner hash are checked. A distinct manifest hashes staged files and records expected binding geometry, explicitly NOT firmware binding or native package. Do not run existing native/physical launchers on these outputs. New trace-off route, native Linux, bit/XSA, exact BL31/boot binding and package review remain outstanding.

## Actual source and residency audit

- APP_TRACE and C model must match NPC1 geometry 0x00200800 (old 0x00200801). Native top propagates TRACE through HPM, bulk transport and resident scheduler. Secure provider checks geometry/window and package binding; C runtime rejects mismatched geometry. Pool base 0x7fe00000, reservation 1 MiB, working window 4608 B unchanged.
- NAP1 live result kind 0x10103 uses 1 byte per row (spike/count); trace 0x10104 uses 4 including signed24 voltage. C checks generation/frame/tick/group/length, padding, live continuity and fresh state. Trace-off voltage is unobserved. Actual prior hidden spikes still route on PS; scheduler stores two live banks and conditionally writes trace banks. Full decay removes voltage feedback.
- 42 neurons, 8 lanes, six groups (8/8/8/8/8/2); 11 config pages, 12 ingress and six result slots, each 256 B. Per frame 27 commands, 329 read bursts (11+53*6), 162 writes, 125696 AXI bytes. Fixed page size and readback verification mean **no expected AXI byte reduction** solely from trace-off. Meaningful result payload across reset+26 ticks falls from 4536 to 1134 B (3402 B fewer meaningful bytes, same bus traffic). Two live banks declare 576 bits including padded lanes; trace arrays declare 2304 bits, conditionally unused when TRACE=0. Not actual synthesis utilization. State is already resident; DDR ingress/result mailboxes and PS work remain. Defer new page packing/lane geometry until the trace-mode control is validated; no inferred latency gain.
- Preserve raw monotonic service timing, deadline, live secure check, reset, commit, inter-frame cond_resched outside service, retained allocation. No actual firmware or hardware operations.

## Verification

[Focused tests](../tests/test_m08_application_track_a_trace_off.py): exact source transforms, synthetic metadata admission, genuine C runtime + Icarus HPM/AXI/scheduler tests of three synthetic Track A images in each trace mode without capture workspace. Decode actual returned NAP1 pages, compare per-tick counts/spikes and trace-on voltages with independent frozen scalar oracle, check staged currents and identical command bytes/counters; actual opposite-geometry refusal before launch. Five separate synthetic C-boundary corruptions (kind, stale frame/tick, live byte, padding) check quarantine and no reentry. Synthetic fixtures do not establish trained-workload physical parity.

New CI and owner results pending at publication. Assistant has no checkout or Icarus. Owner PC, board off, from v1:

```bash
command -v cc iverilog vvp
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_trace_off.py' -v
```

Expected, not observed at publication: four methods OK, M08_TRACK_A_TRACE_MODES_NATIVE_RTL_PASS and M08_TRACK_A_LIVE_RESULT_REJECTION_PASS. Existing M08 CI discovers this file. Stop on failure; no vendor/board action. The preparer requires an existing extracted full1024 header and workload.json, not a repeat of a consumed run. Next: verify focused source tests, then integrate distinct offline route/native package and binding gates; review genuine native results before any cold physical candidate. M08.5.4 remains active.
