# M08 application-capability pivot (2026-12-02)

Owner requests prioritize comparable digital twin workloads over instrumentation-only development. Test4 accepted and immutable; no repeat. M08.5 continues with host-assisted application inference (Option A), combined M08.6–7 then FPGA synaptic/event processing (Option B), matched comparison and practical measurements. M09 analysis. Preserve original scientific questions; defer detailed synthetic 32-neuron timing sweep. Retain native/one-shot safety and basic correctness. No merge or new milestone.

## Exact target and boundary

Frozen Loihi v3 Track A (P06_TRACK_A_SOFTWARE_BENCHMARK_FREEZE.json, P08_B1_MATCHED_TRACK_A_LATENCY_CONTRACT.md): 784→32→10, 42 compartments, 25,408 stored synapses, 25 injection ticks and one drain, signed24 current/voltage, strict > threshold, full decay 4096, delayed hidden→output events. Frozen checkpoint/effective weight hashes, original TRAIN-derived 1024 pixel pool and independent P06 oracle; no retraining/test set. Track B follows 784→1000→10, 1010 compartments, 26 ticks, existing 1024 physical twin baseline. Compare same model across architectures, not A vs B speedup. v3 frozen. NxTF v2 4218/338880/100 later stretch.

Option A: CPU generates ordered weighted currents using actual prior FPGA spikes; PL updates paged state and emits spikes. No precomputed future recurrent currents or golden outputs loaded. Option B: same state format/engine, move axon-indexed weights and event accumulation to PL, preserve tick barriers. First compact Track A physical, then extend page count and allocation for Track B. 64KiB cannot hold 25,408 signed32 weights alone (101,632B); even compact CSR needs capacity review. Expand allocation/protection only with separate native validation. Signed16 M6NF fixed page/ticks/edges cannot load this model. Reuse bus transport and ownership, generalize slot bounds/ABI, distinct versioned signed24 compute path. Current reference unchanged.

## First source increment

Independent PC application model, 256B NPA1 candidate page (32B header, seven 32B records, six pages Track A); full state, parameters, spike counts, signed64 input sum; v3 rounding, saturation, strict threshold and refractory, page-order invariance. Host dense and event CSR alternatives share model and tick barrier. Tests compare all synthetic tick traces to unchanged v3 independent oracle, then optional user-local exact checkpoint and first frozen image comparison. No hardware implementation or actual checkpoint executed here. Next implement real signed24 RTL and versioned state/command contract, then native integration. Prior instrumentation CI failed one assertion after STOP, all original numerical checks passed; deferred monitor test moved to pre-STOP snapshot, pending CI. No accepted bit change. Do not claim timing or physical MNIST yet.

Local source test from v1:
```bash
python3 -m unittest discover -s tests -p 'test_m08_application_model.py' -v
```
Original checkpoint/pixel comparison using existing v3 environment and files only:
```bash
source ~/Git/Thesis/.venv-p08/bin/activate
python3 scripts/m08_application_track_a.py --checkpoint ../../Loihi_Digital_Twin/v3/artifacts/p06_a3_candidate_seed20261013 --pixels "$HOME/Thesis_Evidence/p08_a3_2_stage1024_20261019T003150Z/p07_a4_pixels_raw.bin"
```
Expected TRACK_A_TWO_MODES_PC_PARITY_ONLY. If local artifacts differ or are absent, stop; do not regenerate or retrain.

## Owner-approved numbered work checkpoints

See authoritative roadmap table M08.5.1–5, M08.6.1–4, M08.7, M09. Prior exact source revision 643c86abd5f7df3be78f868f6824374f104a111f all 18 workflows PASS, PR real RTL job 144026426622 ran 905 tests (one skipped) including all three application-model and three repaired measurement tests. Original frozen checkpoint not present in connected repo; owner-local comparison remains pending.

M08.5.2: new standalone m08_application_lif24 and m08_application_page24, fixed Track A NPA1 page/tick range, seven rows with one shared arithmetic unit, 65-bit initial signed sum, exact round-away decay, strict threshold, refractory, pre-decay current and saturating state. Page start latches raw input and seven signed64 received currents, all updates private until complete, sticky failure on malformed header/record or overlapping start. No AXI/DMA/board authority; future integration must supply actual prior PL spikes and versioned bounded current ingress. New real Icarus test uses 96 boundary/random pages plus 156 full synthetic 26-tick Track A pages (252 pages = 1764 neuron updates), independent unchanged P06 scalar oracle, plus invalid late row, stale tick, bad decay and overlap. Full synthetic frame expected pages generated from reference states; this is isolated RTL page differential, not a closed-loop physical scheduler. Pending actual CI. Run from v1: python3 -m unittest discover -s tests -p 'test_m08_application*.py' -v. No need to run deferred measurement extractor.
