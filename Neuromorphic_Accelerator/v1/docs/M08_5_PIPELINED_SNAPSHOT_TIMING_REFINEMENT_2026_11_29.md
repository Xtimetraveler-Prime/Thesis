# M08.5 — recovered v2 timing paths and registered snapshot refinement

> **Superseded next-step instructions:** v4 completed full native diagnostic but timing failed. See [v4 result and v5 local capture](M08_5_LOCAL_CAPTURE_TIMING_REFINEMENT_2026_11_29.md); do not repeat v4.

## Actual evidence (2026-11-29 local, preserve)
Recovery archive original_v2_recovered_native_reports.tar.gz SHA-256 bf93ce13a06c28bd9804bcacfe2e135919e5d1767ba4b9da15af948da902001d; recovery ledger SHA 0321dadf050c38c90720e36159fb35a0001c309f2b8f263714785ae478b8e685. Independently checked complete 13/13 recovery ledger/file set, original v2 ledger 4944fd3f516276315a7698cad0a6c4c6c7cf032fdb732b4c6bedb026446f7411, and original stdout/context/exit byte hashes against original ledger. Native reports were newly recovered, not covered by original v2 ledger. Routed DCP fingerprint in owner recovery metadata 098f99d45441ab1af714db482907e2895c589d000acad1b563e258c960a47929 (12564255 bytes, not uploaded; not independently checked). Native route status 22527/22527 routable nets, 0 errors, fully routed. Native DRC NSTD-1 and UCIO-1 critical warnings for ten symbolic ports, not waived. Methodology 1000 TIMING-16 warnings (report limit); check_timing loops/no_clock/unconstrained_internal_endpoints all 0. No physical signoff.

Actual final STA global WNS -3.819 ns, TNS -12110.706 ns, 10544 setup failing / 47424 total endpoints; WHS 0.000 ns, THS 0, zero hold failures. PL0 same-clock WNS -1.053 ns, TNS -3336.163 ns, 8152/42640 setup failing endpoints, WHS 0.000. All ten reported worst internal setup paths from control_plane/s_axi_bvalid_reg/C to neural/bridge/page_snapshot_reg[*]/CE. Worst 15 LUT levels, 10.666 ns data delay, logic 1.637 ns and route 9.029 ns (84.652%). Symbolic reset input fanout 4817. Symbolic→PL0 -2.008 ns (10543 failing endpoints); PL0→symbolic -3.133 ns (1); symbolic→symbolic -3.819 ns (1, symbolic_resetn to symbolic_retained_closed). Endpoint groups overlap. Do not infer pure compute fmax or physical I/O constraints from the symbolic paths.

## Implementation
Separate pipelined fixed-aperture bridge, shell, managed candidate and literal route top. Original v2 RTL and all earlier results unchanged. Split the wide private page_snapshot update into registered 64-bit one-hot word write mask and 32-bit write data. Only those registers feed the private snapshot write; no direct combinational fault/control/reset gating of 2048 snapshot FF enables. LOAD after validated read ACK captures one word per cycle from stable retained engine read_page, explicit final flush before BANK_BEGIN. SAVE reads actual bank words and stages each into the same private pipeline; explicit last-word flush before header validation. Existing full LOAD bank write/readback, SAVE DDR write/readback comparison, fixed aperture guard, retained transport/observer, control ABI and LIF engine untouched. An already scheduled private write may complete on the fault/reset edge, but cannot authorize an operation, publish completion, clear dirty state or expose new work. No new writes scheduled after fault; all words overwritten before future valid use. No authority propagation delayed, no time exceptions or relaxed target. Expected extra per-triplet controller state cycles: 65 LOAD + 1 SAVE (25 triplets = 1650 cycles at nominal 100MHz, 16.5 us state-cycle overhead, not measured wall time or physical performance). New actual simulation includes original independent oracle, original stop/reset/owner-loss/corruption/wrong-lease cases, additional revoke at pending private LOAD/SAVE write and exact 3200 one-hot word commits for full workload. Source tests and CI pending at code commit.

New v4 integrated route-only workflow uses corrected v3 checkpoint/report collection, same 100 MHz and same symbolic I/O assumptions, no board/bitstream, no changes to fixed address or PS/SmartConnect topology. Adds pipelined bridge hierarchy retention and identifies exact snapshot architecture in receipt. Symbolic control paths may remain failing; do not claim timing closure until native result. No changes to real admission/lifetime contract.

## Owner commands (workstation only)
```bash
cd ~/Git/Thesis
git status --short
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --format='%H%n%s'
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_pipelined_route_top.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
```
After tests pass:
```bash
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
bash scripts/run_m08_m085_pipelined_integrated_v4_pc.sh
```
Record M085_PIPELINED_INTEGRATED_V4_EVIDENCE_DIR; completion marker means reports collected, not necessarily nonnegative slack. On success or failure:
```bash
read -r -p 'Exact v4 evidence directory: ' D
(cd "$D" && sha256sum -c 99_evidence_sha256.txt)
python3 -B scripts/m08_m085_pipelined_integrated_v4_review.py "$D"
A=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_pipelined_integrated_v4_archive_XXXXXXXX")
tar -czf "$A/original_pipelined_integrated_v4_route.tar.gz" --exclude='./project' -C "$D" .
sha256sum "$A/original_pipelined_integrated_v4_route.tar.gz"
printf 'Upload %s\n' "$A/original_pipelined_integrated_v4_route.tar.gz"
```
No v1/v2/v3 repeats. If v4 fails preserve complete original evidence. Next compare actual same-clock and global endpoints, refine remaining paths, then actual protected kernel/PS ownership adapter, live HP0/AFI and bounded physical pattern test before physical inference. CPU-only allocation accepted and must not be repeated. No board programming, reboot, DT changes, DMA or merge.
