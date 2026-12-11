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
Actual CI results below. No native or physical operation.
Host application runtime, new provider and physical integration remain next.

## Initial failure and correction

Initial revision `72b26351851f431272dc320205b3269e6244ffdc` and follow-up `8e0867a844fb4097aacb0aafbb9f4a6b9775ced4` preserved failed CI: Track A numerical parity marker and Track B positive/default-disabled tests passed, but Track A negative suite expected DECERR for STOP and saw OKAY (B response at 0xa4000028). See [first push failure](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48344181673/job/148446587545) and [follow-up failure](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48344270255/job/148446909499). During source review the application fault wire was connected to secure authority source_fault in 8e0867a; final 87ed577 corrects STOP acknowledgment expectation and strengthens quarantine checks with authority_live denial. Valid STOP is acknowledged before engine fault latches; no retry or further work authorized. A terminal response alone is not a drain/release receipt.

## Observed verification

Functional revision `87ed5774cd985f3ba6e0da228f9d149f08e67804`: [push real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48344601467/job/148448089473), [PR real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48344720854/job/148448515501). Both real RTL job logs confirm all three new tests passed; both M08 suites ran 921 tests (920 passed, one inherited cross-assembly skip). 18/18 workflows completed successfully.

```text
M08_APPLICATION_HPM_DISABLED_PASS
M08_APPLICATION_HPM_PARITY_PASS hidden=32 lanes=8 trace=1 frames=2 ticks=52 updates=2184 commands=54 reads=658 writes=324 bytes=251392
M08_APPLICATION_HPM_NEGATIVE_PASS cases=15
M08_APPLICATION_HPM_PARITY_PASS hidden=1000 lanes=16 trace=0 frames=1 ticks=26 updates=26260 commands=27 reads=3582 writes=1728 bytes=1359360
```

Total positive simulation 3 frames / 78 ticks / 28,444 updates / 81 commands / 4,240 reads / 2,052 writes / 1,610,752 AXI bytes. These are BFM counts, not board traffic or timing. Prior resident/bulk owner-local PASS reported; new HPM local pending. Provider, host runtime, native/physical integration and original trained input results not established.
