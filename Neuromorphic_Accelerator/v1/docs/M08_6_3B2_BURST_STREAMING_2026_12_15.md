# M08.6.3B.2 — bounded burst streaming candidate

2026-12-15 | parent `de4f7a5b35bbb40e8757773df94270bfb7799a14`. M08.6.3B.1 closed as an offline negative cycle optimization; exact CI17/17 PASS, [M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49599428277/job/152738313911) unit and paired RTL PASS, 1321/1324 M08, 2207/2210 full, three skips each, M07 40. Owner ordinal0 summary:

| Track/frame | Logical | Cached backing | Serial cycles | Cached cycles |
|---|---:|---:|---:|---:|
| A cold |2625|136|26666|27948|
| A warm |2625|0|26607|27718|
| A empty |0|0|21376|21376|
| B cold |77845|51500|300540|492881|
| B warm |77845|50079|299745|488058|
| B empty |0|0|48191|48191|

Traffic reduced but cycles increased under the tested service model. Retain cache as optional study/control, not default candidate. Owner report only; no physical measurements. 

[Buffer](../rtl/m08/m08_option_b_burst_buffer.v) and [frame wrapper](../rtl/m08/m08_option_b_burst_frame.v) preserve all existing computational RTL, issue at most16 contiguous 128-bit beats within the requested weight row and relative 4KiB page, gather into256-byte buffer then service original serial reader. No cross-row prefetch. Final beat consumed invalidates buffer; no inter-frame caching required. Request held under backpressure or fault, accepted burst remains debt until expected final response; malformed early/missing LAST poisons debt until genuine cold reset, no claimed safe release. Response error drains known count, denies all new work. No ID/physical translation/CDC/authorization, no actual AXI master. Page-aligned physical base is required later. Constant modulus address logic still needs synthesis/timing qualification. Context: existing [AXI drain contract](M08_5_AXI_DRAIN_LIFETIME_CONTRACT_2026_11_29.md), Arm IHI0022 bibliography35 and [NWB1 review](../../../LitReview.md#h1-nwb1--axon-major-weight-storage-exact-precision-and-memory-layout); project-local RTL, no newly copied algorithm. 

[Unit test](../rtl/m08/tb_m08_option_b_burst_buffer.sv) directed row/page boundaries, buffer data and eight fault scenarios including two poisoned debt cases. [Paired frame bench](../rtl/m08/tb_m08_option_b_burst_frame.sv) compares unchanged serial versus burst with identical scalar oracle, periodic stalls and an explicitly modeled fixed eight-cycle response-start delay counter (decremented on request acceptance); not an actual DDR controller or calibrated timing model. Each mode checks all trace fields, final output, empty frame, eight frame faults and exact logical/backing beat totals. Count transactions separately from beats/bytes; no traffic reduction claimed from coalescing alone. [Replay](../scripts/m08_option_b_burst_replay.py) exact existing NWB1 and original pool, ordinal0. New source tests pending.

## Remaining pre-physical gates (do not bypass)

1. Verify burst parity and measured simulation counts; retain serial fallback, choose candidate on evidence. Avoid open-ended cache tuning.
2. Integrate actual 128-bit AXI read adapter with IDs/ARLEN/RLAST/RRESP and retained debt/timeout policy; bind page-aligned reservation, immutable source, frame descriptor, trace transport and result publication to existing kernel-owned/EL3/PMU lifetime protocol. Keep 96 exchanges, thirteen guards; no permission inferred from abstract RTL. Preserve Option A and general signed24 path. Quantify legal full-decay zero-update skipping or explicitly defer it; no broad claims.
3. Native vendor build and source/constraint audit: timing, resources, clocks/reset/CDC, AXI route, address bounds, boot/package digest, independent expected oracle, fault containment and no golden data in deployment. Actual native acceptance required, do not rerun accepted Option A artifacts.
4. Owner-approved exact package/cold physical gate only after native evidence; trace and population parity, then matched timing evaluation. No board command in this increment.

## Owner verification

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_burst.py' -v
set -o pipefail
python3 scripts/m08_option_b_burst_replay.py --images "$OUT/nwb1" --pixels "$PIXELS" --ordinal 0 | tee "$OUT/burst_review.json"
```

Expected two focused tests, unit marker M08_OPTION_B_BURST_BUFFER_PASS requests=10 fault_cases=8 poisoned=2; paired markers both geometries. JSON M08_OPTION_B_BURST_REPLAY_ONLY_KEEP_96; same logical and actual beat counts per mode, fewer burst transactions. Cycles unmeasured pending replay. No physical/native authorization. Stop on mismatch; send JSON.

## Follow-on preparation

See [AXI read boundary](M08_6_3C1_AXI_READ_BOUNDARY_2026_12_15.md) for combined verification. Both pending; no inferred acceptance.

## Acceptance update

Owner and exact CI17/17 PASS; select burst AXI, see [C.2 metrics](M08_6_3C2_PROTECTED_FRAME_SOURCE_2026_12_15.md). Offline only.
