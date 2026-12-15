# M08.5.4 — Phase 1B: bounded control snapshot and native BL31 build gate

2026-12-11. Continue [Phase 1 audit and initialization-qualified session contract](M08_5_4_CONTROL_PATH_AUDIT_AND_SESSION_CONTRACT_2026_12_11.md), [accepted physical profile and optimization plan](M08_5_4_TRACK_A_PROFILE_PHYSICAL_ACCEPTANCE_AND_OPTIMIZATION_2026_12_11.md). No changes to accepted firmware, PMU, Linux, PL, workload, or protection semantics.

## Previous source verification

Owner reported focused tests and source generation passed locally. Exact owner HEAD fb053497a7ef568486c01302fc6b4bead0620ad8: all 18 CI workflows passed. Both real RTL logs ([push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48823426180/job/150118135630), [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48823438320/job/150118179259)) show 1085 tests, 1084 PASS + inherited skip, all four Phase 1A tests and count/fault marker. No repeat of accepted physical runs.

## Exact snapshot scope and design

The actual pinned effective kernel owner (SHA256 66be98a16823cbc326e976ab0b3e0d4574677f8eabdf05ba20c481b2dc9fb827 in exact native package nested original) calls LIVE once before the image loop, 109 times per image within the measured service, and once after the tail sentinel check and before sysfs capture publication. This makes an exact, bounded post-service UART snapshot possible without adding a SMC opcode or changing the hashed Linux Image/PID1. This is a workload-specific diagnostic, not a general runtime ABI. Do not reuse for another population without a new scope review.

The [portable snapshot](../firmware/tfa2025_2/m08_application_control_snapshot.h) records cumulative nested metrics at LIVE ordinals 1, 111617, 111618, computes differences for first (1/96), measured population (111616/10715136) and tail (1/96) LIVE/exchange counts. Frequency sampled at all three boundaries, exact counts, failure/depth/overflow/time consistency checked; an extra LIVE after completion emits one invalid marker. No reset or regrant. Snapshot state never changes provider authorization or return. The [source overlay and reviewer](../scripts/m08_application_control_snapshot.py) uses exact accepted archive SHA c8f097e552e6fed499eff1f2af13ed514d423b1c24203af60e85139358729ba2 and nested native/owner hashes, applies previous Phase 1A timing overlay then adds the bounded summary. At final successful LIVE, after ncp_leave but before SMC return, emits four fixed NOTICE lines (header: version/frequency/ordinal/sequence; three windows with high/low 32-bit words for LIVE, exchange and pending counter ticks). This is outside the per-image service; no per-image or per-exchange UART. No caller-selected output, address, format or new opcode. Invalid or incomplete diagnostic cannot confer authorization or establish numerical success. If a failure occurs before completion, missing summary is a review refusal, not reason to rerun. Original handler checks/locking/rc, transport timeout and response validation remain. No board access by generator.

Review requires one contiguous summary after successful ARM and before terminal owner/capture; exact final sequence = observed ARM sequence + 111618*96 (10715625 for prior immediate-ARM seq 297), exact physical-counter frequency consistent with Linux physical timer display, bounded UART and positive nested tick sums. Linux outer SMC aggregate is provided only from separately reviewed complete capture. Exclusive service components: pending; exchange minus pending; LIVE minus exchange; Linux SMC minus LIVE. Refuse negative cross-domain residual (no clipping). Raw ticks retained; ns conversion subject to Linux timer precision and instrumentation; pending includes remote processing, notification/status latency and local polling, not isolated PMU compute. No overhead subtraction. Per-image outer timing still exact accepted format. No new measurement yet.

## Actual verification

