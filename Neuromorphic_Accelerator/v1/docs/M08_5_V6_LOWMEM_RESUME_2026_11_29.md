# M08.5 — v6 interrupted routing and low-memory restart (2026-11-29 local)

Original owner run `~/Thesis_Evidence/M08/m08_m085_staged_admission_integrated_v6_20261130T035629Z_z0EuKuit`, exact v6 source 00011a06a118e637debe417498d4f1a163a02422. Original failed archive SHA e8867d913513a9d72b73c6e9d66259bc6cfddd19a867bd39a592658809270343 (25 files); internal logs archive ec28976ad0b5c0b157e7418b324b3e71cf8545a21b253670e66935668a348c08 (24 files). Independently read safe unique archive members, hashed all 25 original files, matched 15/15 source snapshot Git blobs to v6 tree. Original final ledger, exit status, context, builder/runner snapshots absent because interrupted; no retrospective ledger created. Native impl runme.log SHA 55eec4d8cd0587134c301a28417a9738a7b5f9d9cd1749206fe7edc5353c024f. Actual synthesis, opt, place and phys_opt completed; original log records generated physopt DCP. Owner reports memory exhaustion. Routing used up to 4 CPUs, initial route peak 10500.395 MB and free physical 167 MB; terminated during phase 5.1 after overlap count reached 0, no route completion or final STA. No kernel OOM record supplied; intermediate WNS/TNS are not final acceptance. Owner listing reports 8405066-byte physopt DCP; DCP not supplied or independently validated. Preserve original directory unchanged.

New separate low-memory restart workflow: use exact original physopt checkpoint, not rerun synthesis/place, no project manager or launch_runs. One standalone native Vivado process and general.maxThreads=2 (or 1 for tighter memory), applied and read back before opening a checkpoint copy. Original route_design default command and original timing constraints retained. New Python runner checks all 25 original pinned hashes and the separate impl log pin, original source snapshots against current repository, checkpoint size and before/after hash, and copies original files plus checkpoint to new evidence directory. Input DCP hash newly observed, not part of original ledger. Tcl checks part, top, 100MHz PL0 and symbolic clock, retained hierarchy, saves routed checkpoint before extensive reporting. Report actual global/internal setup/hold, DRC/CDC/methodology, route status and resource utilization. New ledger only for new receipt after normal subprocess return, records child max RSS and pre/post meminfo; work directory excluded from ledger/archive. If entire machine or wrapper killed, preserve incomplete receipt, no fabricated ledger. No guarantee thread reduction prevents memory failure. No RTL/strategy/clock constraints changed; reopening checkpoint and reduced threads may change routing result, label as distinct recovery experiment. No bitstream, hardware, physical DMA or merge. Source-only tests; native replay owner-pending.

## Owner commands
```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --format='%H%n%s'
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_v6_lowmem_resume.py' -v
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
free -h
swapon --show
pgrep -af vivado || true
python3 -B scripts/m08_m085_v6_lowmem_resume.py --threads 2
```
Close other Vivado runs and large applications first. If insufficient memory again, preserve evidence and discuss 1 thread/swap before retry. Use exact M085_V6_LOWMEM_EVIDENCE_DIR:
```bash
read -r -p 'Exact low-memory evidence directory: ' D
if [ -f "$D/99_evidence_sha256.txt" ]; then
  (cd "$D" && sha256sum -c 99_evidence_sha256.txt)
  python3 -B scripts/m08_m085_v6_lowmem_resume.py --review "$D"
fi
A=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_v6_lowmem_archive_XXXXXXXX")
tar -czf "$A/original_v6_lowmem_route.tar.gz" --exclude='./work' -C "$D" .
sha256sum "$A/original_v6_lowmem_route.tar.gz"
echo "$A/original_v6_lowmem_route.tar.gz"
```
Upload success or failure. If original pin/checkpoint check rejects, send exact error; do not repair original. No board action.
