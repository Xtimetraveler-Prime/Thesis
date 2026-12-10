# M08.5.4 — first physical NPS1 Track A pilot gate (2026-12-10)

## Independently accepted offline package

Owner original `original_application_native_pack.tar.gz`, 20,748,254 B, SHA256 `4728f027de3d5e03729c35b3e0eb75029b8076c3692c77d269d69e1f35bf506d`, owner revision 576a507dd740ba73b75b7f27fc048101cffb73cb. 96 safe unique tar members, 87/87 exact file ledger (SHA 3ac503f3b70d0541cbf5f1b837f5c38848eb3bc54c8b8c2a2cacc4a4bdcd0084); all 60 original native input files byte-identical to previously verified nested original, five additional Git blobs independently checked at exact owner revision. Original nested native archive byte-identical to previous upload, all eight payloads plus bit and BL31 byte-identical to its accepted inventory. Original status M08_NPS1_OFFLINE_PACKAGE_PREFLIGHT_ONLY, actual native smoke PASS, all board/boot/ARM/release flags false. Smoke 104 B SHA 8c64a26c1699a2ea7dfef401a9ad1c34cc40056d88e543ea0ea541f714bea272, actual XSDB /home/dna/Vivado/2025.2/Vivado/bin/xsdb. Manifest SHA 349038dcf96b5589f754326225f7a14e4f7afdfd79e8e7d0362eb1c977796b33. Original Test4 runner SHA 9462a820097b7f0d29295925c4a3bf0844014456174b2797a75d30f508280cf7 exactly matches historical pin. Actual derived loader SHA f629173a5187aff10e134c6d70325a0c9504210d34a2379c87ffee722892c3ab; replayed actual archived derive using original runner payload rows and accepted new bytes, exact runner and manifest rows. Independently reran definitions-only Tcl with actual tclsh (exit 0, sole marker M085_QUALIFIED_TCL_SYNTAX_PASS, empty stderr). Diff retains exact original boot mode, PMU/FSBL download/verify, 60s staging wait, PL_DONE gate, six direct readbacks, 240s staging budget, exact stage record, single release, UART-only 90s tail. No target operation after release. Old Test4 gate procs remain unused definitions; old attempt not reused.

## Alignment correction before physical release

Actual m085_ddr_readback rejects non-word lengths; application DTB is 46310 bytes (FDT magic d00dfeed, actual header totalsize 46310), only non-word-aligned staged payload. Do not boot uncorrected original. Preserve exact bound DT SHA 2b71d813f292e9d5e779c6831b1ddf6a264cc1c23a3f8c7c1e68e318a242327e; append exactly two zero bytes outside FDT totalsize to transport copy, 46312 B SHA 539c7a50f4c5f0248a15f60e6f147007578c636c7959b06c3b1cd026b5b17c10. BL31 still measures original 46310-byte prefix, Linux sees unchanged FDT totalsize. Same address, no range overlap; six transport payloads 5477020 B. Independently derived actual loader by exactly one replacement of DT size/hash line, SHA 70139365ccb8c508bbc89c4cf8234bea2f35a6eae85d39acf18ac2d6321e04d1; no target sequence change. Actual corrected definitions-only Tcl independently rerun in assistant sandbox (exit 0, sole syntax PASS, empty stderr). Original pack untouched. This is a corrected transport release candidate, not a new firmware build or reuse of old Test4 binaries.

## One-shot physical implementation

[Physical launcher](../scripts/m08_application_physical.py) requires both explicit CLI approval flags, exact package/source identities, exact owner native XSDB path, fresh M08 evidence directory and exclusive package-specific attempt reservation before board interaction. Derive aligned transport and exact runner locally, rerun definitions-only syntax, preserve original archive/runner, bound DT and private transport files; no raw Tcl launch by operator. Existing shared host owns 115200 8N1 UART and isolated controlling PTY, quiet prelaunch, no retries. Operator must verify intended KV260, cold JTAG mode and functioning cooling, keep other serial/debug tools closed, power off promptly on either outcome. One attempt even on failure once reservation written. No flash, warm recovery, post-release debugger access or allocation release. Verify three exact 136-byte M08W snapshots and six byte-identical readbacks including bound DT prefix and two zero padding bytes. Raw UART and XSDB logs, source ledger and attempt preserved; only successful host + staging + independent numerical review yields NPS1_TRACK_A_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Incomplete/fault evidence not promoted; absence of ARM marker leaves ARM unknown.

