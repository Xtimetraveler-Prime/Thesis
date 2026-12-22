# M08.7.2C — guarded Track A cold release qualification

2026-12-21 America/Denver. Owner explicitly requests one physical run if preflight accepted. Actual original guarded cold preflight 37483389 B SHA256 d80abd05d8bcf4d0955e9667950fe3c530986ffb224ac6741fc5b6864ecff3c4, owner revision 792bfcf53e1e16feeeacf06c63020c916d7c65a1. 252 unique safe members, 238 files, 237/237 ledger entries checked. All195 archived Git source identities verified against exact remote tree via sorted path/blob FNV64 dd1e4d9609e884f0. Actual embedded native archive byte-identical to prior accepted original. Independently executed actual archived pure loader functions against native payloads and original runner/manifest: derived runner SHA6254e30e2ad3e3da5fa8df1059341691dafe2404d5e3695a6307592a82f6838f, manifest SHA24fb1680a19ec607acca1ef423ccc7ead328eff5287828c1fe6a187fb970b22c, all nine transport files and gate byte-exact. Diff only new payload identities, capture delimiters, timing marker, extent, UART limit and comment; single release and staging unchanged. Actual definitions-only Tcl syntax PASS; actual Tcl gate synthetic complete capture PASS and three negative cases (missing end, invalid provider sequence, panic) rejected. Independent baseline oracle prefix replay 10240 counts/1024 predictions, median84282338 ns. 18 guard entries present, six newest hashes independently matched archived code pins; owner receipt reports full historical chain verified, live files rechecked by launcher. Fresh no-connect smoke SHA8c64a26c1699a2ea7dfef401a9ad1c34cc40056d88e543ea0ea541f714bea272. No attempt reserved, all physical/boot/ARM authority flags false. Accept exact preflight only.

Functional release 4e5c9b9807491351133c02b6c6bf735bbee62fd2 changes only two constants REVIEWED_PREFLIGHT_SHA/REV in guarded physical launcher. No new compilation, reroute or runner/host-flow edits. At inspection TF-A6993917a CI17/17 PASS; provenance fix bcd0b2db CI16/17 (M08 PR50821233438 running); preflight owner792bfcf5 CI14/17 (M08 PR50821420031, real RTL PR50821420175/push50821401921 running). No failures observed. **Conditional release only: before any board invocation require all17 successful exact functional release CI runs and all outstanding preflight/fix CI, plus owner six preflight and three launcher tests without skips.** Check current exact release CI rather than transferring old passes. Assistant scratch full unittest import blocked by absent historical helper m08_m085_pmu_patch.py (not in receipt source set); pure archived loader/Tcl/baseline replay executed independently. No physical operation by assistant.

Owner commands (board off):
```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -2 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
BASE="$HOME/Thesis_Evidence/M08"
export M08_GUARDED_TFA_ARCHIVE="$BASE/m08_option_b_guarded_tfa_native_a_8RH5jHrP/original_option_b_guarded_tfa_native.tar.gz"
PREFLIGHT="$(find "$BASE" -type f -name original_option_b_guarded_cold_preflight.tar.gz -exec sha256sum {} + | awk '$1=="d80abd05d8bcf4d0955e9667950fe3c530986ffb224ac6741fc5b6864ecff3c4" {print substr($0,67);exit}')"
test -f "$PREFLIGHT"
sha256sum "$PREFLIGHT"
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_cold_preflight.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_physical.py' -v
```
Only after exact CI and tests pass: established KV260 cold JTAG mode (USER/POR0/0, switch/jumper changes only while power off), working cooling, exclusive UART interface01, no PuTTY/serial terminal, activate existing Vivado2025.2 settings. Check new guard absent (including symlink); do not remove any guard. Power board on for one supervised run. 
```bash
command -v xsdb
UART="/dev/serial/by-id/usb-Xilinx_ML_Carrier_Card_XFL1RK5M5ILQ-if01-port0"
readlink -f "$UART"
test -c "$UART"
PHYSICAL_A="$(mktemp -d "$BASE/m08_option_b_guarded_population_physical_a_XXXXXXXX")"
python3 scripts/m08_option_b_guarded_physical.py --preflight "$PREFLIGHT" --out "$PHYSICAL_A" --uart "$UART" --approve-cold-population
```
Power off on completion or failure, no retry. Inspect receipt/application_session_result.json; expected M08_OPTION_B_GUARDED_POPULATION_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED, full96 exchanges, six readbacks, 1024 frames, 352256B capture, exact numerical/traffic prefix, 10 PS timing buckets/31 PL counters per frame. Return original_option_b_guarded_population_physical.tar.gz on success/failure. Persistent nineteenth guard reserved before launch, fsynced, never delete. No warm rearm/free/merge. Preserve frozen twin, TRAIN weights/order, TEST seal. Separate independent measured results acceptance required; Track B separate.
