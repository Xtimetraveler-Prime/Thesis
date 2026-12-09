# M08.5.3 — banked resident state and whole-tick scheduler

Owner reported the M08.5.2 specialized source tests PASS on 2026-12-09.
Previous functional revision 5522cbcc1c718ef4d02488d0f1d98ffaf286a692 and
documentation revision 82216a013cde6a3a3dc63a57dd81eeeb8f2b1c83 both
had 18/18 exact-revision CI successes. No owner raw log or original trained
model result supplied. M08.5.2 source checkpoint complete; M08.5.3 active.
Preserve frozen twin, general LIF/page, specialized tile and accepted Test4.

## Implementation and memory hierarchy

The new m08_application_resident_scheduler uses a shared LANES-wide
specialized arithmetic datapath, not one arithmetic lane per neuron.
Its compile-time geometry supports hidden/output boundary within a group
and a partial final group. Role-specific threshold, signed64 input, exact
saturation and zero saved current/refractory are identical to the verified
full-decay profile; the original standalone tile is unchanged. The
scheduler deliberately re-expresses its small combinational equations
because the existing tile owns fixed local counters and cannot be reused
across groups without a new state interface. Independent tests cover this
new arithmetic composition. General persistent LIF remains a separate
supported reference, not yet integrated into this scheduler.

Two resident logical banks store per-neuron 5-bit count and 1-bit spike.
A tick reads only the current bank, writes all next groups to the scratch
bank and swaps the bank selector on the last successful group. No
per-tick DDR neural-state fetch/save, no prior voltage load, no bulk
memory reset. Optional 24-bit observation banks (TRACE=0 removes writes
and reads; synthesis must confirm elimination). Ingress captures one
LANES x signed64 current group and one old live-state word, then computes
and writes on the following clock. Geometry, actual RAM mapping, port
replication, lane count and frequency are not native-verified.

| Candidate | Groups | Padded live bits (two banks) | Optional trace bits (two banks) | One current ingress buffer |
| --- | ---: | ---: | ---: | ---: |
| Track A, 8 lanes | 6 | 576 | 2304 | 512 bits |
| Track A, 3 lanes | 14 | 504 | 2016 | 192 bits |
| Track B, 16 lanes | 64 | 12288 | 49152 | 1024 bits |

These are logical state capacities, not device utilization or measured
traffic. One group per two command clocks is a source protocol property;
host/AXI/DDR service, clock frequency and actual throughput are unmeasured.
Weights remain host-side for Option A. Later storage/transport should
serve current groups and spike readback, with DDR for capacity/backing as
needed, not compulsory neural-state paging. The accepted signed16 64KiB
pool is not automatically approved for an application transfer layout.

## Synchronous source command protocol

All commands are one-cycle pulses on ready, not AXI valid/ready. A pulse
during pending work poisons the scheduler and cancels that group. BEGIN
(op1) requires idle, nonzero monotonically increasing frame ID, zero tick,
group, lane count and payloads. CONFIG (op2) requires matching frame/tick0,
next group, exact active lane count, complete fresh actual 256-bit neuron
records and zero padding/current payload. Only after all groups are
admitted is a fresh zero-state snapshot published. CURRENT (op3) requires
matching frame/tick/next group/lane count, zero records and padding,
readout sums zero on tick0 and hidden sums zero on drain tick25. It
accepts signed64 currents; source tags and role/geometry checks do not
authenticate host sums or weights. No duplicates/reordering or concurrent
frame commands. Fault sticky until reset, no retry or partial publication.
A read coincident with commit returns the old bank and old tag; next
read sees the new snapshot. Faulted last committed snapshot is readable
for diagnostics, not authorization for more work. Reset invalidates
snapshots and epoch; a new full CONFIG is necessary. This is logical
frame reset, not authority for physical warm reuse. All 26 tick commits
are distinct; no future hidden spike enters readout accumulation.

## Verification

New test_m08_application_resident_scheduler.py runs real Icarus on three
geometries: 42 neurons / 8 lanes trace on, 42 / 3 trace off, 1010 / 16
trace on. Three synthetic MNIST-shaped images and a signed64 stress
frame each; independent frozen scalar oracle, compact Track A oracle
and specialized PC final counts. The testbench forms readout sums ONLY
from actual previously committed RTL readback, and compares every
spike/count and trace (or trace-disabled zero). It verifies old-bank
readback during every group, same-edge commit reads, partial-group
padding, full fresh admission, consecutive frames, invalid ingress,
sticky fault and last-good snapshot retention. Track B is synthetic
geometry, not original trained Track B weights or accuracy.

Owner local from v1, real Icarus required:
```bash
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_application_resident_scheduler.py' -v
```
Three tests expected, no skip. Actual exact functional CI results below.
No new native/physical run, DDR authority, AXI ingress, real memory mapping
or performance measurement. Next connect a bounded versioned application
transport and validate memory ownership/layout before any new native image.

## Observed verification

Functional revision `ea66d6be5e4e1117e11dc33b1f85b2fdae53687e` actual real Icarus 12.0 [push job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48335333461/job/148414695859) and [PR job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48335353652/job/148414771779) logs both confirm all three new tests OK and identical markers:

```text
M08_APPLICATION_RESIDENT_SCHEDULER_PASS hidden=32 lanes=8 trace=1 frames=4 ticks=104 updates=4368 groups=624 negatives=20
M08_APPLICATION_RESIDENT_SCHEDULER_PASS hidden=32 lanes=3 trace=0 frames=4 ticks=104 updates=4368 groups=1456 negatives=18
M08_APPLICATION_RESIDENT_SCHEDULER_PASS hidden=1000 lanes=16 trace=1 frames=4 ticks=104 updates=105040 groups=6656 negatives=20
```

Total 312 ticks, 113,776 updates, 8,736 group commits to scratch, 58 negative cases. Both M08 jobs ran 913 tests (912 passed, one inherited AArch64 cross-assembly skip). 18/18 workflows completed successfully. No new RTL skips. Owner-local pending. Actual trained inputs, AXI/DDR, native timing/resource/physical performance NOT RUN/MEASURED.
