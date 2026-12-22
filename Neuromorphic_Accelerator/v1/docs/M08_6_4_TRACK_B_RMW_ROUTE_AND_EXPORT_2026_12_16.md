# M08.6.4 repaired Track B route acceptance and offline export

Owner approved proceeding directly to export and physical qualification without another integrated vendor simulation. Isolated native synthesis/XSim archive SHA256 c46ebdb737c16492a4632d1676059ff211e1e5d9353a37d657fd02d9d1169b28, 726106 bytes, 21/21 ledger; 16 BRAMs, 3030 sums, 192 groups, 255 beats, fault case1 PASS. Owner RTL 12/12 passed. Trained replay ordinal0 unchanged traffic: A2625 beats/1413 bursts/42000B, cycles38249/38227/21532; B77845/6559/1245520B cycles476894/476893/51545 versus475848/475829/51519. Simulated cycle increase ~0.22%, not physical service latency. Exact routed revision 1e0d8cbe45bc350ab7446f461c94ce68bf738132 CI17/17 PASS.

Route original 592220B SHA256 451e9d4f8ada967fd1c42c8a5fea99049a2cb77cbe58d811c3628ce2ff0c8848, 85/85 ledger SHA256 69fd151d564105ac5c83e3f05b69f1e55d39786c915f395246156c317db0ff31. Setup +0.237ns, hold +0.011ns, 52489 timed endpoints, 17240 pulse-width endpoints, WPWS3.500ns, 27388 fully routed nets, no routing errors, only reviewed DPOP-3/4 warnings, methodology zero. 16 accumulator BRAMs. Owner verified actual DCP SHA256 8ab6be5a83bb98748b8d7f6d449992ad8e81fa6e5b82d55f6af69997f8dc02cc; receipt size13394984. Preserve original workspace.

New distinct RMW exporter pins exact archive, revision, checkpoint, timing and project inputs, copies project, reopens implementation only, verifies BRAM hierarchy/count, fan pin and timing, writes bit and fixed XSA, verifies embedded bit/HWH. Old exporter remains unchanged. No reroute, board, boot or binding authorization. New wrapper tests and exact CI pending; native execution owner-local. Preserve 16 consumed guards, all historical originals and 96 LIVE exchanges. After export independently review new original and compatibility of unchanged boot/software components; regenerate exact cryptographic binding and cold gate before physical release.

## Owner commands (board off)

```bash
cd ~/Git/Thesis
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
cd Neuromorphic_Accelerator/v1
source ~/Git/Thesis/.venv-p08/bin/activate
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_rmw_export.py' -v
BASE="$HOME/Thesis_Evidence/M08"
ROUTE_B="$BASE/m08_option_b_native_route_b_rmw_SjJzvurM"
EXPORT_B=$(mktemp -d "$BASE/m08_option_b_track_b_rmw_export_XXXXXXXX")
python3 scripts/m08_option_b_track_b_rmw_export.py --route-dir "$ROUTE_B" --out "$EXPORT_B"
cat "$EXPORT_B/receipt/result.json"
sha256sum "$EXPORT_B/original_option_b_track_b_rmw_export.tar.gz"
```

Expected M08_OPTION_B_TRACK_B_RMW_OFFLINE_EXPORT_REVIEW_ONLY. Stop on any failure and preserve original. No physical session.
