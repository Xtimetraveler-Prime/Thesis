# M08.5 — v4 complete diagnostic, local-capture transport refinement (2026-11-29 local)

> **Superseded next-step instructions:** v5 full native diagnostic completed but timing failed. See [v5 result and v6 staged admission](M08_5_STAGED_ADMISSION_TIMING_REFINEMENT_2026_11_29.md); do not repeat v5.

## Original v4 result — preserve, do not rerun
Owner evidence path ~/Thesis_Evidence/M08/m08_m085_pipelined_integrated_v4_20261130T021249Z_fC3jFrPE, exact code ea7425d7d8dc998997bc383c316f2babf457fe97. Uploaded archive original_pipelined_integrated_v4_route.tar.gz SHA-256 e95cc0cba8efa8378a57d820908bc81d1e60e468039fcde189d77b83149a3fd9, original ledger b3455ba35d2d3690b5fb83a0a3a34bfaf9f024a0d481bc37860a154df89a8d71. Independently verified safe unique archive paths, exact file set and all 46/46 file hashes including actual 11,639,470-byte routed DCP SHA 6debb0d182d195f437fe894d79d58d3982ef5348764814e23efdc71e60f89dae; all 17/17 archived source/script Git blobs match exact owner revision. Vivado exit 0, actual implementation status route_design Complete, Failed Timing!, wait return 0, progress 100%, completion marker present. Full native diagnostic now collected; NOT timing pass or physical release.

| STA metric | v2 | v4 |
|---|---:|---:|
| PL0 WNS ns | -1.053 | -1.513 |
| PL0 TNS ns | -3336.163 | -2918.025 |
| PL0 setup failing endpoints | 8152 | 2052 |
| Global WNS ns | -3.819 | -4.501 |
| Global TNS ns | -12110.706 | -6491.946 |
| Global setup failing endpoints | 10544 | 6749 |
| Hold failures | 0 | 0 |
| Routed nets | 22527/22527 | 21760/21760 |
| Routing errors | 0 | 0 |

Native v4 routed resource count 11676 LUT / 15506 FF (not directly comparable to v2 synth utilization); retained neural 1460, bank 304, bounded engine 6141, observer 446 and bridge 11149 registers (nested hierarchy, not additive). 30/30 reported worst PL0 register setup paths from control_plane/aw_pending_reg to engine/write_page_q_reg CE; worst 11.110 ns data path, 1.519 logic and 9.591 routing. Prior bridge snapshot CE bottleneck displaced, but worst slack worse. Symbolic→PL0 -2.564 ns, PL0→symbolic -3.717, symbolic→symbolic -4.501 (symbolic_resetn to retained_closed). NSTD-1 and UCIO-1 for ten symbolic ports remain; TIMING-16 report limit 1000, no unclocked/unconstrained internal endpoints/loops reported. CDC report empty of detailed checks; not physical CDC proof. No live PS, kernel binding, physical DDR or bitstream.

## Separate v5 candidate — local payload capture
Keep v4 registered word snapshot intact. New source hierarchy local_capture, with two functional edits only:
- Page candidate privately samples staged_write_page on each guard-idle edge; accepted guard edge captures exact caller payload; guard_busy holds it through forward edge. Rejected or idle samples are not commands.
- Retained AXI engine privately samples write_page_q whenever its local FSM is IDLE. Same accepted edge freezes exact payload through AW/W/B (or AR/R). Raw owner/lease/fault/request/reset logic no longer directly drives wide write-buffer enables. No extra command or transfer cycles intentionally introduced. Payload on invalid AXI W cycles is not specified; presented W remains stable and exact.
- Consolidate read_staging and duplicate read_page into one beat-written private buffer, exposed as zero when narrow read_page_valid_q is false. All sixteen accepted RID=0 beats (last requires RLAST) overwrite storage before successful publication. A malformed/aborted read can update private storage but cannot publish or count a useful result. Clear only validity at original accepted-request/fault/cold-reset events. Successful final beat and useful completion are still same edge; no new latency. Cold reset during outstanding obligations remains prohibited.
- No modifications to original admission checks, bus address construction, FSM transitions, obligation retention, response ID validation, timeout, fault/STOP isolation, neural arithmetic, aperture, control ABI, PS topology or target/constraints. No delayed permission, timing exceptions or physical authorization. Private idle sampling may cost switching activity; no measured power or performance claim. Keep old source and native artifacts immutable.

New tests reuse original bounded transport suite with two extra scenarios (distinct back-to-back read pages, zero on partial/invalid/fault; mutable write inputs during AW/W/B), plus original full 75-command 512-check and 12 integration cases from v4. Exact native v5 timing/area unmeasured, symbolic reset paths may remain. Source CI pending at commit. Next compare internal/global paths at same 100MHz; only then proceed to protected kernel/PS authority and bounded physical DDR transfer. No board operations.

## Owner commands
```bash
cd ~/Git/Thesis
git status --short
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --format='%H%n%s'
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_local_capture*.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
```
After tests pass:
```bash
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
bash scripts/run_m08_m085_local_capture_integrated_v5_pc.sh
```
On success or failure, use exact M085_LOCAL_CAPTURE_INTEGRATED_V5_EVIDENCE_DIR:
```bash
read -r -p 'Exact v5 evidence directory: ' D
(cd "$D" && sha256sum -c 99_evidence_sha256.txt)
python3 -B scripts/m08_m085_local_capture_integrated_v5_review.py "$D"
A=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_local_capture_integrated_v5_archive_XXXXXXXX")
tar -czf "$A/original_local_capture_integrated_v5_route.tar.gz" --exclude='./project' -C "$D" .
sha256sum "$A/original_local_capture_integrated_v5_route.tar.gz"
printf 'Upload %s\n' "$A/original_local_capture_integrated_v5_route.tar.gz"
```
Do not repeat v1-v4 or accepted CPU allocation. No programming, reboot, DT changes, DMA, or merge.
