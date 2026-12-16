# M08.6.4 — Track B second route failure and status snapshot pipeline

2026-12-16 America/Denver | PR #96, parent `1953c6768b15f7488703926c8eba00c0e71b4647`. Exact owner original supplied this session. Native timing remains FAIL, source candidate only.

## Original archive review

Owner original `~/Thesis_Evidence/M08/m08_option_b_native_route_b_tgFcBbIS/original_option_b_native_route.tar.gz` (directory from original report). SHA256 `0adc1e0af3c9ea0ca7b2fd44a192d6ac892fb55037de5f23fad5785bef7f9ee7`, 601710 bytes, 122 unique safe members, 86 regular files, all 85/85 SHA ledger entries complete and exact. All 19/19 captured first-party input Git blob identities match exact owner revision above (independently computed Git blob SHA1 over captured bytes and compared to recursive exact Git tree). Unique routed DCP receipt bytes 24234979, SHA256 `19ef7e3be973632a47a25558197a558a9d300072c5c934df060e4744ca16f4d4`; DCP itself not in uploaded archive. No bitstream/XSA/board. Original review-only status does not establish timing acceptance.

| Metric | First failed route | Second failed route |
|---|---:|---:|
| WNS ns at 100 MHz | -1.208 | -0.213 |
| TNS ns | -15602.125 | -0.688 |
| Setup-failing endpoints | 49349 | 4 |
| WHS ns / THS ns | +0.016 / 0 | +0.004 / 0 |
| LUT (logic / LUTRAM) | 39523 (39075/448) | 31150 (30702/448) |
| FF | 49480 | 34662 |
| DSP / BRAM / URAM | 1/0/0 | 1/0/0 |
| Methodology checks | 16 | 0 |
| Routable nets routed / errors | 72902 / 0 | 52714 / 0 |

Actual utilization reductions 21.185% LUT and 29.947% FF, not attributable exclusively to one edit. Same two 10ns propagated PS clocks, only clk_pl_0 timed paths, clean clock-interaction table, zero unconstrained internal endpoints/no-clock/loops, CDC report empty (not generic CDC proof). DRC only DPOP-3 and DPOP-4 on weight-reader req_offset1 DSP, no critical warning or loop. Review these warnings again at final route. Hold margin very small; no frequency reduction, false-path waiver or unchanged rerun. Preserve both original failed artifacts, accepted compact route and physical results.

All four failing setup endpoints are control/s_axi_rdata_reg bits 2,0,3,1 (slacks -0.213,-0.213,-0.145,-0.118 ns). Actual worst path PS8 SAXIGP2RCLK/RVALID to CSR bit2 has 31 LUT levels, 10.714ns (4.073 logic/6.641 route). Detailed path passes engine reader fault, authority/permit, frame/tick offer, unsafe_now (fanout 1103), then long status logic. No accumulator endpoint in failing four. Next closest met path +0.255ns from AR address bit5 to hp_observer fault (28 levels incl14 CARRY8); leave observer arithmetic unchanged in this increment rather than speculate. Accumulator path +0.784ns among top20. Prior [timing-cone candidate](M08_6_4_TRACK_B_TIMING_CONE_REPAIR_2026_12_16.md) measurably improved this routed implementation but did not close timing.

## Exact prior CI

17/17 exact parent workflows passed (9 PR,8 push). Reopened actual [M08 host job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49831641086/job/153540916197) and [real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49831641317/job/153540916911). Host M08 1395/1398 pass/3 skips, full 2281/2284 pass/3 skips, M07 40 pass; real RTL M08 1396/1398 pass/2 skips. Both print accumulator sums168/4040, fault_cases11, protected HPM 1092/0 records cases5, default deny and fixed decay cases16420. Owner-local test/replay transcript not supplied this turn; route archive is native evidence, not frozen trained replay. Preserve existing replay JSON if already run; do not repeat solely for this control-only edit (the AXI replay does not instantiate frame_control).

