# M08.6.1A — axon-major lossless weight representation

2026-12-15 | parent `721f43e0dc39fd0fe346684d3e0bdee087131d3c`. Phase 3D.1 owner three ratios PASS, exact CI 17/17, [M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49585248424/job/152687316685) 1301/1304 M08, 2187/2190 full discovery (3 skipped each), 40 M07. Owner Phase 3E report confirms 43 predicates, 48 actions, 4128 logical baseline denials and counterfactual admissions, 96 retained, zero authorized removals. Exact Phase 3E C/CI pending at inspection; do not claim its execution. Decision: retain all 96 exchanges, do not pursue Phase 3F native optimization, begin Option B offline in existing branch/PR; Phase 3 formal closeout subject to pending C regression. No merge or new branch.

## Actual Track B weights and design choice
Reopened independently accepted selected-trace Linux original (SHA 415acf7316723e06eb7c0973f268166ea44c0e9427b5beda7b90b3b794b8f1a6), actual effective header a2af0c79a5932bee0d13e8e2ed1dfe4f1aae27012afd5454bdbb3f8402bb7b2e. Independent extraction of 784000 input-hidden weights: min -25 max18, 720493 nonzero, per-destination extrema over arbitrary distinct active subsets -2078 to1762; 10000 hidden-readout: min -15 max12, 8878 nonzero, extrema -1849 to1237. Signed8 stores all values without quantization; signed13/12 sufficient for these sums, retain general signed24 semantics and signed64 reference. Any intermediate sum over distinct axons also lies within subset bounds. Track A actual header owner-local, not reopened this turn; no assumed precision or density. Dense axon-major row selected because Track B is ~91.9%/88.8% nonzero; even ideal unpadded CSR using uint16 destinations and signed8 weights needs 4*(sources+1)+3*nnz bytes. Zero weights preserved; no sparse neuron-update claim.

## Format
[NWB1](../src/neuromorphic_accelerator_v1/m08_option_b_weights.py) standalone version1, 64-byte LE header (magic, uint16 version/width, uint32 sources/destinations/stride/payload bytes/flags/reserved, payload SHA256). Signed LE 1/2/4-byte elements, minimal canonical width based on signed24 input bounds. Source axon contiguous row, destination order implicit, stride rounded to 16 bytes, padding zero, exact extent, digest and signed24 range checked; reject duplicate/out-of-range events, invalid geometry, malformed or noncanonical blobs. Payload digest is corruption check not trusted binding. No weights or golden results committed, no runtime/backend changes. Candidate layout aligns each layer start/end to 256 bytes within relative address arithmetic only. Track B with signed8: input stride1008, payload790272 B, output stride16, payload16000 B, combined images806400 B, aligned extents806656 B vs original3176000 B signed32. Weights alone fit existing 1 MiB numerically; remaining 241920 B does NOT prove integrated buffer/trace/ownership fit or authorize new DMA. No on-chip fit/BRAM timing claim. Track A geometry if signed8: aligned26112 B, pending actual extraction. Option B storage policy: evaluate on-chip compact Track A, streamed/cached DDR Track B in later steps; do not assume forced paging or unproved resource budget.

[Admission tool](../scripts/m08_option_b_weight_admission.py) reads exact already-accepted Track A physical and Track B Linux original bytes, finds pinned exact workload header in bounded nested accepted receipts without filesystem extraction, parses only weights (no output oracle or pixel export), emits four NWB1 files, independent dense roundtrip and 10 subset comparisons per track, report with hashes, bounds, density, CSR lower-bound comparison, alignment. Actual owner original Track A replay and new tests pending; no recapture/rebuild. [Tests](../tests/test_m08_option_b_weights.py) six cases cover known bytes, signed extremes, duplicate events, digest/padding/canonicality, full synthetic geometries and archive/parser negatives. Next M08.6.1B verify trained images, derive actual memory budget and source-to-PL read interface; then M08.6.2 RTL parallel accumulation. Preserve 96 exchanges, original population, thirteen guards and sealed TEST. No deployment.

## Owner verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_weights.py' -v
BASE="$HOME/Thesis_Evidence/M08"
A="$BASE/m08_control_phase2d2_physical_p6FJBEYL/original_control_phase2d2_physical.tar.gz"
B="$BASE/m08_track_b_selected_trace_linux_tbOIyQ2U/original_application_track_b_selected_trace_linux.tar.gz"
OUT="$(mktemp -d "$BASE/m08_option_b_weights_XXXXXXXX")"
python3 scripts/m08_option_b_weight_admission.py --track-a "$A" --track-b "$B" --out "$OUT/nwb1"
cat "$OUT/nwb1/report.json"
```

Expected six tests OK; M08_OPTION_B_WEIGHT_ADMISSION_ONLY tracks=2 layers=4 exact_roundtrip=1 KEEP_96. Upload report.json, or refusal traceback; no hardware or native work.

## Phase 3 final acceptance update

Exact Phase 3E revision `721f43e0dc39fd0fe346684d3e0bdee087131d3c` now 17/17 applicable CI PASS. [M08 PR actual job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49586073881/job/152690276146) printed `M08_PHASE3_SINGLE_OMISSION_C_PASS healthy=2 detected=192 missed=192 slots=96 tracks=2` in both M08 and full discovery; both focused tests PASS, 1303/1306 M08 and 2189/2192 full discovery (3 skips each), inherited M07 40 PASS. Together with owner report and accepted Phase 3D.1, Phase 3 study CLOSED as qualified negative optimization result, no equivalent exchange reduction established, all 96 retained. Phase 3F intentionally not pursued; no native/physical authority. M08.6.1A tests and trained replay remain separate pending evidence.

## Literature and source provenance

See the [NWB1 literature and implementation-source supplement](../../../LitReview.md#h1-nwb1--axon-major-weight-storage-exact-precision-and-memory-layout) in the root review. NWB1 is a project-local format derived from the frozen workload and existing dense/CSR model; Rhodes et al. (sPyNNaker) and Han et al. (EIE) were reviewed retrospectively as related prior art, not copied or documented as initial design inputs. The supplement also records the SHA-256 standard and previously used platform/firmware sources.

## Owner admission update

See [M08.6.1B memory and reader](M08_6_1B_MEMORY_AND_WEIGHT_READER_2026_12_15.md) for actual owner report, independently reproduced Track B image hashes, exact functional CI acceptance, and next memory budget. No deployment.
