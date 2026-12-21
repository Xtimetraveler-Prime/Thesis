# M08.7.2C — guarded native TF-A accepted; combined cold preflight and locked launcher

2026-12-21 America/Denver. Original guarded native TF-A archive 33926876 B SHA256 01c303af8535e4b7014e011fd84f17e9a0d69b85d39c47946adbd4315da910b5, owner revision f0e898f868d585883f61731599fbf7ff4018dd79. 241 unique members, 206 files, 205 ledger entries independently hash-checked. Nested protected FSBL138/138 and qualified TF-A42/42 ledgers independently checked. Recomputed source identities from 128 archived files, sorted path/blob FNV64 5381e6b89ab84f88 (full remote aggregate comparison pending). Actual native compile/link exit0 and portable lifetime marker. Independently compiled and ran archived lifetime C test: M08_OPTION_B_LIFETIME_PASS live=96 fault_positions=96. Actual AArch64 BL31 entry0x1000, ELF654944 B SHA919787964e1ed8f7b6059124efdd489c313e5fb25bb8e34ac364db2972660ab5; matched10574 disassembly words to executable ELF. LOAD0 0x1000 RX57344 B, LOAD1 0xf000 RW126976 B with zero-fill, independently reconstructed byte-exact. All10 inventory artifact lengths and hashes verified. Binding SHA38a16e2950ff0f5a089897c3ea7c43b6bf21142c000f243f509b94b4a3bfd8a8, inventory SHA5ddbce3484a0f2a4bd73d7225f1371e3043cb3fc2e70abd9b7cc6a9535b7b058; linked descriptor and four boot rows uniquely present at offsets45856/45616. Actual FDT parsed: only admitted owner status changed disabled->okay; DT46310 B SHAa3c3cfcb152f267bcdf02c8ffbc3902827fef0c9810df55427d04f0ec99b0a18; no reservation or other semantic drift. Secure descriptor ABI0x10000, application ABI0x20000, full96 LIVE, trace cap1/mode0. Native TF-A accepted offline only. Prior FSBL fedd812f and TF-A6993917a each16/17 CI success at inspection; M08 PR runs50813167786 and50816186910 still running. New functional CI17 queued/running, M08 PR50819512528, real RTL PR50819512379/push50819495707. No transfer of prior CI.

Functional revision ecd986fafb918a764ec045488a2e8c24837d25ce: [combined cold preflight](../scripts/m08_option_b_guarded_cold_preflight.py), [locked physical launcher](../scripts/m08_option_b_guarded_physical.py), focused tests. Replays exact native binding, linked code, overlay, and original accepted timed loader; changes only payload identities, larger structural UART gate and comment. Six DDR transfers total6591116 B (DT two transport pad bytes, bound FDT unchanged), 344 B/frame*1024=352256 B, 5504 full hex lines, UART max1048576 B; existing 1200000 ms observation and1800 s host backstop retained. Host-only reference from exact accepted Track A original physical archive SHAedd936b222d70b7b1c2a1f1d12f4f86292a4df065202a15448ee15999608e897, baseline capture SHA507e0c2f3d8bdb4f7c0df2aa46181175e9dbadc3316214330f6f73c4b0b4fdd4, exact independent oracle and ordered pixels. Capture reviewer uses existing owner.review for all1024 prefixes, PS exclusive accounting, ABI/epoch and PL work/traffic/partition invariants. Synthetic tests are not measured performance. Recheck previous17 guard chain and eighteenth against exact accepted scaled physical archive/live guard. No new guard consumed in preflight, disconnected XSDB smoke only; no reference or oracle in staged transport. New launcher retains prior dedicated PTY/exclusive UART staging and one-shot reserve flow with new UART limit, locked REVIEWED_PREFLIGHT_SHA/REV=None; no CLI override. Eight original focused tests across two modules, full new suite not executed here; actual prior originals and XSDB on owner PC. Separate original preflight acceptance and exact release CI mandatory before run. Preserve all18 historical guards, frozen twin, TRAIN order/weights, TEST seal; no warm rearm/free/merge. No board now.

Owner-local (board disconnected or powered off):
```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
BASE="$HOME/Thesis_Evidence/M08"
export M08_GUARDED_TFA_ARCHIVE="$BASE/m08_option_b_guarded_tfa_native_a_8RH5jHrP/original_option_b_guarded_tfa_native.tar.gz"
test -f "$M08_GUARDED_TFA_ARCHIVE"
sha256sum "$M08_GUARDED_TFA_ARCHIVE"
test -f tests/test_m08_option_b_guarded_cold_preflight.py
test -f tests/test_m08_option_b_guarded_physical.py
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_cold_preflight.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_physical.py' -v
```
Expected six and three tests OK, no local skips, M08_OPTION_B_GUARDED_COLD_ORIGINALS_PASS. Stop on failure; no new native compile or route. After source/CI gate, activate established Vivado2025.2 XSDB environment and run combined offline preflight:
```bash
command -v xsdb
command -v tclsh
command -v fdtput
PREFLIGHT_A=$(mktemp -d "$BASE/m08_option_b_guarded_cold_preflight_a_XXXXXXXX")
python3 scripts/m08_option_b_guarded_cold_preflight.py --native "$M08_GUARDED_TFA_ARCHIVE" --out "$PREFLIGHT_A"
cat "$PREFLIGHT_A/receipt/result.json"
echo "$PREFLIGHT_A/original_option_b_guarded_cold_preflight.tar.gz"
```
Expect M08_OPTION_B_GUARDED_COLD_PREFLIGHT_ONLY, historical_guards_verified18, native_replayed/loader_derived/synthetic_gate_pass/xsdb_smoke_pass true, all physical/boot/ARM/attempt flags false. Return original archive on success/failure. Next review exact source CI, preflight original and guard chain, pin exact preflight/revision in separate release commit, then one supervised cold physical run after exact release CI. Do not invoke locked launcher yet. Track B separate.

## Historical loader provenance correction

Owner at ebdc13e8 reported four of five focused preflight tests PASS; original guarded native replay completed, then old pack review rejected rtl/m08/m08_option_b_accumulator.v before loader derivation. Historical pack c1ceaa4e Git blob 0e9cd753a7904cb80e2a6f811fd76349aa740af6 differs from accepted post-RMW repair release 56640412/current ebdc13e8 blob 84ac788f60545cb0196d9ab1ee18387e3af812cc. Both actual executable replay helpers unchanged (population loader 44fe61252c033cea762c41c1f58fddf3835d164c, qualified session 995cefaa1e8aa94a85e42791f0b015db042d2602). Fix bcd0b2dbef21a8946b356a2681b1d3253f344693: distinct guarded-only historical pack reviewer checks all134 archived sources against original Git revision, exact historical archive/ledger and nested payloads, runner/manifest, bundle and syntax replay; actual two replay helpers must still match historical/current committed and working bytes. Current guarded native checks and legacy completion verifier unchanged. New regression covers legitimate historical RTL difference, tampered archived RTL, changed committed helper and dirty helper. Independently exercised copied provenance helper in scratch with synthetic 134-source fixture: accepted historical/current RTL difference and rejected all three drift cases plus missing source. Full new six-test suite, exact old pack replay, guard chain and local XSDB preflight not executed here; original old pack and live guards remain owner-local. No new build, no board or attempt. Pull fix, rerun six and three tests; only then run combined offline preflight with a fresh output. Preserve all18 prior guards. Physical launcher remains locked.
