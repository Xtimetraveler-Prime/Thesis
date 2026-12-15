# M08.5.5 — exact three-frame trace-off physical gate

2026-12-14. Owner original native and pack revision `a46d5d95ac1e23220e0e7d0fb3fb66f76cdbbbb3`, PR #95. Previous CI 18/18 successful; new gate CI pending.

## Independent native/package evidence

Native original `~/Thesis_Evidence/M08/m08_track_b_trace_off_tfa_native_wGfVSjgA/original_application_track_b_trace_off_tfa_native.tar.gz`, 37639562 B SHA `8ced3d322bda6cb52e5df42da89d00ebd00aa6b4962cd66ef64b5ba970329146`, 179/179 ledger verified. Pack original `~/Thesis_Evidence/M08/m08_track_b_trace_off_native_pack_sajnw89z/original_application_track_b_trace_off_native_pack.tar.gz`, 41999309 B SHA `3c5f6988eca4138b9184f827e2a23b36ee97bf14eda1e430ed46a85b211948ee`, 149/149 ledger verified. Exact nested native copy, 106 overlapping inputs byte-identical, prior five nested ledgers exact. Actual native exit0, trace-off C fixture 96/96 witness positions PASS. Independent ELF program-header extraction reproduced two LOADs and 10584/10584 disassembly machine words. ELF SHA `bab8c69a546f3759df80ae4c0661d632353053cb2d6ef740fa083fea9ba1af4f`, 655192 B; RX 57344 at 0x1000 and RW 126976 at 0xf000, exact native bytes incl zero-fill. Unique linked trace0 descriptor offset45856 and four bound payload table rows offset45616, exact canonical binding. Manifest `daac5b4cd79fc0a8c82127490496d883fbb6603f7179023f4072fb4df6db38c2`, runner `055713ec0be7bb3adae27d62638e09d14713cf8a5463e3ab5acb8ec8b7728de9`, original historical runner exact pin, inspected diff only profile header/payload pins/UART-only gate. All eight payloads exact, six aligned DDR extents 8622740 bytes, DT bound 46310 bytes plus two zero transport bytes; smoke 104 B exact prior pin. Native artifacts accepted at offline scope, not physical release.

## Exact cold gate

Distinct [launcher](../scripts/m08_application_track_b_trace_off_physical.py) pins above original, source identity at owner and current revisions, replays native and pack, checks all ten prior persistent guards and tenth archived readbacks, verifies fresh Tcl definitions-only syntax and XSDB offline smoke. Existing carrier-specific UART and quiet/exclusive preflight, atomic new guard after quiet and before XSDB, one cold release, no post-release debugger access or retry. Existing 600s host backstop and 180s UART timeout, 2MiB capture cap. All six readbacks and M08W staging records, exact bound DT prefix/transport zeros. Physical launch only explicit CLI approval with fresh output; no flash or allocation release.

[Independent reviewer](../scripts/m08_application_track_b_trace_off_uart_review.py) parses actual 2352 original pixels, full-decay eligibility, signed24 weights and previous-hidden recurrence. 3 x 84B captures, ordered frame IDs1..3, ten counts and first argmax per image, trace flag0, per-frame deltas (actual effective native header computes totals minus before): 27 commands, 6984 reads, 3429 writes, 2665728 accounted bytes per image, aggregate81/7997184. Positive raw monotonic intervals below 5s, nonoverlap, clocksource evidence and no RCU/lockup warnings. No voltage/trace fields measured. Five focused regressions cover captures, oracle, transport, exclusive guard, smoke/timer. Owner verification required, independent post-capture acceptance remains separate. Do not stage golden outputs.

## Owner-local commands

Keep board off, pull current branch fast-forward, activate .venv-p08, run from project:
```bash
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_trace_off_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
python3 scripts/m08_application_track_b_trace_off_physical.py --verify-only
```
Expected five tests PASS, exact current CI PASS, M08_TRACK_B_TRACE_OFF_EXACT_PACKAGE_OFFLINE_PASS and ten prior guards, 8622740 aligned bytes. Only after all pass: with KV260 unpowered set existing JTAG boot mode, confirm cooling, connect JTAG/UART, close competing UART clients, cold power on and supervise throughout. Use carrier-specific default UART and one explicit approval:
```bash
PHYS_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_physical_XXXXXXXX")"
python3 scripts/m08_application_track_b_trace_off_physical.py --run-trace-off --approve-cold-nps1 --out "$PHYS_B"
```
Power off on completion/fault/timeout, no retry, preserve original archive and new guard. Expected M08_TRACK_B_TRACE_OFF_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED, send original archive and application_session_result.json, uart_numeric_review.json. No physical work by assistant; no merge/frozen twin changes.
