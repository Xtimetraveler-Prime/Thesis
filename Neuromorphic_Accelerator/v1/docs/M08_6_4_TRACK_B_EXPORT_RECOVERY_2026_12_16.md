# M08.6.4 — Track B completed export recovered; no reroute

Owner original `~/Thesis_Evidence/M08/m08_option_b_track_b_export_Npx7ysVn/original_option_b_track_b_export.tar.gz`, 3143520 B SHA256 `b94fdc438e434d4b7e9b1af39928acf492dbe86498334518810a3ae5a1b5c39a`, 49 safe unique members, complete 42/42 ledger SHA `42b60e465db1e3ea8dcecfa680a2da0f97cfc3a42b78205d2e0eb51764f42430`. All 25 captured input Git blob identities independently match `2abea61a2fd8790531ac5ae12c07fc4d4eaf89ca`. Embedded original route exact 577988 B and 85/85 ledger. Actual vendor log has successful bitgen, hardware platform creation, exact completion marker and exit=0. Original Python result INCOMPLETE because export_status.rpt was incorrectly constructed instead of export_route_status.rpt; this happened after original and copied project rechecks. Preserve the original unchanged.

Independent scratch audit ran the actual archived review_reports function on original and reopened reports using explicit filenames: identical +0.492/+0.011ns, 27737 routed nets, 56268 timed endpoints, only DPOP-3/4, methodology zero. export_checks confirms fan GND/OBUF/A12, no physical release. Actual XSA ZIP CRC clean, embedded bit byte-exact, HWH byte-exact to accepted route. Bit 7797839 B SHA `01717bb9d8951596b1447fd3e76493e06ea44890c8a37857b8ffd1d89c263563`; XSA 1815077 B SHA `14ac0c43a99d0ecd0957e029ba864062c2781b42c268789472061eabe7f4d14a`; HWH SHA `3268188ed00619d53e4addbcb321ec56fb4a6c9f39c867935d48657ae2274ba8`. Vendor export completed; offline recovery receipt pending. No new physical or Linux binding authority. DCP remains owner-local; do not reroute or repeat bitgen.

[Export verifier](../scripts/m08_option_b_track_b_export.py) now uses explicit report names, shared artifact review including exact fan/exit/bit/HWH checks. [Recovery](../scripts/m08_option_b_track_b_export_recovery.py) pins the original bytes, all old captured source identities and unchanged vendor inputs, original failure, embedded accepted route, exact bit/XSA/HWH, and reuses the corrected review; produces separate original recovery archive, never rewrites the incomplete original and never calls Vivado. New regression tests cover report names, failure marker, physical release mismatch and original pin. Current revision CI pending. Prior export revision CI 16/17 success, remaining host workflow in progress at last inspection. No RTL change and prior accepted real RTL/trained replay/native route remain valid within original scopes.

Owner commands (board off; no vendor required):

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_export*.py' -v
BASE="$HOME/Thesis_Evidence/M08"
EXPORT_B="$BASE/m08_option_b_track_b_export_Npx7ysVn"
RECOVERY_B=$(mktemp -d "$BASE/m08_option_b_track_b_export_recovery_XXXXXXXX")
python3 scripts/m08_option_b_track_b_export_recovery.py --archive "$EXPORT_B/original_option_b_track_b_export.tar.gz" --out "$RECOVERY_B"
cat "$RECOVERY_B/receipt/result.json"
sha256sum "$RECOVERY_B/original_option_b_track_b_export_recovery.tar.gz"
```

Expected 8 focused tests (5 export + 3 recovery) PASS and M08_OPTION_B_TRACK_B_EXPORT_RECOVERED_REVIEW_ONLY. Submit the recovery archive; if failure preserve it rather than repeat Vivado. Independent disabled scaled Linux pilot build from [previous record](M08_6_4_TRACK_B_NATIVE_ACCEPTANCE_AND_EXPORT_2026_12_16.md) remains outstanding; submit original Linux archive if already built, otherwise execute only that offline build. FSBL/PMU and secure binding follow reviewed recovery and Linux. All96 exchanges/LIVE, all15 guards, frozen twin, accepted compact and three failed routes remain preserved. No physical release, allocation release, TEST, retrain, flash, warm rearm or merge. M08.6.4 ACTIVE.