Actual original header parameter eligibility and selected pixel hash independently verified; scalar recurrence produces counts [0,25,0,0,0,0,0,0,0,0], first argmax 1 (reference prediction, not ground-truth label or physical result). No expected output staged. Review 1092 neuron/tick rows, 3276 fields, 27 commands, reported 329/162 bursts and 125696 bytes, exact 13172 B capture, retained allocation witness. No population accuracy, throughput, power or global drain claim. [Tests](../tests/test_m08_application_physical.py) cover wrong archive, exact padding, mutation/extent negatives, atomic guard and stage/readback rejection. Functional revision 97b3d5e74c31c724762b489378d40bcbd7e6d27d; Actual [PR M08 integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48636560910/job/149474413069) passed all four new tests and 964 total (963 PASS, one inherited cross-assembly skip), real Icarus 12.0. Actual [push M08 integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48636548177/job/149474369592) also passed all four and 964 total (963 PASS, one inherited skip). 15/18 workflows passed, three running at last inspection, previous owner package revision 576a507 finished 18/18 PASS. Assistant cannot run owner board.

## Owner commands

With board off, pull existing branch and run focused tests before powering up:

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb
ls -l /dev/serial/by-id/
```

Expected four tests OK; stop on failure. Use same previously verified UART1 serial device as Test4, not arbitrary first port. Board off to set JTAG boot, cooling connected/operational, other UART/XSDB/Hardware Manager sessions closed, USB data connected. Cold power on, verify cooling; run exactly once with confirmed UART device:

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_physical_XXXXXXXX")"
read -rp 'Previously verified KV260 UART1 device path: ' UART
python3 scripts/m08_application_physical.py --run-nps1 --approve-cold-nps1 --out "$OUT" --uart "$UART"
```

Power off immediately after either result. If cooling fails, power off and preserve logs. Do not retry, reset, remove attempt record or directly invoke Tcl. If archive generated:

```bash
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_physical.tar.gz"
cat "$OUT/receipt/application_session_result.json"
echo "$OUT"
```

Upload original physical archive even on failure; if launcher refused before archive, preserve terminal output and do not retry automatically. M08.5.3 offline integration accepted with pinned transport correction, M08.5.4 active, physical inference not yet observed. Independent acceptance of actual owner physical archive required before expanding population or measuring performance.

## Owner-reported prelaunch refusal and narrowly scoped cold recovery

Owner terminal output on 2026-12-10 identifies `m08_application_physical_1OaebMJL/original_application_physical.tar.gz`, original attempt reserved, host incomplete, XSDB not started/exit null, no UART opened due to exact error `[Errno 2] No such file or directory: '/ttyUSB1'`. Owner also reports J20 was not connected. Original archive is retained locally and not uploaded to assistant in this turn; this is not independently accepted hardware evidence. No inference result. Owner explicitly requested a corrected cold attempt.

Functional revision `87cd1269267ef2225733ff9b7ebe13181b0ad5b2` changes only the launcher and tests. Default UART `/dev/ttyUSB1` must resolve to the exact owner-listed carrier interface `/dev/serial/by-id/usb-Xilinx_ML_Carrier_Card_XFL1RK5M5ILQ-if01-port0`; check character device and unused via fuser before reserving, retain original shared exclusive UART checks. New explicit `--recover-prelaunch` only admits the named original archive, complete safe ledger, exact original guard, source identity at historical launcher and original owner revisions, all exact prepared payloads and syntax files, both exact reported terminal records and no additional files (including UART/XSDB/stage/readbacks). It records the original archive and its computed SHA and prior guard hash, preserves the original guard and atomically creates a distinct one-use recovery guard. No general failed-attempt reset, no automatic retries, no firmware, Tcl, native build or package changes. Refuse if any evidence differs; preserve original and report. Tests include UART identity, exact prelaunch evidence and mutation rejection, distinct atomic guard. CI pending at implementation; actual local archive replay remains required.

**Current owner commands supersede the initial launch command above.** Board off for setting J20 and JTAG mode, confirm cooling, close other UART/XSDB tools. Pull existing branch and run seven focused tests:

```bash
cd ~/Git/Thesis
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
ls -l /dev/ttyUSB1 /dev/serial/by-id/usb-Xilinx_ML_Carrier_Card_XFL1RK5M5ILQ-if01-port0
```

