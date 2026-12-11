# M08.5 — v5 native result and staged admission v6 (2026-11-29 local)

## Immutable original v5 evidence
Owner directory ~/Thesis_Evidence/M08/m08_m085_local_capture_integrated_v5_20261130T031033Z_9vuS2b32, exact code 9c52a74f8016f90894bc2f78a47e467bd8e36c2d; v5 exact SHA CI 18/18 success, both real RTL jobs 709/709 tests. Uploaded original_local_capture_integrated_v5_route.tar.gz (10,705,939 bytes), SHA-256 e47ce224b37d8d1565aa254bc81f2328b9706829c8a1eb53ea3c2c91024bdfd0. Ledger SHA 6f6ced7dd0fdf83c84f2bb58b40f77d34cd4f3363e6aec6932f754153b952b9d; 46/46 file hashes independently verified, safe normalized unique members, exact file set; actual 10,677,364-byte routed DCP SHA 618d1b4bff2c8f8ade6242674d303674e3e4d32313517a9cd20b745887787730. All 17/17 archived script/source Git object hashes independently matched exact revision tree. Native Vivado 2025.2 exit 0; implementation STATUS route_design Complete, Failed Timing!, progress 100%, wait return 0. Fully routed 21922/21922 routable nets, 0 routing errors. Diagnostic complete, not timing pass or deployable.

| Metric | v2 | v4 | v5 |
|---|---:|---:|---:|
| PL0 WNS ns | -1.053 | -1.513 | -1.588 |
| PL0 TNS ns | -3336.163 | -2918.025 | -722.151 |
| PL0 failing endpoints | 8152 | 2052 | 1030 |
| PL0 WHS ns | 0.000 | 0.000 | +0.012 |
| Global WNS ns | -3.819 | -4.501 | -5.713 |
| Global TNS ns | -12110.706 | -6491.946 | -2696.308 |
| Global failing endpoints | 10544 | 6749 | 1372 |
| Global WHS ns | 0.000 | 0.000 | 0.000 |
| Hold failing endpoints | 0 | 0 | 0 |
| Routed LUTs | not recovered | 11676 | 10244 |
| Routed FFs | not recovered | 15506 | 13587 |

Native v5 retained register counts: neural 1460, bank 304, local-capture engine 4202, observer 446, bridge 9231 (hierarchies nested, not additive). All 30 worst internal setup paths originate at control_sc s00_ar_node data_reg[115]/C, via s_axi_araddr[6] and control/lease/idle chain. Destinations: 16 admission forward_addr CE, 11 wait_count R, 3 forward_tick CE. Worst 11.263 ns total, 1.789 logic, 9.474 routing (84.117%), 16 LUT levels. V4 wide write_page_q CE bottleneck displaced; lower resource count and aggregate slack, but WNS not closed. Symbolic→PL0 -3.202 ns (1370 failing endpoints), PL0→symbolic -4.423 ns (1), symbolic→symbolic -5.713 ns (1, resetn→retained_closed); groups overlap. Symbolic reset fanout 2759 on worst path. No missing clocks, unconstrained internal endpoints or loops in check_timing; DRC NSTD-1 and UCIO-1 unassigned symbolic ports remain unwaived. CDC report has no detailed checks, not physical CDC clearance. No native replay, board access, bitstream or physical DDR.

## V6 candidate
Separate staged_page_admission and renamed connecting hierarchy; old v5 sources unchanged. Only new admission logic changes functionality, unchanged v5 local-capture transport engine and original lease fence/ABI/observer/neural engine. IDLE samples private request address, size, direction, page, tick and effective window using only local state; VALIDATE checks immutable captured metadata including 49-bit bounds, alignment, exact 256 bytes, page/tick limits, 65-bit exclusive end (fixed addition valid only with independent size check). LAUNCH token qualified combinationally by **current** reset, live owner, compute/bank idle, exact unchanged runtime window, no rearmed request, no orphan response. No permission registered and reused after revocation. WAIT_RESPONSE retains original good completion and sticky fault semantics; changed live window or stray rvalid without done additionally fail closed. The retained engine remains responsible for any already presented obligations; no delayed permission, fabricated drain or cancellation. Timeout has local-state-only narrow saturating counter, counts launch and wait edges; configurations with MAX_WAIT<2 now deny rather than risk launch at immediate timeout. Private metadata outputs while not forwarding are nonauthoritative; completion outputs still precise and qualified. v5 staged write payload held by busy from capture through launch. Expected one additional clock per underlying page transfer (75 cycles, 0.75 us nominal at 100MHz for 25 LOAD+SAVE+readback triplets; calculated not measured). The new counter does not extend the post-launch timeout window.

Native v6 builder preserves PS topology, fixed 0x7fef0000 aperture, symbolic I/O constraints, 100MHz target and v3 checkpoint-reporting guard. Adds positive-register retention of staged admission and exact receipt architecture marker. Source tests: original 19 admission cases adapted to explicit latency, 10 stage/metadata races and exact timeout case; 16 integrated real RTL scenarios including all previous oracle/interruptions, four new prelaunch LOAD/SAVE revocations and 75 qualified launch count. Native timing unmeasured; tests/CI pending at source commit. Symbolic reset/authority still separate deployment blockers; no timing exception, I/O waiver or frequency reduction. No physical action.

## Exact owner verification
```bash
cd ~/Git/Thesis
git status --short
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --format='%H%n%s'
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_staged*.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
```
After tests pass:
```bash
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
bash scripts/run_m08_m085_staged_admission_integrated_v6_pc.sh
```
Use exact M085_STAGED_ADMISSION_INTEGRATED_V6_EVIDENCE_DIR, including on failure:
```bash
read -r -p 'Exact v6 evidence directory: ' D
(cd "$D" && sha256sum -c 99_evidence_sha256.txt)
python3 -B scripts/m08_m085_staged_admission_integrated_v6_review.py "$D"
A=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_staged_admission_integrated_v6_archive_XXXXXXXX")
tar -czf "$A/original_staged_admission_integrated_v6_route.tar.gz" --exclude='./project' -C "$D" .
sha256sum "$A/original_staged_admission_integrated_v6_route.tar.gz"
printf 'Upload %s\n' "$A/original_staged_admission_integrated_v6_route.tar.gz"
```
Do not repeat v1-v5 or accepted CPU-only allocation. Preserve original receipts. Next: compare path endpoint migration and same-clock/global setup, choose next refinement using actual reports. Protected kernel ownership, physical HP0/AFI map, actual reset/authority and bounded DDR-transfer gate still open. No board programming, reboot, DT modification, DMA or merge.
