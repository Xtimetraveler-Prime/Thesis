# M08.5.4 — Phase 1B native diagnostic BL31 acceptance and distinct physical gate

2026-12-11. Continues [snapshot source/native gate](M08_5_4_CONTROL_SNAPSHOT_SOURCE_AND_NATIVE_GATE_2026_12_11.md) and [physical optimization plan](M08_5_4_TRACK_A_PROFILE_PHYSICAL_ACCEPTANCE_AND_OPTIMIZATION_2026_12_11.md). No new physical execution by assistant.

## Actual native evidence and independent review

Owner original `~/Thesis_Evidence/M08/m08_control_snapshot_bl31_QHCpRsGk/original_control_snapshot_bl31.tar.gz`, 12760600 B SHA256 a03dbf64d3eb739406c40e4d1a54466b43931c68919e0d184fa9beab236a3104. 255 unique safe members, 214/214 SHA ledger (ledger SHA 50fd1dd738776f998e97acfbb92892354a82bf8b5e04955818b6d74658f16879). Owner exact revision 1eb2fdb93bb1fe714c8ff9bdae33eedea1da30fc, 18/18 CI workflows PASS; [push RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48825789101/job/150126493997) and [PR RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48825805117/job/150126545268) each 1093 tests, 1092 PASS and inherited skip; eight snapshot tests pass. No separate owner-focused transcript supplied. Actual build and link exit 0, no warning/error observed. All 130 archived prior physical source inputs byte-identical to accepted original, ten new sources Git blob IDs match exact owner tree. Original nested package byte-identical to prior physical original; all four consumed guard bytes match accepted original, including profile guard 5ccede514868f843b4f5704937d5d54ef48b18a9a1cf442cb950e0603fd706f2. Exact vendor upstream unchanged. Effective overlay delta exactly previous diagnostic service/pm_ipi edits and two added headers; four SHA256 match Phase 1B record. Source diff reviewed actual original/effective files: original locking, dispatch, nps_call/rc, transport wait timeout/panic, barriers, request/response read, PMU and provider retained; diagnostic results only affect logging. Actual new linked counter instructions and transport timeout/response/lock paths inspected; no formal machine-code equivalence proof.

ELF 666112 B SHA 7a170a7ba15e7e7f89222fc10c687b04762ad4aa85f25bc3c797b4e3eb123cc9. Independent raw ELF64 program header extraction, exact zero fill and comparison to both staged load files. Entry unchanged 0x1000. RX [0x1000,0x10000), 61440 B, SHA ca4d76b2ebe3897a5c8c04cee44501f9c4b0b34c0b434f93c5737bbe52cce0ec; RW [0x10000,0x2f000), 126976 B, 13595 file-backed, SHA c7ba02ef535065fa195c5d274cf22b00c3b23cfa7c62553fdee5fd35264e4fc0. RX grew 4096 B; RW relocated by 4096 B, end remains well within reserved [0,0x200000). Actual independent host readelf: nps_control_stats at 0x14738 and control_snapshot at 0x15118, both 120 B BSS. Boot table at 0xd230 and descriptor 0xd320 exact actual bytes; independently regenerate canonical binding c4d5885dfc4410479abcfa27925d3518e30c748556a016aa64e52868c7eb58e1, unchanged. All retained payload bytes match previous manifest, original bound DT and Image unchanged. 10915 unique disassembled words all verified against actual new ELF RX, 10583 previous words also verified; address-keyed difference 9094 entries independently replayed (net +332 words, relocation/branch changes included, not 9094 independently changed logical operations). Actual map and ELF confirm expected sections and RW zero fill; no identical-instructions requirement for instrumentation. Native BL31 accepted offline, no timing result or release authority.

## Distinct package/launcher

[Launcher](../scripts/m08_application_control_snapshot_physical.py) exact native receipt acts as package identity. Replay prior validated native package and all four consumed guards, all 140 source bytes, exact diagnostic overlay generation, linked binding/LOADs and instruction delta. No new native build. Derive loader only from pinned accepted profile runner: title, two BL31 payload size/hash entries, RW staging start and four-line structural snapshot count/order gate; no changes to six direct DDR readbacks, FSBL release, target access ordering or UART-only tail. Independently derived loader SHA f83f544c6fddb7d00b186e71226e890ccb4867ed19818ab65c404dbc6c379256, 27753 B, manifest SHA ea9483255c8e32648ac4c43a02451ba509d6281d8cbe64c0c209339f02223556. Total staging 6595204 B (+4096), unchanged non-BL31 extents and six addresses except RW. Independently executed Tcl definitions and structural gate against previous actual UART with synthetic diagnostic record (no hardware commands, no original alteration): complete record PASS, prior original without record refused, extra invalid marker refused, missing tail refused. Synthetic timing not physical evidence. Actual owner complete package preflight still required, prior non-nested originals available only owner-side. New separate one-shot guard uses exact new native SHA; do not delete any guard. Four focused tests implemented; new CI running initially. Same 524288 B UART cap, 600000 ms observation and 960 s host backstop; no new hot-loop output. Existing full1024 capture and numerical/timing review unchanged, then exact post-service snapshot reviewer with separately reviewed host SMC sum. No pending time claim as pure PMU execution. No speedup claimed, extra instrumentation overhead not measured.

## Owner verification and physical experiment

Board off, exact current CI and local checks first:

```bash
python3 -m unittest discover -s tests -p 'test_m08_application_control_snapshot_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
python3 scripts/m08_m085_startup_physical_session.py --check-xsdb
python3 scripts/m08_application_control_snapshot_physical.py --verify-only
```

Expected four tests OK, offline XSDB smoke PASS, NPS1_TRACK_A_FULL1024_CONTROL_SNAPSHOT_EXACT_PACKAGE_OFFLINE_PASS. If any fail, stop; no board access or consumed guard changes. After exact CI and all local checks pass, cold supervised JTAG mode, jumper changes only unpowered, close PuTTY/other clients, functioning cooling, power on. Then:

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_control_snapshot_physical_XXXXXXXX")"
python3 scripts/m08_application_control_snapshot_physical.py --run-control-snapshot-full1024 --approve-cold-nps1 --out "$OUT" --uart /dev/ttyUSB1
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_control_snapshot_physical.tar.gz"
cat "$OUT/receipt/application_session_result.json"
cat "$OUT/receipt/control_snapshot_review.json"
echo "$OUT"
```

Power off at completion/fault/hang/cooling issue. Expected NPS1_TRACK_A_FULL1024_CONTROL_SNAPSHOT_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Upload original_control_snapshot_physical.tar.gz even if failure, preserve workspace and guard, no repeat. No independent physical acceptance yet. Next audit raw capture, post-service diagnostic ticks and sequence, numerical parity, clock scope and actual residuals; choose Phase 2 first initialization-qualified protection optimization from measurements. Never conflate pending time with PMU compute or weaken protection.
