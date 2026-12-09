# M08.5.3 — NAP1 bulk application transfer (source candidate)

The accepted resident scheduler and retained page mover are instantiated
unchanged. New adapter is disabled by default; this is not a secure
PS route, verified DMA allocation, or board release. See the [comparison
contract](APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md) and
[resident scheduler](M08_5_3_RESIDENT_SCHEDULER_2026_12_09.md).
Owner authorized continuing but did not explicitly report the previous
scheduler local test result; it remains unconfirmed.

## Format, memory layout and protocol

NAP1 = 256-byte little-endian page; 8 uint32 header words:
magic 0x3150414e, version/profile/kind (0x00010101 config,
0x00010102 current, 0x00010103 live-only result, 0x00010104 trace result),
lease generation, frame ID, logical tick (result: completed tick count),
group index, fragment index, payload byte count. Remaining bytes must be
zero. Config payload consists of up to seven actual 32-byte fresh neuron
records per fragment; current payload exactly one signed64 per active lane.
Result payload one byte per lane (2 reserved zero bits, spike, five-bit count)
or four bytes in trace mode (live byte + signed24 voltage). Header and padding
are checked before any group command. Scheduler validates actual profile/state,
role, boundary currents, group order and whole-tick commit.

For G=ceil((hidden+10)/lanes), F=ceil(lanes/7), reserve G*F ingress slots
and G result slots. Config slot group*F+fragment, current slot group
(reuses config region only AFTER successful admission), result slot G*F+group.
Unused config slots are never read. No arbitrary caller address. Exact
window is 256*G*(F+1) bytes, fixed aligned 49-bit base, checked 65-bit
end and nonzero generation, immutable once armed. Supported HIDDEN 1..1000,
LANES 1..16; compile-time geometry only. Host writes ingress before command
and must not change it while operation is in flight; results are consumable
only after the matching published generation/frame/tick and until next
command. Actual secure ownership and cache/memory barriers are integration
requirements; a source lease input is not proof of authentic ownership.

One command admits an entire frame or computes an entire tick (27 per
frame). Adapter walks groups and fragments autonomously, then reads the
scheduler's committed bank, writes each result page with real AXI, requires
successful B, and independently re-reads/compares every byte before publishing
the entire external result token. Result writes may be partially visible in
memory on fault; they are never authorized for consumption without the token.
A late transport fault may leave the internal scheduler already advanced;
the adapter quarantines the session rather than retrying. No new commands
after fault/STOP/reset/lease change; retained AXI obligations are not cancelled.
Cold retention reset is NOT an operational recovery procedure.

| Geometry | Config slots reserved | Result slots | Window |
| --- | ---: | ---: | ---: |
| Track A 8 lanes | 12 | 6 | 4,608 B |
| Track A 3 lanes | 14 | 14 | 7,168 B |
| Track B 16 lanes | 192 | 64 | 65,536 B |

The Track B window coincides numerically with historical Test4 size;
it is a distinct layout requiring new reviewed allocation/protection.
Weight storage is host-side in Option A. Live neural state stays resident;
no forced page-in/page-out of neural state. The 256B per group result
transport is deliberately a correctness-first fixed-burst baseline,
not a bandwidth-optimal packed stream: per tick 2G reads and G writes
(including full result readback). Later coalescing, overlap and optional
trace removal can reduce traffic if proved safe. Do not claim measured
DDR bytes or speedup from BFM counts.

## Verification

Python codec and layout bounds tests plus genuine Icarus AXI4 BFM exercising
the existing retained mover and actual resident scheduler. Synthetic Track A
two frames, trace-disabled Track A one frame, synthetic larger Track B one
frame. Host forms readout currents only from actual result bytes after
published prior tick. Independent frozen scalar/compact oracle vectors
are comparison only; no golden output fed to accelerator. Python config
pages feed the real RTL including multi-fragment 16-lane groups and partial
groups. BFM checks address direction/order, 16x128-bit handshakes, counts,
all result bytes and tags. Negative tests cover default deny, bad lease,
header/fragment/padding/profile/role, stale command, B/R response, late
readback corruption, overlap, owner loss, timeout, STOP and operational reset
with retained outstanding channels. Actual CI status to be recorded.

Local from v1:
```bash
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_application_bulk_transport.py' -v
```
Expected five tests, no skip. No native/physical work. Original trained
model, host Linux command path, protected HPM/HP transport binding, actual
DMA ownership, native RAM mapping and timing remain unverified.
