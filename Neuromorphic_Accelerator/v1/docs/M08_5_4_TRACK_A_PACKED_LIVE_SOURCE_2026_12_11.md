# M08.5.4 — packed-live result transport (source candidate, 2026-12-11)

Accepted physical trace-off control: [physical review](M08_5_4_TRACK_A_TRACE_OFF_PHYSICAL_ACCEPTANCE_2026_12_11.md). Trace removal reduced resources, not measured latency. Do not rerun either accepted physical control.

## Where the traffic is

The scheduler already keeps live state in two on-chip banks. It validates records at each fresh frame, computes six groups of 8/8/8/8/8/2 neurons each tick, and atomically publishes a complete snapshot. The bulk transport reads 11 config pages and 156 current pages per frame; for each of 27 commands it separately writes and verifies six 256-byte result pages. A trace-off live result has 42 total meaningful row bytes per command. The page mover still transfers full 256-byte pages. Keep exact readback verification; do not equate AXI bytes with external DRAM controller traffic, DDR utilization, or elapsed latency.

| Per-frame device-side counts | Accepted trace-off | Packed-live target |
| --- | ---: | ---: |
| Commands | 27 | 27 |
| Configuration reads | 11 | 11 |
| Current reads | 156 | 156 |
| Result writes | 162 | 27 |
| Result verification reads | 162 | 27 |
| Total reads | 329 | 194 |
| Total writes | 162 | 27 |
| Completed AXI bytes | 125696 | 56576 |

Projected reduction 69120 bytes/frame (54.9898%); 128712704 -> 57933824 bytes/full1024. Result write/readback traffic 82944 -> 13824 bytes/frame (83.3333% reduction); host result-page reads 162 -> 27. No physical speedup predicted. Same 8 lanes, same 27 commands, same 4608-byte window (unused result slots retained intentionally), same 1 MiB protected reservation. This is a source-only specialized Track A trace=0 profile; Track B is not admitted.

## Candidate implementation

[scripts/m08_application_track_a_packed_live.py](../scripts/m08_application_track_a_packed_live.py) stages four derived files against exact Git blobs; accepted RTL/C files remain immutable for replay. Native top trace=0; dedicated normal ABI 0x10001 (secure ABI unchanged; later exact binding must pin bit/kernel). Bulk transport still verifies all scheduler group epoch/tick/lane tags, assembles all 42 bytes in a private on-chip 256-byte buffer, writes only slot 12 and compares entire returned page before publishing. Result kind 0x10105, group sentinel 0xffffffff, fragment 0, payload length 42; header generation/frame/tick retained, 182 padding bytes zero. C runtime reads once, validates entire page, existing continuity, drain/first tick, per-row and token/counter guards before commit; only exact 32/8/trace0 admitted. No physical path, no changes to authority, scheduler, AXI engine, MMIO ownership, readback or barriers. Native route/kernel integration later after source parity.

Host owner still calls secure APP_LIVE at least at publish, both command writes and acquire: 108 per-frame command-boundary calls plus final per-frame check, not including initial setup. APP_LIVE invokes EL3/PMU lifetime exchange. These may dominate ~284 ms service but no isolated timing exists; instrument stage/current compute, secure lifetime, command wait, copy/readout and remaining time separately before considering any cadence redesign. Do not weaken security or change timing scope. Further residency candidates: immutable configuration admission once with fresh-state reset proof; pack currents with admitted exact width bounds; use protected on-chip mailbox or autonomous Option B only after measuring. No promised speedup from traffic arithmetic.

[Tests](../tests/test_m08_application_track_a_packed_live.py): compile actual derived C runtime and real native wrapper with existing BFM; two frames with oracle all 42 rows/26 ticks, independent bus transaction totals, old/new normal ABI mismatch both directions, corrupt result fields/padding, actual readback mismatch, default deny. No vendor/hardware evidence. New CI pending when written.

Owner-local, board off:
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v cc iverilog vvp
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_packed_live.py' -v
```
Expected five tests and M08_TRACK_A_PACKED_LIVE_C_RTL_PASS frames=2 bytes_per_frame=56576. No board access or new native build.
