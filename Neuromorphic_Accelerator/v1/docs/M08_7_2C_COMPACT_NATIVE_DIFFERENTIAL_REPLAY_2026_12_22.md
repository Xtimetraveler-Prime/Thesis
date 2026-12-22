# M08.7.2C — compact native-pin numerical differential replay

2026-12-22 America/Denver. Source-only diagnostic increment; M08.7.2 remains ACTIVE. No new physical authority or native build. The [failed guarded original](M08_7_2C_GUARDED_PHYSICAL_FAILURE_AND_DIAGNOSTIC_TIMING_2026_12_22.md) is unchanged.

## Actual source audit

Compared actual Git blobs/lines of the accepted compact physical owner revision `6a4ac2ab279d89a30d13c0b90f7feea5f284150e` with pre-increment HEAD `9d23b073fbc2ba8e5df161e88561e6edc96b9ca2`. These are Git sources, not a fresh independent audit of the archived native artifacts.

| File under rtl/m08 | Compact historical blob | Current unprojected blob |
| --- | --- | --- |
| m08_option_b_accumulator.v | 0e9cd753a7904cb80e2a6f811fd76349aa740af6 | 84ac788f60545cb0196d9ab1ee18387e3af812cc |
| m08_option_b_tick_engine.v | bec49587b7bc5a6d4cd71df0a0015c72b3378a5e | 223d140236c9c2a3a55970513a9a788484389156 |
| m08_option_b_hpm_control.v | 08fc2c878bd9251d655364c27a5c013cce390f9f | e68c03ecd0b84fdf213d525b94623de9fa8bf411 |

Frame engine df4bf5bd2516ca2ac26fdae5f8cba1d7633412d7, weight reader 8a5dc4562a1d55cefebc244d5a546d4f89b3ec06, burst buffer 5355a77dcb5529848af73d2a9a45b4a48cb7ed93, AXI read c1e992342ffd9353ebfebaa5848e6d061aff02c2 and native pin wrapper c3d584200f2c50644ddc486098d8221df187efd4 are identical to historical blobs in the current projection pin inventory.

The intervening accumulator change is not only scaled storage: old compact cleared all lane sums group-by-group; current compact retains unreset signed32 storage, clears group_valid, selects zero on first write, and gates result with group_valid. The scaled branch uses signed18 explicit single-port read/modify/write. The compact behavior is intended equivalent but source implementation and potential synthesis differ. Tick engine changed from combinational published-count argmax to registered balanced argmax of final group; this cannot by itself explain all hidden traffic vanishing. HPM uses generation-qualified runtime_live instead of recombining raw authority and generation. Observer projection adds observation ports and passive monitor; guarded readout adds result-epoch checks and read-only CSRs. The recorded physical external-event/beat conservation alone does not establish correct returned weight values. No root cause established. Do not revert on suspicion.

## Diagnostic implementation

[New test and owner CLI](../tests/test_m08_option_b_compact_native_replay.py), functional revision `1eea440ee7e8845d117e10c8c7f7d1a0d4eb76e7`. Uses the actual native wrapper (6-bit HP response IDs, actual master mask), cold simulated grant, normal CSR 700-word ingestion and actual projected source closure from guarded_native.sources(32), not only elaboration. The owner-local historical control retrieves exact Git source files via git show; the current uninstrumented and guarded versions use the current tree and reversible pinned projection. Only the temporary testbench is changed; no production RTL, authority, owner driver, pinned original or physical workflow is edited.

The simulation DDR model serves signed8 NWB1 payload bytes; independently calculated comparison-only AR addresses/lengths, exact traffic, per-group signed LIF records, final counts, first-argmax, dropped hidden mask, and profile epoch/partition/work counts are checked. The first mismatching AR or traced group terminates with diagnostic output. Trace mode 0 and 1 are separate controls on each source variant; trace-capable geometry remains 32/16/1. Expected trained ordinal0 anchors: 1212 external, 201 delivered hidden, 1413 read bursts, 2625 beats/42000 bytes, 0 writes, prediction 1, counts (0,25,0,0,0,0,0,0,0,0); 26 ticks, 1092 records/6552 scalar fields with trace. Exact per-layer and packed NWB1 SHA checks and complete frozen TRAIN pixel pool SHA are required. Synthetic CI exercises current and guarded, trace off/on, plus zero-return-data negative intended to reject the first neural divergence; no official TEST data. These are test specifications, not observed numerical results.

## Verification and outstanding boundaries

Actual connector writes verified on PR #96, exact functional revision above. Push real-RTL [run 51086068852](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/51086068852), job 157743490185, had checkout and source/shell syntax step success, installing Icarus at inspection. Full synthetic RTL run, exact final CI and owner trained replay NOT YET VERIFIED. No repository checkout or Icarus in assistant sandbox, direct GitHub DNS failed; no local execution claimed. Existing failed physical archive and prior native/physical originals, trained inputs and owner DCP are unavailable in this session, so archive comparison and actual DDR initialization/visibility vs native-synthesis boundary remain unresolved. Obtain original artifacts, not another physical run, if needed. No new bitstream, route, Linux, firmware, release or hardware access.

## Owner verification (PC only)

Use clean active branch; existing original weight files and pixel pool from the guarded Linux build. All files read-only; no rebuilding. Requires Python3, Icarus, Git history containing historical revision.

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
# Must be agent/neuromorphic-accelerator-v1-phase3-lifetime; stop on dirty/divergent tree.
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
git merge-base --is-ancestor 1eea440ee7e8845d117e10c8c7f7d1a0d4eb76e7 HEAD
git cat-file -e 6a4ac2ab279d89a30d13c0b90f7feea5f284150e^{commit}
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_option_b_compact_native_replay.py' -v
BASE="$HOME/Thesis_Evidence/M08"
WEIGHT_FILE="$(find "$BASE" -type f -name track_a_input_hidden.nwb -exec sha256sum {} + | awk '$1=="2f145e025f5301640a05d114f0eefe0138528b503a6f39e1660c6bcf94ef1c9f" {print substr($0,67);exit}')"
PIXELS="$(find "$BASE" -type f -size 802816c -exec sha256sum {} + | awk '$1=="739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e" {print substr($0,67);exit}')"
test -f "$WEIGHT_FILE" && test -f "$PIXELS"
IMAGES="$(dirname "$WEIGHT_FILE")"
python3 tests/test_m08_option_b_compact_native_replay.py --images "$IMAGES" --pixels "$PIXELS"
```

Stop on any command failure or skipped simulator. Expected (not observed): two unittest methods OK (four synthetic positive and one deliberate negative simulation); trained `M08_COMPACT_TRAINED_NATIVE_DIFFERENTIAL_PASS ordinal=0 frames=6 reads=1413 bytes=42000 KEEP_96 NO_BOARD`. Preserve first failure output and identify which SOURCE_VARIANT/trace failed. If all pass, numerical source reproduction is negative at these tested boundaries; next compare authenticated archived source/owner payload and real post-synthesis/routed compact behavior, inspect actual weight initialization/readback/cache visibility, then demonstrate cause before changing candidate. No blind reroute. Keep full96 LIVE, frozen twin/TRAIN order, TEST sealed, 19 consumed guards, no warm rearm/free/merge, no performance attribution from failed run.
