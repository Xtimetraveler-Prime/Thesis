# M08.5.4 — packed-live native package acceptance and physical gate (2026-12-11)

Actual original `original_track_a_packed_live_pack.tar.gz`, owner-local `~/Thesis_Evidence/M08/m08_application_track_a_packed_live_pack_0PoDqmwT/`, 6646322 B SHA d0aee651512b6baa85a3598148e2a6ee5be85119e7a902431e3ac02b00bc7b72; 225 safe unique members, 193/193 ledger SHA 94fe92d097172e961d52845b36da29dbd91b6b4be27ce110fee925072f231b95. Owner 8cfbe81d98bc0cc8bc3d9f51e3caf2506bdd62bd. 102 inherited archived source inputs byte-identical to accepted trace-off package; ten new Git blob identities match owner tree. All 22 upstream files identical, all 20 effective files identical except generated binding header. Actual build exit0, zero warnings; definitions-only syntax PASS, offline XSDB smoke PASS (byte-identical prior). No hardware access.

Actual old/new ELF independently parsed, both LOAD extents RX 0x1000/57344, RW 0xf000/126976, both exactly reconstruct staged transports; RW byte-identical. Every one of 10583 disassembly words independently checked against actual ELF bytes at addresses; old/new word maps identical, no code relocation or instruction delta. Actual RX byte delta 68; replacing only prior binding and Image digests and native build timestamp (05:54:09 ->07:25:03 Dec 11 2026) reconstructs entire new RX exactly, zero unexpected bytes. Descriptor at 0xc320 and boot table at 0xc230 verified from actual segment bytes; canonical binding and actual boot/outer hashes match accepted inputs. New ELF 655208 B SHA 5142067e02285935f6cb0801cfd92fbd669c956c6d5be43666f8e0b546f90c0b, RX SHA e4020a143d6dfee02ff15dabb83c3ee80e2f229e818c16bf7b6b0e3825d070ff. Six of eight payloads identical to trace-off; changed only RX and padded Image. All eight actual payload hashes and extents match manifest; actual new bit, Image, nested export identical accepted originals. Workload header and metadata byte-identical. Exact loader delta four lines (title, bit, RX, Image hashes); one release and unchanged UART tail. Manifest SHA 57d06b5ece4c96ca80137343c40c6c06bc5203faca9399ab9bff07e28ec3c8b3; runner SHA 638534989e0939972a11d5d31628aaa9ec7e2cc242d7234ae7074d7d2742c8d8; inventory SHA 3a7c691c266c0875ae3fdca3eee0b41209a4382394eb04c14c7341e7742b16dd. Package ACCEPTED offline, no further native builds.

Owner CI actual RTL [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48801977284/job/150042132859), [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48801992883/job/150042188413), each 1054 PASS + one inherited skip, all five pack tests PASS. At initial review 16/18 successful, two read-only entry jobs pending, zero failures. No separate local transcript.

New distinct physical launcher replays exact accepted packed package, accepted trace-off physical and nested native package, previous trace-on native package and both prior trace-on guards, trace-off consumed guard, exact linked instruction/RX comparisons and eight payloads. Fresh atomic one-shot guard, unchanged quiet UART and XSDB controlling PTY workflow; no post-release debugger access; same 480s observation and 840s host backstop; exact DDR readbacks. Uses profile-aware packed reviewer (27/194/27/56576 per frame, 1024 frames, 10240 counts, 1024 predictions, 86016B capture and unchanged raw service timing). Six new tests; new exact-head CI and local preflight required. No physical result yet. No repeat accepted builds or physical controls.

Board off, after new exact-head CI:
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_packed_live_physical.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
python3 scripts/m08_application_track_a_packed_live_physical.py --verify-only
```
Expected six tests OK and NPS1_TRACK_A_FULL1024_PACKED_LIVE_EXACT_PACKAGE_OFFLINE_PASS. After both local and exact-head CI pass, cold JTAG mode (switches only while unpowered), cooling operating, close serial and hardware clients, power on supervised:
```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_packed_live_physical_XXXXXXXX")"
python3 scripts/m08_application_track_a_packed_live_physical.py --run-packed-live-full1024 --approve-cold-nps1 --out "$OUT" --uart /dev/ttyUSB1
```
Power off on completion/fault/hang/cooling issue; no automatic retry or guard deletion. Expected NPS1_TRACK_A_FULL1024_PACKED_LIVE_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Preserve/upload original_track_a_packed_live_physical.tar.gz even if failed. No physical acceptance until independent original review. Preserve frozen twin and TEST, draft PR #95 unmerged.
