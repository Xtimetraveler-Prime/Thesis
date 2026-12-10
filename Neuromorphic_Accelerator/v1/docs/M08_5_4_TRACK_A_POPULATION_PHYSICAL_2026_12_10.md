# M08.5.4 — full1024 native package acceptance and physical gate (2026-12-10)

Owner original `m08_application_track_a_population_native_OKH4sari/original_application_track_a_population_native.tar.gz`, 38,517,404 B, SHA256 `24cb7046f968ce7cf1a7628dfd82ed9785e2fb066315326ed0d1e926798a4c67`, revision dcfde32839af41c72d4f04443a1dc1c0c0f448d1. Independently checked 199 safe unique tar members, 167/167 exact ledger (SHA 6607b1496a4d8ccabbfe78a61f28f1d99beb0b2d2b24bd14023f65847e909a0d). Nested prior four-frame native, full population input and Linux originals exactly byte-identical to previously accepted originals. 87 first-party source files: 80 exact prior native inputs, five previously verified population/physical sources and two new native runner/test Git blob identities d9ce0b779b1f287985f869f71a23ed7e9c3b2ff8 and ab4dac569409db8f3ac1ba758b628851d25c7b5d independently matched at owner revision. All upstream bytes identical to previous native; only generated binding header differs in effective TF-A. Actual CC/LD/BIN exit 0; status NPS1_TRACK_A_FULL1024_NATIVE_PACKAGE_REVIEW_ONLY, all physical authority flags false.

Actual new BL31 655208 B SHA 7737c409b001ba6d9e2f55cd42ca7377775aa1b05ec24ffe131d710c9c05987f; entry 0x1000; independent ELF LOAD extraction incl. zero-fill exact: RX 0x1000+57344 SHA 3f991894024d741df02fa4813360404026ed285618ce7ef84a101543b564ca3c, RW 0xf000+126976 SHA d261b31f44669fb061fe735dd97197c6af9155875a0911601671ebc4cb82098c (identical to prior). All 10584 disassembled instruction words exactly match actual ELF and previous accepted four-frame words. 132 differing RX bytes, 128 in boot/binding objects and four in build timestamp. Independently reconstructed actual 192B app_boot at 0xc230 and 64B app_binding at 0xc320; canonical binding SHA 294760da1ea943cfcf29973fd60c7bd741853a3c4cb9aad1c33b22a1a5363a0c matches actual linked bytes. No other code changes.

All eight payloads and bit byte/hash checked; exact previous bit, PMU, FSBL, BL31 RW, BL33. New Image/initramfs exact accepted population Linux originals; bound DT exactly one byte changed (offset 35743 0x1c->0x04) with exact two-byte transport pad, 46310 bound/46312 staged. Workload header/JSON identical to accepted population originals. Six aligned nonoverlapping DDR spans, 6394500 staging bytes (not inference traffic). Manifest SHA 7530aa5a554f493f61af3e9e67a736e6c060666116940de542242b99e993b1d8; inventory SHA ddaa3221a238608c3f8bbf7d2fb130c1ffebf76837605615831dc9be28774cd1. Actual new Tcl SHA 734cc9f2c2c2d8300262a765747eeca9d875e9e86ba6a8b545a6804affc145ac, exact prior original Tcl. Actual diff only title, four changed payload rows, frame count/hex extent, 300s post-release observation and 262144 B UART log cap. Original boot mode, staging, single release, UART-only tail unchanged. Independently executed actual definitions-only Tcl: exit 0, expected sole syntax marker, empty stderr. Native terminal smoke exact 104 B prior smoke SHA 8c64a26c1699a2ea7dfef401a9ad1c34cc40056d88e543ea0ea541f714bea272. ACCEPTED offline; no new physical inference.

## Physical launcher and procedure

[Full1024 launcher](../scripts/m08_application_track_a_population_physical.py) checks exact native package, committed sources, linked binding and transport, original workload, and syntax. Board-off `--verify-only` checks actual package and source gate without UART/XSDB or attempt reservation. New one-use fsynced guard after verified exclusive UART two-window preflight; preserve every old guard. Same physical PTY/boot workflow, 660s host backstop, 300s post-release observation and 262144 B UART size bound. New DT prefix checked against actual updated digest (not previous DT). Six readbacks, stage snapshots, ordered UART evidence, full compact 86016 B capture, all 1024 count vectors, predictions, counters and timestamp ordering; require UART physical timer 99.99 MHz and sole switch to arch_sys_counter before owner terminal, as observed on accepted prior physical boot. This checks reported clocksource, not independently calibrated cycles. Power off at host completion/failure prompt; subsequent CPU numerical review is offline. Expected 27648 commands, 10240 counts, reported 336896/165888/128712704 counters. No trace-off, global drain, release, ground truth or comparative speedup claim. Functional revision 80af6d95e111c974bed24a8389233b26564e291b; six new focused tests. Both actual [push integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48654283442/job/149537717956) and [PR integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48654304519/job/149537796918) passed all six and 997 tests each (996 pass, one inherited skip), real Icarus 12.0. Separate M07 PR job failed at apt-get unable to locate iverilog/device-tree-compiler, after its source tests passed; broader CI not entirely green. Actual archive byte/ELF/Tcl checks performed independently; complete new launcher positive path on actual owner checkout still required before physical release (sandbox archive-only reconstruction lacks some Python package dependencies).

### Owner commands

Board off. Check J20/JTAG while unpowered. Close other serial/debug sessions. Stop on any verification failure.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_population_physical.py' -v
python3 scripts/m08_application_track_a_population_physical.py --verify-only
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb
ls -l /dev/ttyUSB1
```

Expect six tests OK and NPS1_TRACK_A_FULL1024_EXACT_PACKAGE_OFFLINE_PASS. Cold power on, verify functioning cooling, stay present, then once:

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_population_physical_XXXXXXXX")"
python3 scripts/m08_application_track_a_population_physical.py --run-full1024 --approve-cold-nps1 --out "$OUT" --uart /dev/ttyUSB1
```

Power off promptly at host completion/failure message, or immediately if cooling fails. CPU review continues offline. No automatic retry even on refusal. Expected NPS1_TRACK_A_FULL1024_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Collect original even on failure:

```bash
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_track_a_population_physical.tar.gz"
cat "$OUT/receipt/application_session_result.json"
echo "$OUT"
```

Upload original or terminal refusal if no archive. No repeat of accepted builds or prior physical runs. Next independently review actual physical original and timing/readout; audit twin comparison scope and labels separately. M08.5.4 active.
