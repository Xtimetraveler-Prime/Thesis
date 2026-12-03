# M08.5.2 full-decay execution source candidate

The distinct PC and RTL paths implement the admitted full-decay profile in the
[comparison contract](APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md).
General signed24 and accepted signed16 source/evidence remain unchanged.
No new board run, vendor synthesis or timing measurement.

## Design

The PC path validates actual Params and zero saved current/refractory, then
uses only signed64 input, role threshold and count. Trace voltage is reconstructed
with signed24 saturation and strict greater-than/reset; no prior voltage feeds
evolution. The fresh frame PC implementation retains counts and actual previous
hidden spikes only and checks both dense and CSR input modes.

The parameterized RTL tile validates all eight words of each lane's actual
initial neuron record (fresh zero state/count, full decay, zero bias/reset/
refractory and role-specific 32/8 threshold). Frame ID is nonzero and strictly
increasing until reset, exactly 26 ordered tick commits; invalid or overlapping
commands poison the tile until reset. Valid ticks atomically publish spike
bitmap, five-bit counts and 24-bit trace voltage. Current/refractory are zero
by invariant. The initial record bus is only used at admission; no per-tick
parameter/state fetch, decay multiplication or previous-voltage input exists.
This does not authenticate the external deployment records or establish a
global scheduler/epoch or multi-tile atomic commit; integration must supply
validated model identity, actual prior spikes and a global fault/commit barrier.

Seven parallel lanes per tile, six tiles in the simulation, are a source
candidate, not a selected native geometry. A single lane minimizes arithmetic
replication but needs time-multiplexing; a small parallel tile reduces logical
cycles at increased comparator/wiring cost; a wider tile may encounter routing
and ingress bandwidth limits. Trace registers can be optional in a future
fast mode, while counts/previous spikes must persist. Evaluate actual synthesis,
clock, ingress throughput, partial tiles and banking before choosing physical
geometry. No measured speedup or resource saving follows from RTL shape alone.

## Verification

New test test_m08_application_full_decay.py: scalar signed64 extremes, signed24
saturation, threshold neighbors, previous voltage, count and profile rejection;
three synthetic Track A frames compared against general PC and frozen compact
oracle in both input modes. Actual Icarus test composes six seven-lane tiles,
compares every spike/count/voltage against independent scalar/full-frame
vectors and real unchanged general arithmetic RTL, and constructs readout
currents from actual previous specialized RTL hidden spikes. Fourth frame is a
wide signed64 stress stream, not a trained image. Tests target 104 ticks,
4,368 lane updates and 17 independent negative tile cases. These are expected
counts until exact-head CI is observed. Tile fault containment is local, not a
global multi-tile scheduler. Original trained input and native/physical results
are not established.

Owner local (Linux, real iverilog/vvp on PATH):
```bash
cd ~/Git/Thesis/Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_application_full_decay.py' -v
```
Expected three tests OK and
M08_APPLICATION_FULL_DECAY_TILE_PASS frames=4 ticks=104 lane_updates=4368 negatives=17.
Stop on failure; preserve log. No Vivado or physical commands.