Functional revision 5ccde6346d5454698bf9c944dcf39fdf9954dd00. Exact local Git blob checks for C header aece52c3333e84242f27d7143d1f05179fe7beb2, C test 8480bec3e826b3f2530f209fbf4bb4f9888220d0, generator 163482b809814cdfa4d8001f90db25e96b97c4bf. Assistant sandbox real host cc -std=c11 -O2 -Wall -Wextra -Werror -pedantic compiled and executed exact C test: M08_CONTROL_SNAPSHOT_PASS windows=3 negative=7 extra=1. Actual exact package source generation PASS (M08_CONTROL_SNAPSHOT_SOURCE_CANDIDATE_ONLY), four generated SHA256:
- service cd30d2a7b0c2ed19eeae478b062898dbae031aa7d7855b970eb478dc616e4bc9
- IPI 99f578d9bb788d010daef2dbb4e34cd835eb6a3cba7b9c3d7562211eb382b51a
- accountant b023d98bec56c853910a402cdcc992cb8312dc60439eeedbd2a3366e786b504e
- snapshot 3cbf2399be69bc817a67c3f32c2e57e402f84df375e92d03d130d5bcd1d79344

Synthetic summary inserted into actual archived prior UART (in-memory only, never modify original) passed new parser with exact count/fraction checks; old unmodified UART, appended invalid marker and wrong sequence refused. Synthetic timings are not new physical data. Exact prior physical original SHA and 172 ledger / 130 input counts independently reconfirmed. [PR real RTL log](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48825140015/job/150124207950) shows 1093 tests, 1092 PASS plus one inherited skip; all eight new focused tests pass, C marker observed. Functional [push RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48825124022) and other checks initially pending at inspection. Actual vendor compiler/BL31 not available to assistant.

## Next native gate

[BL31-only diagnostic native runner](../scripts/m08_application_control_snapshot_native.py) replays exact accepted physical profile, package and older baseline admission and all consumed guard bytes. All 130 prior physical source inputs checked against owner and current Git; pin four Phase 1A source/test inputs and six new files (140 total). Recreate exact vendor checkout and effective baseline TF-A sources; replace only service and pm_ipi.c and add accountant/snapshot headers; binding, boot payloads, PMU/FSBL/PL/Linux unchanged. Builds BL31 only, records actual build logs/ELF/map/disassembly, validates RX/RW LOAD bounds, exact original linked boot table and descriptor, diagnostic format and symbol, records actual machine-word delta and new staging addresses/bytes. Do not require identical instruction words for intentional instrumentation changes; independently review actual changed instructions and memory layout before any loader. Geometry may change and must not be forced into old staging extents. No loader, XSDB, hardware or guard creation. Preserve incomplete receipt if any failure. No repeat of accepted Linux/PL or previous trials.

Board off; after new exact CI and owner focused source tests pass:

```bash
python3 -m unittest discover -s tests -p 'test_m08_application_control_snapshot*.py' -v
BASE="$HOME/Thesis_Evidence/M08"
PACK="$BASE/m08_application_track_a_profile_pack_HMKEAgln/original_track_a_profile_pack.tar.gz"
SRC="$(mktemp -d "$BASE/m08_control_snapshot_source_XXXXXXXX")"
python3 scripts/m08_application_control_snapshot.py --archive "$PACK" --out "$SRC/generated"
cat "$SRC/generated/manifest.json"
command -v git make aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objdump
OUT="$(mktemp -d "$BASE/m08_control_snapshot_bl31_XXXXXXXX")"
python3 scripts/m08_application_control_snapshot_native.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_control_snapshot_bl31.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```

Expected eight tests OK, source-only marker, then M08_CONTROL_SNAPSHOT_BL31_REVIEW_ONLY if actual native build succeeds. Share original_control_snapshot_bl31.tar.gz even on failure; preserve workspace, do not repeat successful compile if reviewer refuses. No hardware access. Next independent review of actual native ELF, exact new loader/staging and bounded UART gate (existing 524288 B cap, original 448691 B observed, four extra lines); distinct package/physical launcher and guard after acceptance. Then analyze measured internal control times and choose Phase 2 first optimization under initialization-qualified protection constraints. No speedup yet.
