# M08.5.5 — Track B original-input admission and scaled source regression

**2026-12-14 | Functional revision:** `615a7d170fd1a30075148cf12fba7467d1882908` | PR #95, existing active branch. Source-only increment; no vendor or physical authorization.

## Decision and implementation

Follow the [approved sequence](M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md) and [comparison contract](APPLICATION_ARCHITECTURE_AND_COMPARISON_CONTRACT.md). The general native runtime, provider and paged transport can express hidden1000; the accepted compact packed top/binding cannot. Choose general NAP1 eight-lane paging first, rather than silently scaling a one-page packed result. Keep Track A accepted source and frozen twin untouched.

[Admission/export tool](../scripts/m08_application_track_b_source.py) checks the original B2.4 manifest byte and canonical digests, original checkpoint, original effective signed24 matrices (independent digest of exported weights), and original 33-asset freeze verification. The full original 1024 TRAIN-derived raw pool and scalar report must match immutable whole-file SHA pins; all 1024 rows are checked for canonical index order, pixel SHA, row ledger, 26 barriers, 1010 compartments, output counts and tie-resolved prediction. Pins are in the source, drawn from the [B2.4 freeze](../../../Loihi_Digital_Twin/v3/docs/P06_B2_4_FROZEN_TRAINED_CHECKPOINT_AND_DDR.md), [B4.5 quantitative closeout](../../../Loihi_Digital_Twin/v3/docs/P08_B45_FULL1024_QUANTITATIVE_CLOSEOUT_AND_B46_HANDOFF_2026_11_05.md) and original full1024 oracle contract. The scalar oracle is comparison-only, never an input to the device. No TEST access.

Host.Network admits the zero-initial-state full-decay parameters and signed24 weights. Each tick's sum over distinct active axons lies between the sum of negative and sum of positive row weights; the tool calculates actual model extrema and checks signed64 capacity. Even the worst signed24 fan-ins of 784 and 1000 have absolute sums at most 784*2^23 and 1000*2^23, far below signed64 capacity. This proves arithmetic headroom, not actual trained-model parity. Selected inputs and weights/parameters produce a workload header and JSON manifest with physical_authorized=false and trained_rtl_parity=false. No native package or binding is emitted.

| General paged geometry | Derived value |
| --- | ---: |
| Neurons / lanes | 1010 / 8 |
| Groups / final valid lanes | 127 / 2 |
| Config fragments per full group / actual config pages | 2 / 253 |
| Input slots / result slots | 254 / 127 |
| Window bytes | 97,536 |
| Commands / read bursts / write bursts per frame | 27 / 6,984 / 3,429 |
| Accounted AXI bytes per frame | 2,665,728 |
| Full1024 accounted bytes (fits uint32) | 2,729,705,472 |
| Weight bytes / record bytes / raw full pool bytes | 3,176,000 / 32,320 / 802,816 |

Derived source accounting only, not physical measured traffic, memory allocation, throughput, or latency. Native mapping, image size, deadline, permissions, clock/timing/DRC and physical scope still require separate review. Trace-on is for selected parity, trace-off is baseline candidate. No inference of speedup from compact Track A.

## Regression and actual verification

[New tests](../tests/test_m08_application_track_b_source.py) add pinned-file and full-population structural mutation checks, scaled arithmetic/page geometry, actual existing C runtime + Icarus RTL at hidden1000/lanes8 (two synthetic trace-off frames including reset to zero and one trace-on frame), and eight scaled fault-backend cases (identity, geometry, window, token, padding, counter, revoke, timeout) with no publication and sticky failure. The real RTL path checks independent scalar state/counts/prediction, input headers/currents, group results and bus accounting. Fault-injection backend is not RTL or hardware fault evidence. The opt-in owner test replaces only the network fixture with the genuine admitted model and adds comparison against original archive counts/predictions; the same actual C/RTL and independent scalar harness remains.

Both exact-functional-revision real C/RTL jobs [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49319506186/job/151758498077) and [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49319536724/job/151758607039) completed successfully. Inspected actual logs: each ran 1163 tests, 1161 passed, two skips (one inherited, one owner-only). All five new runnable tests passed. Trace-on: one frame, 26 ticks, 26260 updates, 2665728 accounted AXI bytes; trace-off: two frames, 52 ticks, 52520 updates, 5331456 accounted AXI bytes; combined 78 ticks, 78780 updates, 7997184 bytes. Both cases reported 25000 routed hidden events. At latest functional-SHA poll 16/18 workflows succeeded; two M08 read-only entry workflows still in progress, no observed failures. Local assistant checkout/simulator unavailable; no local pass claimed. Original trained freeze, pool and oracle owner-local and unavailable here; positive exact-trained admission and parity NOT RUN. Native and physical NOT RUN. Preserve all earlier accepted evidence.

## Follow-up: correct the frozen effective-weight digest serialization

