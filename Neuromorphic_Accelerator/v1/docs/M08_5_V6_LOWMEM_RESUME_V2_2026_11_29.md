# M08.5 — low-memory v6 restart preflight correction

## Actual owner result: no route attempted
Original recovery directory ~/Thesis_Evidence/M08/m08_m085_v6_lowmem_ud9icbbt, runner revision e40a7b66ccff0dc94ea85f76a7d8bc249282d3b3, original source revision 00011a06a118e637debe417498d4f1a163a02422. Uploaded original_v6_lowmem_route.tar.gz SHA f81219132be22cd547da6074c1a2a268db3c206cfc41fc6d43ff3161a372a7bc (8310246 bytes); ledger SHA 1bda3c6f5ed102d3efe3bbe6e694da7d1d9bb81dd24f0b7d194b7934b7c1d019; 37/37 entries and complete file set verified. Archived Tcl and Python Git blobs match exact original runner 94b3877e766541a97f8e211c8b805c39b1aa2f22 and 93b77d60dd59f60b41d2110caa1d3c4fd2e8be8b. Original lowmem code CI 18/18 success. Native thread cap readback 2, checkpoint open completed (34 s elapsed, peak 3375.152 MB, free physical 5937 MB). Vivado exit 1, wall 45.979 s, max child RSS 2742248 KiB. Host MemTotal 16270260 KiB, SwapTotal 4194300 KiB, MemAvailable before 12047836 KiB. Failure was combined strict current_design NAME/PART comparison, not memory or routing. Actual runtime property values not logged, so which comparison failed is unknown. Vivado reported unavailable Advanced strategy falling back to defaults on checkpoint open; no routing invoked, no final STA. Preserve original and first recovery.

Independently opened the uploaded DCP ZIP metadata: 8405066 bytes, SHA a126379f6ddc1505329d835fd58b200fd3dd6f0b01f4319504f3691703a7abf8; dcp.xml Top m08_m085_staged_admission_integrated_v6_bd_wrapper, Part xck26-sfvc784-2LV-c, PRODUCT Vivado v2025.2 (64-bit), BUILD_NUMBER 6299465, board KV260 SOM. Archived constraint files contain clk_pl_0 and M085_SYMBOLIC_100 at 10 ns and fan M08_FAN_PWM[0] A12 LVCMOS33, symbolic I/O delays. Native log confirms restoration of placement and timing/constraints. DCP identity validated independently, not replayed in Vivado here.

## Correction
Separate v2 low-memory runner/Tcl (v1 unchanged for historical replay): verifies exact now-known checkpoint SHA plus dcp.xml top, part, version, build before execution, verifies copy and original immutability. Logs actual runtime design name and part instead of treating the session name as invariant; accepts case-insensitive matching device or missing runtime part (pinned manifest still mandatory), rejects conflicting reported part. Checks original BD instance/ref, symbolic ports, fan pin/standard, both 10 ns clocks, retained hierarchy before routing. Same two-thread cap and one standalone route_design; no new constraints, strategy changes requested, RTL changes, placement or synthesis. New receipt records identity metadata and prior archive/ledger hashes. New tests include synthetic session alias and upper-case device, reject conflicting device and mismatched manifest, plus original recovery safety. Source tests do not exercise native Vivado; actual property values and routing remain owner-pending. No physical release, no bitstream, no board operations.

## Owner commands
```bash
cd ~/Git/Thesis
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_v6_lowmem_resume_v2.py' -v
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
python3 -B scripts/m08_m085_v6_lowmem_resume_v2.py --threads 2
```
Use exact M085_V6_LOWMEM_EVIDENCE_DIR (new directory prefix m08_m085_v6_lowmem_v2_):
```bash
read -r -p 'Exact new low-memory evidence directory: ' D
if [ -f "$D/99_evidence_sha256.txt" ]; then
  (cd "$D" && sha256sum -c 99_evidence_sha256.txt)
  python3 -B scripts/m08_m085_v6_lowmem_resume_v2.py --review "$D"
fi
A=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_v6_lowmem_v2_archive_XXXXXXXX")
tar -czf "$A/original_v6_lowmem_v2_route.tar.gz" --exclude='./work' -C "$D" .
sha256sum "$A/original_v6_lowmem_v2_route.tar.gz"
echo "$A/original_v6_lowmem_v2_route.tar.gz"
```
Upload regardless of result. Do not repeat original full implementation or v1 recovery. No CPU allocation repeats, no merge.
