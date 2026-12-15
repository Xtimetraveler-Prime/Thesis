# M08.5.4 — trace-off native package acceptance and physical candidate (2026-12-11)

Exact old original SHA 11a540e784def3ee5b63a5b457a8d8109455bbf590aeab4bf4edb1b06140bf25 (93027862 B, 205 members, 173/173 ledger); new original `original_track_a_trace_off_pack.tar.gz` SHA 8451845334204ffa23bf08be3b155dbba5b19f075e00c7fccba69ec395ef2870 (6303342 B, 215 members, 183/183 ledger SHA fab10a316d0eae9e726feb2c1f3847add7725bc4c3e17f33aff9dfc326b80224), owner e8817be0d3e2095867651e2694066bc10fada727. All 93 previously accepted source inputs byte-identical; nine added inputs match owner Git tree. All 22 upstream identical, 20 effective files differ only generated binding header. No build warnings. New exact-head CI 18/18; [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48786568923/job/149988364114) and [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48786578388/job/149988395970) 1029 PASS + one inherited skip, four pack tests pass.

Actual BL31 ELF SHA 14e6bceede360f37e9f3978ebb86736db86477a2f9bfe68736ca3cbf263a0429 655208 B; two LOADs identical extents RX 0x1000 57344 B, RW 0xf000 126976 B, actual RW transport byte-identical. Actual linked binding descriptor at 0xc320 and boot table 0xc230 unique; all four boot payload hashes replay. Actual old/new disassembly words checked against ELF, same function set; 10584 ->10583 words, raw address delta 8460; only binding_matches changes length (38->37 instructions). Old mov x0,#1; movk x0,#0x1200,lsl #32 becomes mov x0,#0x120000000000, retaining 64-bit comparison of trace/window; memcmp, hidden/lanes/base/reservation and failure branches retained. Outside this function 10300 paired words identical, 174 BL, 39 ADR, 22 B, 8 B.EQ and 3 ADD changes; paired branch/ADR targets map to same relocated instructions (no unmatched moved targets). Three ADD immediates subtract four for code addresses 0x49fc,0x7468,0x744c ->0x49f8,0x7464,0x7448, retaining ADRP page. No other paired instruction changes. This is comparative machine-code review, not formal equivalence proof. 30706 RX bytes differ due to relocation and data; bound geometry and boot hashes checked; no old geometry authority.

New bitstream and Image identities match accepted originals. Six of eight transport payloads byte-identical; only BL31 RX and Linux Image change, same six staging extents 6394500 B. Exact loader diff four lines: title, bit hash, RX hash, Image hash; same one release and post-release UART-only path. Actual syntax and XSDB smoke match accepted scope. Reverse APP_TRACE to reproduce entire old header byte-for-byte; metadata only profile, trace, hardware_trace, header hash. Package ACCEPTED offline.

New distinct physical launcher pins exact archive/manifest/ELF/runner/inventory/delta; replays old package validation, unchanged numerical reference, linked descriptors/delta, retained transport, loader, both consumed trace-on guards and separate one-shot guard. No old run or rebuild. Uses same exclusive UART, bounded quiet windows, dedicated XSDB PTY, one release, actual staging readbacks, capture/reference/clock/scheduling evidence. No warm retry, no allocation release. Six focused synthetic tests plus existing baseline tests; new CI/local verification pending. Board-off verify-only required before cold attempt; only after new exact-head CI and local preflight PASS. Standing owner authorization within cold supervised workflow; explicit CLI approval required. No physical result yet.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_trace_off_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
python3 scripts/m08_application_track_a_trace_off_physical.py --verify-only
```

Expected six tests OK and NPS1_TRACK_A_FULL1024_TRACE_OFF_EXACT_PACKAGE_OFFLINE_PASS. After both actual local and exact-head CI PASS, cold JTAG mode (jumpers only while unpowered), cooling operating, close PuTTY/other UART and hardware clients, power on supervised. Same intended board and UART:

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_trace_off_physical_XXXXXXXX")"
python3 scripts/m08_application_track_a_trace_off_physical.py --run-trace-off-full1024 --approve-cold-nps1 --out "$OUT" --uart /dev/ttyUSB1
```

Power off on completion/fault/hang/cooling issue; no retry. Preserve original physical archive and guard. Expected NPS1_TRACK_A_FULL1024_TRACE_OFF_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Share original archive regardless of outcome. No physical acceptance until independent review.
