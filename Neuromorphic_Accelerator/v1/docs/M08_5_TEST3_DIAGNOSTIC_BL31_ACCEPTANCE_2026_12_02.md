# M08.5 — diagnostic BL31 native accepted offline; distinct preflight (2026-12-02)

Owner original `m08_m085_test3_diagnostic_bl31_native_yHqFLvvI/original_test3_diagnostic_bl31_native.tar.gz`, 18812605 bytes SHA256 3b93c0c6bb1042cac89698f728966c01ae8106ed89ae366cb319bd3546cbe24e. 141 safe unique members, 112 regular files, 111/111 ledger, all 68 input Git blob identities match owner HEAD e3fb12a987e19911e31c4568c35b44b94da4b174. Actual native make command includes PLAT=zynqmp DEBUG=1 SPD=none ZYNQMP_WDT_RESTART=0 ZYNQMP_CONSOLE=cadence1 CONSOLE_RUNTIME=cadence1, pinned TF-A; real service and pm_ipi compile, link, bin and exit0. Old four dispatcher/map patches byte-identical, diagnostic service and private IPI patch replay exact. Original nested PMU (85 ledger), qualified TF-A (42), failed physical (90), old Test3 preflight (76) ledgers independently checked. CI at native owner HEAD 18/18 PASS; real RTL 874 tests (1 skipped), diagnostic 6/6.

BL31 ELF 652848B SHA45012f5432c456a6401446888031fef04c0fdfea16ef0b05764d2e71ae932412, entry1000, RX 1000 file/mem57344 SHA3209a5d4adb07fcdefb3bf67bb9e31a585bfa6842d77e52ac61257a578dd2ab0; RW f000 file13635 mem77824 zero-fill SHA24b1d10e5a407180a72dbffa30a389febb5eb4b4766ea962e8cf5ffb655f5569. 10653 actual listed instruction words match ELF. Linked t3_exchange 3e38: validates error reply 3f1c, terminal attempted/failed stores 3f40/3f48 before first diagnostic query 3f98, starts page3 3f70, exact status2/magic/op/sequence compares 3fa4..3fcc, page4 3fec, raw-instance checks and complete/unavailable logs. t3_diagnostic_page 2e28 gates attempted/failed, shape and seq before direct 2eac branch. Fixed transport 8638 validates core and APU0/PMU0/buffer, lock 876c, send 87b0, counter divide10 87d0, bounded loop 8834..884c, six full response words 87f8..8808 plus raw status 880c..8810, unlock8818. ARM t3_command 42f0 checks terminal/one-arm, literal address a4001000 and word1 write4350 between barriers; no diagnostic rearm. Not a full control-flow proof, no physical diagnostic result. Accept BL31 for offline integration; do not rebuild.

New exact preflight script reuses accepted PMU, replaces only PMU and two actual BL31 LOADs in old Test3 package, keeps original bit/FSBL/BL33/Linux/DT/initrd. Independently derived from actual original Test3 runner in sandbox: 23583B SHA17916fee846501080557ee810c40ec10ab225feace5c3afb66b28f6277e1baaf, real tclsh definitions-only PASS. Re-derive from original qualified runner too and demand exact equality. Six staged ranges total5427964B derived from actual sizes, not physical DDR traffic. Separate source-only board-off XSDB preflight, exact original archive and new source snapshots. No launch CLI or physical attempt until returned preflight is independently reviewed and distinct launcher hash-bound. Owner has given prospective physical approval; this does not waive technical gates or supervision/cooling/one attempt. Do not repeat consumed pack or accepted builds.

Owner commands from v1, board off:

```bash
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_test3_diagnostic_pack.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_m085_test3_diagnostic_pack_preflight_XXXXXXXX")"
python3 scripts/m08_m085_test3_diagnostic_pack.py --evidence-root "$BASE" --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_test3_diagnostic_pack_preflight.tar.gz"
```

Expected OFFLINE_TEST3_DIAGNOSTIC_PACK_PREFLIGHT_PASS with all physical flags false; upload original even if failure. No board access. Native acceptance and package source only; M08.5 active, PR95 draft/unmerged.
