# M08.5.5 — owner-trained parity and distinct scaled native geometry source

2026-12-14 | Functional revision `6119788fbbb6ef8bc02eb4d28f16bc4fa66ac769` | PR #95. Offline source-only; no native or physical release.

## Owner verification of the trained gate

Owner pasted terminal output from the corrected source procedure at session-start branch HEAD `525bf608dfd805d235bd84b5e4fb244079bdba03` (owner's exact local HEAD was not printed). Both original raw pool and oracle SHA256 matched the original pins in the [source admission contract](M08_5_5_TRACK_B_SOURCE_ADMISSION_2026_12_14.md). The exact original B2.4 33-asset freeze and exported effective weight digest were admitted, and the three-frame original workload header SHA256 was `c45d03a4cd3587bda61e606e51e83945a8809887d4d8ef81fa55d35d31b51473`; selected raw pixels SHA256 `74a5c4eac870107b623652c0310e905054207cc92702e54d6415ad60da6a262a`. Actual subset-sum bounds reported hidden [-2078,1762], readout [-1849,1237]. Keep signed24/signed64 behavior; narrower widths are not chosen by this increment.

| Owner-local result | Frames / ticks / updates | Accounted AXI bytes / routed hidden events |
| --- | --- | --- |
| Original trace-on C + Icarus | 1 / 26 / 26260, PASS, 20.533 s host test | 2665728 / 1489 |
| Original trace-off C + Icarus | 3 / 78 / 78780, PASS, 49.970 s host test | 7997184 / 4772 |

Both tests independently compared against scalar dynamics and original counts/predictions. These are owner-reported tests, not assistant execution or physical results; original bytes and exact local Git revision not independently inspected. The source manifest's pre-parity false flags remain immutable. No need to repeat these accepted tests merely to resume. Exact published corrected HEAD `525bf608dfd805d235bd84b5e4fb244079bdba03` now has 18/18 successful CI workflows; actual [push job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49330697822/job/151798728366) log shows 1164 tests, 1162 passed, two skips (owner-only and inherited), including the new digest known-answer. [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49330715712) also successful.

## Scaled native source decision

Implement new [source generator](../scripts/m08_application_track_b_native_source.py), preserving exact Git blobs of the accepted native wrapper, general HPM/AXI/control/scheduler, provider and owner. Do not modify those originals. It emits two separately named fixed-geometry top modules (trace=1 and trace=0), using the existing general NAP1 paged ABI 0x10000, original retained reset and direct 128-bit HPM0/HP0 boundary, six-bit HP response ID reduction, unchanged master mask/protection and default deny. This is a new native top source, not a synthesized or routed design. The previous packed compact ABI 0x10001 is deliberately not used. New owner overlay adds exact geometry assertions, raw start/end timestamps after the existing capture fields and inter-frame cond_resched outside timing. Preserves full lifetime checks, fail-closed deadline, DMA barriers, sentinels, no release/retry and signed64 C runtime. No effective PMU or EL3 source is specialized or rebuilt here; the latest accepted Phase 2D.2 96-exchange effective path must be independently rebound to the new native inputs later. The required 96 exchanges/LIVE and 109 service LIVE calls/frame (4*27+1) are source obligations, not measured scaled lifetime or performance.

| Item | Source-derived constraint |
| --- | --- |
| Geometry word trace-on/off | 0x03e80801 / 0x03e80800 |
| Config/ingress slots | 254 reserved, 253 actual config pages, slot 253 unused for config |
| Result slots | 254..380 inclusive (127), 16 x 128-bit per page |
| Ingress end / logical window end | 0x7fe0fe00 / 0x7fe17d00, exclusive |
| Entire retained protected pool | [0x7fe00000,0x7ff00000), 1 MiB, no shrinking |
| Untouched tail | 951040 B, sentinel check after run |
| Accounted AXI bytes | 2665728/frame, 2729705472/full1024; all three counters fit uint32 from zero |
| Immutable arrays | 3208320 B weights + records, plus 784 B/image (4011136 B total full1024) |
| Capture | trace-on 315204 B/frame incl 16 B timestamp, trace-off 84 B/frame (86016 B full1024) |
| Trace workspace | 315120 B on, 12 B off; additional session/other kernel memory not included |
| Boot windows | BL31 [0,0x200000), Image [0x02000000,0x06000000), DT [0x06000000,0x06200000), initrd [0x06200000,0x08000000), BL33 [0x08000000,0x08100000); later require actual DT/RAM, LOAD and nonoverlap review |
| Deadline | original 5000 ms ARM/init and 5000 ms/image, 1000000 polls/command; 5120000 ms sum of image deadline budgets full1024, not session timeout or measured service time |

Raw array size is not linked kernel Image size. New Image header checker refuses wrong entry, non-ARM64 image, big endian, truncated runtime size or DT overlap; later review actual vmlinux, BSS, padded Image, DT, initrd, BL31/BL33 and realized DDR spans. No fixed Track A 5 MiB Image padding assumption. Per-image deadline suitability and single-call hang containment remain native/physical questions; no loosening of checks. Do not extrapolate compact latency. Distinct geometry plan includes expected binding fields only, not a linked/authorized firmware package or invented package digest.

## New verification

[Tests](../tests/test_m08_application_track_b_native_source.py) check geometry/last-slot/counters, exact original source pins and default-deny source, source mutation and forged metadata/header, runtime Image extents, actual C provider geometry checks with synthetic digest, and actual new top wrappers through existing RPC bus BFM + C native runtime + independent scalar comparison. Test-only adapts the existing RPC fixture to the actual 49-bit pool base/6-bit HP IDs and common APU master value (AxPROT separates normal and secure). No device results mocked. Includes trace-on, trace-off and disabled-top scenarios. CI compiles the actual RTL and C; BFM does not prove physical PS MID, reset, clock, DDR, XMPU or lifetime. **New tests not executed by assistant at commit preparation; exact published-head CI and owner replay pending.** No checkout/Icarus in assistant environment. New source staging checks the original existing owner admission metadata/header, without regenerating or writing to the original.

## Owner-local verification (only new work)

Keep KV260 powered off. Preserve existing files.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v cc
command -v iverilog
command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_native_source.py' -v
```

Expected eight tests PASS (not observed here), with M08_TRACK_B_ACTUAL_NATIVE_TOP_C_RTL_PASS trace=0 and trace=1. Use the existing three-frame admission output from the prior successful run, not a newly generated copy. If the shell still has OUT set to that original directory:

```bash
ADMISSION="$OUT"
test -f "$ADMISSION/workload.json" && test -f "$ADMISSION/m08_application_workload.h"
sha256sum "$ADMISSION/m08_application_workload.h"
NATIVE_SOURCE="$HOME/Thesis_Evidence/M08/m08_track_b_native_source_$(date -u +%Y%m%dT%H%M%SZ)"
python3 scripts/m08_application_track_b_native_source.py --admission "$ADMISSION" --out "$NATIVE_SOURCE"
cat "$NATIVE_SOURCE/manifest.json"
```

If OUT is lost, locate the original with `find "$HOME/Thesis_Evidence/M08" -maxdepth 2 -path '*/m08_track_b_source_*/workload.json' -print`, set ADMISSION to the correct existing parent (header SHA above). Expected M08_TRACK_B_NATIVE_GEOMETRY_SOURCE_ONLY PHYSICAL_AUTHORIZED=0. Share test output and source manifest; stop on mismatch, preserve failures. No native launcher yet.

## Next increment

After new source tests and original source staging pass, implement the exact scaled disabled Linux build and native route admission, using fresh distinct source identities and real boot footprint/DT/DRC/timing review. Rebind compatible firmware/FSBL/PMU and 96-exchange lifetime path to the actual scaled package only after exact evidence; no reuse of Track A binding or compact bitstream. Native trace-on one-image then trace-off few-image physical, then matched full1024. Preserve nine consumed guards and frozen twin; no merge. 