Functional revision `31b94ab8d76563c1ec13c0176015da2bbf98aa0b` (parent `d04b4940d1905d735d60347a581663879ee75d8d`). Reviewed the actual frozen [B2.1 reference implementation](../../../Loihi_Digital_Twin/v3/src/loihi_twin_v2/p06_b21_training_foundation.py) and B2.2/B2.4 loaders without altering them. The original accelerator-side `weight_digest()` emitted the LE16 tag length followed by row-major signed LE32 weights, but accidentally omitted the tag bytes themselves. The frozen reference includes both the length and actual ASCII `B2.1/{label}/{shape}` tag. This is an admission-identity serialization error, not a change in weights, neural arithmetic, transport or model behavior. The original owner-only path was skipped in CI; the earlier runnable tests did not exercise this digest. Do not weaken the pinned original weight SHA or substitute a new trained checkpoint.

Corrected the accelerator function to emit the actual tag immediately after its length. Added `AdmissionTests.test_frozen_weight_digest_known_answer` with an independent fixed vector including the signed24 endpoints, negative and zero values, and both layer tags. Also checks a same-byte matrix reshape (identical tag length, different actual dimensions) and changed weight sign. The expected SHA is `f71c805ac267f91ee3c8943474bd967a542ea9d76971d620a861fc01d64ff7c4`. An isolated Python reproduction of the old and corrected function bodies against explicit literal reference bytes was executed: old SHA `d33f27617110ce4b2738a5c5477e850da1a21f8896e5cfd19198c4be8198088c` mismatched; old same-byte reshape collided; corrected SHA matched and corrected reshape differed. This is a targeted serialization experiment, not execution of the repository test suite or original trained-model admission.

Final CI for the preceding functional revision `615a7d170fd1a30075148cf12fba7467d1882908` is now observed **18/18 success**, including both previously pending M08 entry workflows. Actual earlier push log confirmed Icarus 12.0 and 1161 passed/2 skipped. The corrected source requires its own new exact-head CI; results not yet observed at checkpoint preparation. The owner's frozen B2.4 checkpoint, pixel pool and oracle are not available in the assistant environment (no repository checkout or Icarus); no owner trained pass claimed. Existing synthetic RTL and physical acceptance remain scoped to their original revisions. No new vendor or board action.

## Owner-local verification (new work only)

Run on current branch with existing Python environment (PyTorch for original checkpoint), C compiler and Icarus. Keep KV260 off. Do not change or regenerate original assets to make a pin pass.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v cc
command -v iverilog
command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_source.py' -v
```

Expected after digest correction: six passing tests and one intentional owner-assets skip. Stop on failure. To check the original model, locate the existing P08-A matched raw pool (do not create a replacement):

```bash
export M08_TRACK_B_FROZEN="$HOME/Git/Thesis/Loihi_Digital_Twin/v3/artifacts/p06_b24_frozen_1000"
export M08_TRACK_B_ORACLE="$HOME/Thesis_Evidence/p08_b4_1_full1024_scalar_20261102T143900Z.json"
find "$HOME/Thesis_Evidence" "$HOME/Git/Thesis/Loihi_Digital_Twin/v3/artifacts" -type f -name p07_a4_pixels_raw.bin -print
read -r -p "Exact original p07_a4_pixels_raw.bin path: " M08_TRACK_B_PIXELS
export M08_TRACK_B_PIXELS
sha256sum "$M08_TRACK_B_PIXELS" "$M08_TRACK_B_ORACLE"
OUT="$HOME/Thesis_Evidence/M08/m08_track_b_source_$(date -u +%Y%m%dT%H%M%SZ)"
python3 scripts/m08_application_track_b_source.py --frozen "$M08_TRACK_B_FROZEN" --pixels "$M08_TRACK_B_PIXELS" --oracle "$M08_TRACK_B_ORACLE" --out "$OUT" --frames 3
cat "$OUT/workload.json"
PYTHONPATH="$PWD/tests:$PWD/src" M08_TRACK_B_OWNER=1 M08_TRACK_B_FRAMES=1 M08_TRACK_B_TRACE=1 python3 -m unittest -v test_m08_application_track_b_source.TrackBNativeTests.test_owner_frozen
PYTHONPATH="$PWD/tests:$PWD/src" M08_TRACK_B_OWNER=1 M08_TRACK_B_FRAMES=3 M08_TRACK_B_TRACE=0 python3 -m unittest -v test_m08_application_track_b_source.TrackBNativeTests.test_owner_frozen
```

Pool pin `739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e`; oracle pin `7e564d188651aeabdc284328ea65705bcb0b5571468b9f70d5dcacaa3f5493b8`. If originals are elsewhere use their actual paths. Expected markers (not observed): M08_TRACK_B_ORIGINAL_SOURCE_ADMISSION_PASS=1 PHYSICAL_AUTHORIZED=0, then M08_TRACK_B_OWNER_REAL_C_RTL_PARITY_PASS frames=1 trace=1 and frames=3 trace=0. Share JSON and test output or first failure. Do not send model bytes unless needed. Do not execute a native launcher.

## Next boundary

Review exact trained results and CI, then develop distinct scaled top/binding/source-side native admission with memory and deadline audit, before any vendor or board gate. Preserve the nine consumed guards, all 96 lifetime exchanges, and sealed TEST. No merge or branch transition. Later compare first1023 ordinary frames and separately trace ordinal1023 against the optimized frozen twin; all1024 numerical frames required. Phase 3 lifetime study and M08.6 PL synaptic processing follow the scaled baseline.
