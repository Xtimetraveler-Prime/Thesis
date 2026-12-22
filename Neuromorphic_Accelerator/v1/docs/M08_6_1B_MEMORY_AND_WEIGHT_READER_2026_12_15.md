# M08.6.1B — relative memory hierarchy and bounded weight reader

2026-12-15 | parent `ece881bf7f70b0af41b36c00138245a45a9a16b8`. [NWB1 admission](M08_6_1_AXON_MAJOR_WEIGHT_FORMAT_2026_12_15.md) owner report: both tracks exact roundtrip, 10 subset checks each, four image hashes recorded in [memory model](../src/neuromorphic_accelerator_v1/m08_option_b_memory.py). Track A signed8 min/max -29/22, -25/8; nonzero 23188/25088 and 271/320; subset bounds -2241..1710 and -107..43 (13/8 bits). Track B prior bounds confirmed. Independently reopened original Track B Linux receipt, exact effective header a2af0c79a5932bee0d13e8e2ed1dfe4f1aae27012afd5454bdbb3f8402bb7b2e, reconstructed both image bytes from destination-major matrices, SHA256 exactly 493adce11cdc6e4ce20482ab11be670a7c500d7452b594e97550401a066f44f8 and 84dfa16d63524c9e01116a3f49be0511f2245ac43afb7721f886f09353a23655. Track A image hashes owner-reported only, not independently reopened. Exact NWB1 functional CI 17/17, [M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49587406963/job/152695045497) six new tests PASS, 1309/1312 M08, 2195/2198 full discovery (three skips each), inherited M07 40. M08.6.1A accepted for source and reported owner admission; not physical.

## Relative capacity model (not a deployed map)

| Region | Track A start / raw bytes | Track B start / raw bytes |
| --- | ---: | ---: |
| Input NWB1 | 0 / 25152 | 0 / 790336 |
| Readout NWB1 | 25344 / 576 | 790528 / 16064 |
| Control candidate | 26112 / 256 | 806656 / 256 |
| Initial neuron records | 26368 / 1344 | 806912 / 32320 |
| 25 external event bitmaps | 27904 / 2800 | 839424 / 2800 |
| Result candidate | 30720 / 256 | 842240 / 256 |
| Trace-off aligned end | 30976 | 842496 |
| Trace-off remaining 1MiB | 1017600 | 206080 |
| Optional 26-tick trace aligned end | 44544 | 1157888 |

All region starts/ends align 256; 16-byte fetch aligned, payload starts 64 after each image base. Candidate bitmap is 98 bytes per external tick padded to112; drain implicit. No future hidden events or golden data. Control/result are capacity placeholders, not accepted protocol. Trace estimate 256 metadata + 12 bytes per neuron/tick, not existing trace ABI. Track B trace-on exceeds reservation by109312; reject this layout, do not truncate trace or repurpose memory without fresh review. No new mapping authority; current Option A page ABI and owner unchanged. Local candidate state 1344/32320 B and signed32 accumulator168/4040 B (signed64 336/8080 B); resource/BRAM packing not measured. Worst-case uncached row fetch per frame if all source axons active each eligible tick: 640000/20156800 B (25 input + 25 prior-hidden ticks); not measured DDR traffic. Track A favor resident weights, Track B compare residency/cache/stream; actual resource and burst plan later. 

## Standalone real RTL

[Reader](../rtl/m08/m08_option_b_weight_reader.v) takes layer and axon, computes fixed relative 16-byte addresses and streams each row as 128-bit beat, destination base, lane mask and last. Only signed8 admitted geometries 32/1000. Single outstanding abstract read; stable request under backpressure, exact response/last-lane handling, zero padding checked. Sticky terminal fault on invalid axon, response error, unsolicited response, padding or external fault. A presented request is never withdrawn; waiting response retained even after fault, late completion only retires local debt; provisional output cancelled on fault. No new request after fault, no timeout-driven debt release. No AXI adaptation, CDC, actual memory binding or physical guarantee; abstract response must occur after request handshake, not same edge. No hashing in RTL; admitted immutable images and owner binding remain external obligations. Genuine cold reset only. Do not treat abstract busy=0 as global drain.

[Bench](../rtl/m08/tb_m08_option_b_weight_reader.sv) checks every source row, all beat data/masks/addresses with synthetic deterministic weights, request/response/output stalls, eight negative cases per geometry. Expected A816 rows/1600 beats, B1784 rows/50392 beats. [Tests](../tests/test_m08_option_b_memory.py) also check Python map and every address. [Review CLI](../scripts/m08_option_b_memory_review.py) pins owner image SHA256, decodes and compares each byte interval with canonical payload; prints trace-off/trace-on capacity and source bounds. No file modification or original rebuild. New tests/CI pending; assistant environment lacks Icarus. 

Source provenance: [NWB1 literature supplement](../../../LitReview.md#h1-nwb1--axon-major-weight-storage-exact-precision-and-memory-layout), existing [application contract](APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md), and [AXI drain contract](M08_5_AXI_DRAIN_LIFETIME_CONTRACT_2026_11_29.md). This increment uses local geometry arithmetic and a project-local abstract handshake, not a port of third-party RTL. Arm AXI specification already bibliography35 is context only; the reader does not implement AXI. Next M08.6.2 parallel signed accumulation with distinct-event admission and exact subset parity; retain 96 exchanges and all thirteen guards. No board/native operations.

## Owner verification

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b*.py' -v
# OUT from preceding weight admission, not a new archive or rebuild.
python3 scripts/m08_option_b_memory_review.py --images "$OUT/nwb1" > "$OUT/memory_review.json"
python3 - "$OUT/memory_review.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]))
print(r["status"])
for n,v in r["tracks"].items():
    print(n, "trace_off",v["trace_off"]["required_bytes"],v["trace_off"]["fits"],
          "trace_on",v["trace_on"]["required_bytes"],v["trace_on"]["fits"])
PY
```

Expected nine tests OK, both RTL markers with eight fault cases, no skips. Report marker M08_OPTION_B_MEMORY_REVIEW_ONLY_KEEP_96, trace-off 30976/842496 true, trace-on 44544 true/1157888 false. Stop on refusal; preserve original images. No native/board.

## Acceptance update

Owner memory summary matches expected 30976/842496 trace-off and 44544/1157888 trace-on. Exact functional CI 17/17 including actual reader cases and 1312/1315 M08, 2198/2201 full discovery (three skips each). See [M08.6.2A](M08_6_2A_PARALLEL_ACCUMULATION_2026_12_15.md). M08.6.1 closed for offline scope only.
