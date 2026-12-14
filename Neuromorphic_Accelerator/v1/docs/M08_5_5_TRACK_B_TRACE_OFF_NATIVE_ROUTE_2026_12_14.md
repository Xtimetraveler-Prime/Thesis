# M08.5.5 — accepted three-image trace-off disabled Linux; distinct native route gate

2026-12-14 | PR #95 | Linux owner revision and inspected parent `cdc2915192ddfd5d0501c768a9d65ec305e89296`. New route tool is source only; board off.

## Original accepted Linux evidence

Owner original `~/Thesis_Evidence/M08/m08_track_b_linux_trace_off_U0eGw0mq/original_application_track_b_linux_build.tar.gz`, 9510289 B, SHA256 `e6ec8294e5e6fc7381d94672857143e276c5874a225b3bb0cc9a0c0ef0ddf811`. Uploaded bytes independently read: 141 safe unique members, all 110 ledger entries and exact file set matched; ledger SHA256 `ac76c8a15ae8df1e4c28ca76d06ae24f8c6835c282249762ee2d4a33a386733a`. All 31 archived input Git blob identities match the exact live parent/owner Git tree. Original header and 2352-byte pixel array hashes match the original admitted pins, effective header identical, all 13 staged hashes match the source manifest, staged owner and native header equal effective overlay. Original native command logs show exit 0. Accepted versus resolved config differs only in the previously approved GCC package string. Owner independently ran the full prior receipt reviewer with GNU cross tools and reported PASS (all flags false). Assistant additionally reopened actual owner.o/vmlinux/init.elf with readelf, checked 3136000/40000/32320/2352/252-byte arrays and linked owner/UART, actual AArch64 cond_resched relocation; independently replayed actual Image and BL33 byte-for-byte with LLVM objcopy (not the same GNU binary), verified header and exact padding. Full owner reviewer DT semantic and source replay not independently rerun in assistant container. This is accepted at disabled native Linux scope, no route or physical claim.

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| Image | 7794696 | e648d5308eedec1f2589c2fbf16ad53bb4a1bd43879b701f6a688b3af944cd46 |
| Padded Image | 8388608 | a674e4bb1de47a09cc2e8783bbed2dc618fcb0af66d0bce145382df124175859 |
| vmlinux | 8555448 | 35e2d2c3936e6e4c1d3f205592290e16753d6d46bfc605556123722fb0c50648 |
| owner.o | 3234920 | 55e60eb5ed41d59c0870beb70178b74ca9fe3c568ddcb275eba9dd4fb4f95ecd |
| Disabled DTB | 46070 | cabba2ee6e40b2f8539f3a33a08ebbb4a839d79c0aa704a8e718e640bae36e55 |
| initrd | 3348 | c4ca67c4caf67bdfefe530591f9c44b47b61049710b1b4df8540874511e1875f |
| BL33 | 152 | e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb |
| Route Tcl | 17251 | 4428d5b15d49766999271f4b826261f2975a9416189bc261daeca1b37f1db1b7 |

Actual Image runtime [0x02000000,0x02800000), 576 KiB smaller than trace-one; DT/BL33 addresses unchanged; initrd 24 B smaller. Capture 252 B for three frames. No inference time or PL resource claim. Previous functional CI at exact owner revision 18/18 success, [actual M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49382584238/job/151984939309) all five new reviewer tests passed, 1220 tests in targeted run; two known inherited/owner-only skips in prior full suite. Do not repeat accepted Linux build or source/RTL merely to resume.

## New exact route gate

[Separate trace-off launcher](../scripts/m08_application_track_b_trace_off_route.py) pins the exact archive size/hash and owner revision, all eight native payload/Tcl hashes above, exact boot spans and linked three-frame extents. It replays the existing full Linux reviewer on the same original using owner GNU cross tools, compares staged files to current pinned generator, snapshots committed source and actual RTL, invokes only exact archived route-only Tcl with Vivado 2025.2. Existing trace-one gate unchanged. Report identity now requires LIVE/1000,8,0, general 97536 B window and 10 ns clock, no programming artifact, required route/timing/DRC/CDC/PS reports and one routed checkpoint. Preserve local checkpoint and original route receipt. Negative timing remains a diagnostic, not an accepted route. The route archive is distinct, no physical or ARM authority, no bitstream/XSA. Four focused tests exercise refusal before vendor, observed archive identity/flags, exact Tcl hash and native report mutations; synthetic tests are not vendor evidence. New CI pending at commit preparation.

## Owner-local commands (board off)

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_trace_off_route.py' -v
LINUX_B="$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_off_U0eGw0mq"
ARCHIVE="$LINUX_B/original_application_track_b_linux_build.tar.gz"
sha256sum "$ARCHIVE"
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
vivado -version
```

Expected four new tests PASS. After exact new CI green and no existing completed trace-off route, run one fresh offline route:

```bash
ROUTE_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_native_route_XXXXXXXX")"
python3 scripts/m08_application_track_b_trace_off_route.py --linux-archive "$ARCHIVE" --out "$ROUTE_B"
cat "$ROUTE_B/receipt/result.json"
cat "$ROUTE_B/receipt/routed_checkpoints.json"
sha256sum "$ROUTE_B/original_application_track_b_trace_off_native_route.tar.gz"
```

Expected marker M08_TRACK_B_TRACE_OFF_NATIVE_ROUTE_REVIEW_ONLY, actual report geometry 1000,8,0, route_observed true, timing_nonnegative true desired (not observed), all authority false. Share original route archive and actual checkpoint inventory, preserve entire local directory including DCP. If failed or negative timing, preserve first output and review; no automatic retry or raw Tcl. Next review actual route/DRC/timing/clock and PS init, then exact export, protected firmware/DT binding and physical gate. No new physical release, full1024 pending, no merge.
