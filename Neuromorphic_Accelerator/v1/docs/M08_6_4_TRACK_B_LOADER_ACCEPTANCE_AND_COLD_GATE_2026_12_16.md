# M08.6.4 — scaled loader ACCEPTED offline; distinct cold launcher locked

2026-12-16 America/Denver | PR #96 | original pack revision `1a12da2a140041da9fc82903f3ebe9ece79ca56a`.

Original uploaded `original_option_b_track_b_native_pack.tar.gz`, 45830823 B SHA256 `9c6af2e37e9767787d29b31f4c84f30f8ac0941ee75279838825ab19b4804d3d`. 168 safe unique members, 154 files, 153/153 complete ledger SHA `82b36dd09d6dfc63a5488591411bb50abf81b2e177d3e3a21563815cf31b03bb`; all nested ledgers recursively verified (capture131, TF-A195, protected132, baseline132, route85, export42, Linux82, PMU35, qualified TF-A42 etc). 133 archived inputs; exact Git blobs of scaled pack script, Tcl gate and tests verified independently; all input identities replayed in owner receipt and rechecked by next launcher. Actual result PASS, native_replayed/loader_derived/xsdb_smoke_pass true, no hardware flags. Independently compared all nine bundle files against nested native values, exact eight payload rows and aligned FDT +2 zeros, six DDR extents totaling 8163996B. Exact runner SHA `a06400959983c721756db6806595b85ecd77083f5e11c54465cf7205e4aa6de8`; manifest `545f65ceab61850f2f4376b1e85925d330ea021f4d844ba01e758b2a83a2c9ba`; original pinned Test4 runner `9462a820097b7f0d29295925c4a3bf0844014456174b2797a75d30f508280cf7`. Actual archived pure derive function independently replayed from original Tcl, table and exact native payload aliases: byte-exact runner and manifest payload rows. Definitions-only Tcl re-executed with real tclsh, PASS, no target. Actual original XSDB 2025.2 no-connect smoke 104B SHA `8c64a26c1699a2ea7dfef401a9ad1c34cc40056d88e543ea0ea541f714bea272`, exact prior tool path /home/dna/Vivado/2025.2/Vivado/bin/xsdb. ACCEPT offline pack; no regeneration or vendor rebuild.

New [cold launcher](../scripts/m08_option_b_track_b_physical.py) and [tests](../tests/test_m08_option_b_track_b_physical.py) implement separate locked Track B profile. Revalidate original source/provenance/bundle/runner; require existing original trained report `axi_prediction_bank_replay.json` SHA `f6a9dd9d443866f9ef3160982c6114b5d966698a82cdfc937ee9e16b22600dbe` (1269B, exact earlier report, owner-associated routed revision; report lacks revision field). Preserve and validate all 15 historical guards, including accepted compact population original and fifteenth guard SHA `e87b72d129c2b98c4fac06e8f49d671131dd9645e8b8e735358d78427ce4bee3`. Read-only verify-only creates separate sealed preflight, checks unused distinct scaled attempt and exact XSDB fresh no-connect PTY smoke; no UART or board, no guard reserve. Actual guard chain requires owner-local original archives and persistent files. Release pin remains None until original preflight independently accepted and new exact-head CI passes.

Scaled host backstop 600s (historical 240s staging budget + scaled 240s UART wait + margin); UART cap 2MiB (630308B capture = 1260616 hex chars plus CRLF and startup logs). Previous compact host cap512KiB and backstop360s unsuitable. Preserve bounded timeout, exclusive UART/private controlling PTY, quiet preflight, exact six DDR readbacks, three M08W snapshots, atomic distinct one-shot guard, full 157560-field host-only comparison, one release, no post-release target access, power off on fault/completion. No physical timing or allocation release. This is source candidate with release locked, not permission to execute. Parent host retry passed dependency install and targeted M08 tests, full discovery pending at inspection; new exact CI and full focused tests pending. No new physical measurement.

## Owner-local verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_physical.py' -v
```

Expected 9 tests PASS. After tests and exact CI, locate existing pack by exact digest (do not regenerate). Use existing routed replay report from weights evidence; stop if not exact.

```bash
BASE="$HOME/Thesis_Evidence/M08"
mapfile -t FOUND < <(find "$BASE" -mindepth 2 -maxdepth 2 -type f -name original_option_b_track_b_native_pack.tar.gz -exec sha256sum {} + | awk '$1=="9c6af2e37e9767787d29b31f4c84f30f8ac0941ee75279838825ab19b4804d3d" {sub(/^[^ ]+  /,""); print}')
printf '%s\n' "${FOUND[@]}"
# Stop unless exactly one.
PACK_B="${FOUND[0]}"
REPLAY="$BASE/m08_option_b_weights_9CDxP4fu/axi_prediction_bank_replay.json"
sha256sum "$PACK_B" "$REPLAY"
command -v fdtput
command -v xsdb
PREFLIGHT_B=$(mktemp -d "$BASE/m08_option_b_track_b_cold_preflight_XXXXXXXX")
python3 scripts/m08_option_b_track_b_physical.py --verify-only --pack "$PACK_B" --replay "$REPLAY" --out "$PREFLIGHT_B"
cat "$PREFLIGHT_B/receipt/result.json"
sha256sum "$PREFLIGHT_B/original_option_b_track_b_cold_preflight.tar.gz"
```

Expected M08_OPTION_B_TRACK_B_COLD_GATE_OFFLINE_ONLY, historical_guards_verified15, fresh smoke PASS, release_reviewed/board_access/physical_authorized/attempt_reserved/attempt_already_consumed false. Upload exact original preflight even on failure. No run-nbo1 command at this gate. No reroute, bitgen, Linux/FSBL/PMU/BL31 rebuild, repeated accepted replay, guard removal, TEST, retraining or merge. Preserve all96 LIVE and frozen twin. Next: independently accept sealed preflight and review exact release commit before one cold traced pilot, then scaled timed population; M08.7 remains planned.
