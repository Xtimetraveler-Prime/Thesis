# M08.5.3 — NPC1 protected HPM application control (source candidate)

Owner reports previous resident scheduler and NAP1 bulk local replay PASS.
Bulk functional revision 0f44cade53315a9177469e69616d9d3b8b8c1482 had 18/18 CI
success. Raw owner logs not independently inspected. No physical replay.

## Composition and scope

New m08_application_hpm_control copies the transaction-retaining full HPM
demultiplexer structure from the existing signed16 HPM top, replacing only
the application endpoint. It instantiates unchanged secure authority,
normal control bridge, source/HP observers, NAP1 bulk engine and scheduler.
Secure qualification/ARM is the only source of the one-shot generation 1.
Normal master/PROT/full address/shape/lane strobe filters remain mandatory;
normal commands cannot set address, generation, lease, ARM, or reset.
Static pool base and exact NAP1 geometry are elaboration parameters;
application and master enables default off. No physical mask or base is
configured by default. Static base is not proof of Linux allocation or
physical memory isolation. The old Test4 provider does not authorize this
new image. Need a distinct provider/image/route/ownership audit, cache
barriers, actual HP cut and verified startup/reset before deployment.
No release/free/rearm claim; operational reset and STOP retain bus debt.
Two observed cuts are necessary, never proof of global empty interconnect.

## NPC1 CSR ABI

Full HPM 0xa4000000 window through existing normal bridge, aligned 32-bit
single access only. Secure window remains 0xa4001000, unchanged authority
protocol. ABI magic NPC1 is distinct from signed16. Status is read-only
and sampled at AR acceptance, response retained. Host must serialize all
operations and treat any unexpected response/fault as terminal; no retries.

| Offset | Access | Meaning |
| --- | --- | --- |
| 0x00 | R | 0x3143504e NPC1 |
| 0x04 | R | 0x00010000 version |
| 0x08 | R | hidden[31:16], lanes[15:8], trace[0] |
| 0x0c | R | exact NAP1 window bytes |
| 0x10 | R | ready[0], result_valid[1], fault[2], stop[3], frame_staged[4] |
| 0x14/18/1c | R | generation/frame/completed tick; zero when invalid |
| 0x20 | W | nonzero frame ID, staged once while ready |
| 0x24 | W | atomic launch: 0 admission, 0x100 OR tick (0..25) execution |
| 0x28 | W | STOP 0x53544f50, terminal |
| 0x30/34/38 | R | successful read/write burst and AXI byte counts |

Frame staging and launch consume the staged frame exactly once. Invalid
accepted normal commands quarantine (including a stage while busy);
unauthorized transactions never reach the endpoint. A failed command
response after loss of authority does not prove no side effects; no retry.
Result pages are usable only with matching token and exclusive serialized
host ownership; on fault partial DDR bytes are not consumable.

## Verification

Real Icarus testbench derives from NAP1 synthetic DDR fixture but drives
secure qualification, ARM and all application commands through actual
full HPM AXI. It verifies CSR identity/geometry, response IDs/retention,
token and counters, actual prior spike result bytes, independent frozen
oracle, exact AXI addresses and counts, matching observed cuts (same
synthetic bus in simulation), malformed/unauthorized normal command
paths, pre-arm denial, STOP/revoke/reset with outstanding AR and late
readback fault. Synthetic master IDs and base only, not KV260 values.
Actual CI status to be recorded. No native or physical operation.
Host application runtime, new provider and physical integration remain next.