After tests pass, cold power on and verify cooling. Exactly one explicit recovery launch:

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_physical_XXXXXXXX")"
python3 scripts/m08_application_physical.py --run-nps1 --approve-cold-nps1 --recover-prelaunch --out "$OUT" --uart /dev/ttyUSB1
```

Power off after either result. Preserve both archives and guards; upload new physical archive even on failure or terminal refusal if no archive. Do not repeat automatically. M08.5.4 remains active; no physical inference observed yet.

## Second prelaunch refusal: actual original review and isolated-NUL settling correction

Actual uploaded owner archive `m08_application_physical_s2vYxm7W/original_application_physical.tar.gz`, 47,185,046 B, SHA256 `2f24e10e38959b22f5509fba389a53242b9c540cec2b0ef7460471857e33e115`, owner revision `11c6764f7f7a1b3e38779b7ce0338d18ad850cdd`. 103 safe unique members; 93/93 ledger (SHA 3e013bce749f39a9b38b5ac23d7ab494fc39b410e4dc27a5beb1c61cef296e91). Nested first original 23,599,765 B SHA 551b000d967544ed0a1c1fe695d3748452a4a364c247b42f2b698801b1eb820e, 89/89 ledger; original native pack 87/87 and exact previously accepted SHA. All 65 common archived sources match across both failed receipts and original pack. The two changed launcher/test Git blobs independently matched at owner revision (784cd35c23c54091b461e12b629dc2aceb557e28 and cbf5cdbcee518f43eff190fc63f353b50125b17c). All verified-bundle bytes identical across failed attempts; same accepted transport runner SHA, no native payload changes. First guard SHA 57fe85d2b491094dc69928b8a0166e0db1e74b89fc81304caec3fd99f4828095; second d277e7dd1912d24235e72b38bbf65141682ced9c0e934cba6382fbc22c997fd4.

Actual second host opened /dev/ttyUSB1 exclusively, capture PID 421238, then failed with “Unexpected prelaunch UART bytes; retained without truncation; no XSDB launch”. UART raw exactly one byte 00 (SHA 6e340b9cffb37a989ca544e6bb780a2c78901d3fb33738768511a30617afa01d), XSDB log empty, xsdb_started false, exit null, no DDR or staging records, no release or numerical result. Actual shared host rejects ANY bytes during two-second quiet check. A single NUL is compatible with startup noise/break but does not prove its electrical cause or J20 position; actual boot-mode reads were never reached. First failure likewise before any XSDB. Neither run establishes physical inference or boot-mode failure.

New source revision `f8cac88c72791b4c4152f6b76d546129a4f4330f` adds application-only `--recover-uart-nul`, pins exact reviewed second archive including nested first and requires both original guard bytes. No old guard deletion. Separate one-use guard reserved atomically (fsync) after exclusive UART two-window check and before XSDB invocation. First two-second window permits only empty or one isolated NUL; full additional two-second window must be silent; any other bytes, repeat NUL, disconnect or ownership failure stops. Raw prelaunch bytes saved separately as prelaunch_uart.bin; boot uart.log begins empty (actual loader requires this). Shared UART locking, PTY, child and capture primitives unchanged; original exact Tcl still reads BOOT_MODE_USER and BOOT_MODE_POR and requires both zero before first target write. No relaxation of boot mode, PMU/FSBL, PL_DONE, staging/readback, release or numerical gate. No native rebuild. Preserve actual prelaunch failures; no automatic repeat even if third guard was not reserved. Explicit cold approval required, check J20/JTAG mode unpowered, actual cooling and exclusive UART. New tests (11 total in focused file) cover allowed NUL/silence, rejected boot text/repeat/second-window bytes, refusal before reservation/launch, distinct guard and wrong archive. CI pending at implementation; native board still NOT RUN.

**Superseding owner procedure:** with board off, pull same branch and run focused tests. Connect J20 and verify JTAG boot configuration while unpowered. Close other serial/XSDB tools. Source Vivado 2025.2, cold power on, verify cooling, run once:

```bash
cd ~/Git/Thesis
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
ls -l /dev/ttyUSB1 /dev/serial/by-id/usb-Xilinx_ML_Carrier_Card_XFL1RK5M5ILQ-if01-port0
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_physical_XXXXXXXX")"
python3 scripts/m08_application_physical.py --run-nps1 --approve-cold-nps1 --recover-uart-nul --out "$OUT" --uart /dev/ttyUSB1
```

Stop on test/preflight failure. Power off promptly after any outcome; upload new original physical archive or terminal refusal; preserve both earlier originals/guards. M08.5.4 active, physical inference still not observed. No population or performance claims.
