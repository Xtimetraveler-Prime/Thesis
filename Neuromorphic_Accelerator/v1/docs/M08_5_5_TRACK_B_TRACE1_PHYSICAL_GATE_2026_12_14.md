# M08.5.5 — scaled trace-one exact cold pilot gate

2026-12-14 | Functional revision `2ac166e3b0ba2beb8ab546ce78c887f48642b9ea` | PR #95. Owner requested finish preparation before actual physical test; no hardware operation in this increment.

## Actual offline package acceptance

Owner original `~/Thesis_Evidence/M08/m08_track_b_native_pack_fJN87SVN/original_application_track_b_native_pack.tar.gz` SHA256 `c8f97b1057c23e60625d4e237dcd5105a6a54981f78b5c27e89432e3f335a4af`, owner revision `a13ac57cc6e8017eb92c94fc780078112163851d`. M08_TRACK_B_OFFLINE_PACKAGE_PREFLIGHT_ONLY, exact XSDB path /home/dna/Vivado/2025.2/Vivado/bin/xsdb, terminal smoke PASS with no board connection. Original runner SHA `cb9ba7338cb06155cf8ad23729bd5ebcc0df3558a2a5aaba366f12a179515c4b`, manifest SHA `37a49cacf6546076b875fcfef73e4bcb5761f8de88232738ce143ccd7e04dd4f`. Eight payloads, six DDR spans total9212586 B; clock disposition all 12 zero, scoped reported coverage accepted, no general CDC proof. General ABI65536, hidden1000+readout10, lanes8, trace true, frames1, 97536 B window in 1MiB reservation, 96 exchanges/LIVE, 315204 B capture, 4926 lines, 27 commands, host UART 180000 ms. All authority flags false. Owner result only, originals not accessed by assistant; exact byte replay in new local gate. [Prior package record](M08_5_5_TRACK_B_NATIVE_PACK_2026_12_14.md). Exact previous revision 18/18 CI PASS; [actual real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49369060153/job/151936611141) 1209 tests, 1207 passed/2 skips, all five pack tests pass.

## Final preparation

[Launcher](../scripts/m08_application_track_b_physical.py) replays exact package source/ledger, original native BL31/FSBL/PMU/binding/inventory, original route/Linux/clock, prior Test4 loader derivation, actual syntax and smoke evidence. Validates original workload identity and eligibility; no oracle data staged. Bound DT SHA cecf1b82a7c3861501cf8a74139ac270e2124e7f4e07e0a9f6193937536d1d7c, FDT totalsize46310 B. As required by historical word-oriented debugger transfer, append exactly two zero bytes only to transport copy, update single exact runner size/hash anchor; unchanged bound prefix and boot binding, no native rebuild. Final staged extent9212588 B, six disjoint aligned spans. Exact derived transport hash is computed from original bytes locally, not invented/pinned from pasted metadata. Recheck Tcl definitions and XSDB offline smoke. Revalidate prior eight consumed guards through existing Phase2D.2 baseline chain, exact ninth physical original and persistent guard, native/runner/manifest/readbacks; new attempt path distinct and must be absent. Verify-only uses no UART/board and creates no guard; physical path requires explicit one-shot approval and fresh output, carrier-specific UART, quiet/exclusive preflight and atomic guard before XSDB launch. Preserves established historical two-NUL settling maximum followed by full quiet window, no recovery/retry mode. New host backstop600s and UART2MiB cap, 180s structural UART collection, no change to five-second kernel image deadline. No post-release debugger access, flash, warm rearm, release of allocation or general drain claim.

[Independent validator](../scripts/m08_application_track_b_uart_review.py) parses exact original row-major signed24 weights and full-decay eligibility records, original first pixel SHA, recomputes 25 quota injection ticks + drain using previous hidden spikes, strict thresholds and first argmax. After capture compare 10 counts and prediction, 26x1010=26260 rows / 78780 fields (count/spike/voltage), 27 commands, 6984 read and 3429 write bursts and 2665728 accounted bytes, frame/trace identity, raw monotonic timestamp pair and positive <5s interval. Verify all six DDR readbacks, three M08W stage records, bound DT prefix and two zero bytes, ordered unique UART markers and CLAIM/ARM, physical timer 99.99MHz/arch_sys_counter and absence of RCU/lockup warnings. Service time includes trace and PS work; not comparable to untraced population or PL-only time. Physical result remains review-complete independent acceptance required, not automatic acceptance. Five focused tests: synthetic exact scalar/capture mutations and timing boundaries, transport alignment, exclusive attempt, wrong pack and timer scope. New CI/local preflight pending.

## Import failure correction

Owner reported SyntaxError: unmatched ')' at launcher line 128 on exact 92cafe32. All 18 CI workflows for that revision failed; actual job 151943601016 reports the same syntax error. The opening parenthesis of the multiline ninth-guard identity condition was missing. Restore the opening grouping parenthesis only; all original terms and checks retained. No execution, guard consumption, or native rebuild occurred in the reported unit-test import failure. Five existing focused tests and full corrected revision CI remain to be verified; repeat only offline tests and verify-only against the same original package.

## Archived XSDB smoke comparison correction

Owner reports all five focused tests passed in 2.050s at `3ca0cf4c334f4103dcd11f65a02c0a8bca26f2f2`. Offline gate then refused at the archived smoke comparison, after exact pack hash/ledger/source and result identity, before replaying native inputs or invoking fresh smoke. The exact corrected-revision real RTL job 151945754487 passed 1214 tests (1212 passed/2 skipped), including five focused tests; 16/18 workflows passed and two pending when inspected. The package's earlier owner-visible log contained both success messages. Raw bytes have not been inspected here; PTY framing is the leading explanation, not established fact. Accept only exact two ordered messages framed by bounded whitespace and an explicit allowlist of terminal formatting controls. Reject extra text, unknown controls, inserted control bytes inside a message, missing or duplicate markers. Retain exact archive pin, result flags, source checks and fresh XSDB smoke. Error now includes bounded repr of archived bytes for diagnosis if still refused. Add positive/negative focused fixture. No native rebuild, package edit, guard consumption or hardware operation. New six-test and exact offline verification pending.

## Owner-local final offline verification

Keep KV260 off. No rebuild or physical execution in this increment.
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb tclsh sha256sum cmp fuser
python3 scripts/m08_application_track_b_physical.py --verify-only
```
Expected six tests PASS and M08_TRACK_B_TRACE1_EXACT_PACKAGE_OFFLINE_PASS, nine prior guards, new attempt not consumed, 9212588 aligned staging bytes, two DT pad bytes, board_access and physical_authorized false. Send complete result and actual test output; if refused preserve originals and do not rerun native builds. No physical command issued in this increment. After passing verify-only and CI, use separate explicit owner cold launch instruction, supervised cooling, JTAG jumpers only while unpowered, closed competing UART clients, no raw Tcl execution. Power off after result/fault/timeout, preserve all archives and attempt records. No TEST, frozen twin modifications, merge, earlier physical replay or new optimization until scaled baseline.