## Implemented targeted source repair

[Frame control](../rtl/m08/m08_option_b_frame_control.v) stages only the NBC1 status read at 0x010. On accepted AR capture six original status bits atomically and capture whether live and PROT are legal. Hold ARREADY low while pending; next clock issues zero/DECERR unless both captured admission and current live are true. Otherwise publishes the AR-edge snapshot (one extra cycle). A captured denial cannot be rescued; late loss/fault/STOP before RVALID rejects; an already offered R response remains stable under backpressure as required by AXI. Outer unchanged normal bridge rechecks authority on its own response capture and retains channel debt. No speculative status drives actual work admission, state writes, trace retirement, result acknowledgment or AXI launch. All raw live/ready/fault checks for work and other CSR addresses remain unchanged. Status is a polling observation, not authority or a completion guarantee; software already polls through normal bridge and commands independently validate state. No extra cycle for other reads, no ABI/address/clock/ownership/weight/data-path changes. This explicitly cuts the status-to-CSR mux cone; synthesis/placement may move the next critical path. Do not infer closure from source.

[Direct CSR RTL bench](../rtl/m08/tb_m08_option_b_status.sv) eight cases each geometry: capture ready with second AR blocked, atomic result/trace snapshot, denied capture then authority recovery, late engine fault, late authority loss, wrong PROT, concurrent committed STOP, and stable previously offered response despite fault. Each checks response retention and retirement; no trace consumption. [Integrated HPM bench](../rtl/m08/tb_m08_option_b_hpm_control.sv) adds downstream observation fault during pending status read through actual normal bridge; requires external DECERR/zero, retained R ID/response, no new AR/result, fault persists. Six protected cases per enabled geometry; default deny unchanged. [Python test harness](../tests/test_m08_option_b_protected_frame.py) invokes real Icarus for both. Existing numerical and fault regressions remain in CI. New RTL tests NOT RUN in assistant sandbox (Icarus/vvp and Vivado unavailable); new exact CI pending at preparation. No new physical authority or owner-local PASS claimed.

## Owner verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_option_b_protected_frame.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_native_route.py' -v
```

Expected new markers M08_OPTION_B_STATUS_SNAPSHOT_PASS hidden=32/1000 cases=8, M08_OPTION_B_PROTECTED_FRAME_PASS hidden=32 trace=1 records=1092 cases=6 and hidden=1000 trace=0 records=0 cases=6, M08_OPTION_B_HPM_DEFAULT_DENY_PASS; actual native top elaborated both geometries. No focused skips. Stop on any failure. Existing previous timing-cone frozen ordinal0 replay JSON, if already generated, submit unchanged; if absent, use original admitted NWB1 and pool once following [previous record](M08_6_4_TRACK_B_TIMING_CONE_REPAIR_2026_12_16.md). The CSR status edit is outside that replay DUT; no duplicate accepted replay needed. Keep all 96 exchanges, all 15 consumed guards, accepted compact image, frozen twin and sealed TEST.

```bash
# Only after real RTL + exact-head CI PASS and existing trained replay reviewed.
# Existing Vivado 2025.2 environment; board off.
which vivado
vivado -version | head -n 4
BASE="$HOME/Thesis_Evidence/M08"
ROUTE_B=$(mktemp -d "$BASE/m08_option_b_native_route_b_XXXXXXXX")
python3 scripts/m08_option_b_native_route.py --hidden 1000 --out "$ROUTE_B"
cat "$ROUTE_B/receipt/result.json"
sha256sum "$ROUTE_B/original_option_b_native_route.tar.gz"
```

Submit original fresh route archive even if failure; require 100MHz WNS/WHS >=0, TNS/THS zero, zero loop/critical DRC and review all warnings, exact identities and timing coverage. No bit/XSA, new Linux, physical test, or merge. If fails isolate new worst paths; if accepted proceed exact export and scaled binding on separate review. M08.6.4 remains ACTIVE; M08.7 pending.
