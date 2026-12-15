# M08.5.4 — packed-live exact export acceptance (2026-12-11)

Original `~/Thesis_Evidence/M08/m08_application_track_a_packed_live_export_YcKcW4P5/original_track_a_packed_live_export.tar.gz` 2416826 B SHA 2db8196a3347c34040f21e44e7700108c865fef1ea8e050930eff51fa07191a0; 50 safe unique members, 44/44 ledger SHA 62f0f3b4c5eb8e324727bea11fe24611e461b701c12201b1d8e097f661bc438c. Owner f2d88dda3a7fd97b5f8e336b4c3963654b4e8df0, all 24 archived input Git blobs match owner tree. Exact owner CI 18/18, [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48800399561/job/150036559942), [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48800418099/job/150036616939), each 1049 PASS + one inherited skip; all five export tests PASS.

Actual bit 7797842 B SHA f8083c0686c422350a750acbcc6a9d55d2ea44ec9a5bb4260cd2f400df551e12. Independently parsed header nps1_application_route_wrapper;UserID=0XFFFFFFFF;Version=2025.2;SW_CRC=7bf53aad, device xck26-sfvc784-2LV-c, date 2026/12/11 time 07:18:20; payload offset 150, 7797692 B SHA 134f93ec722e7d737903694ed275a3daeeab40427f178a063cab7ebf7156a37a. XSA 1585390 B SHA 67aff7e6610fe7b035ff052112b5f814e4026ad12cc3cc7c3f623c13b978c18b, 13 members CRC PASS; embedded bit byte-identical and actual HWH/three PS init files exact accepted packed route. Export reports 17702 fully routed, zero routing errors/DRC/methodology, setup +1.091 hold +0.013 pulse +3.500 ns, zero failing endpoints, GND OBUF A12. Bitgen 0 warnings/errors, exact export marker, exit0. Actual DCP owner-local pinned by export, not uploaded. No reroute or Linux build.

Canonical binding SHA 91f31d6e4c2efcba20cb1679242986c5504469b1ef0c2f7ae812ee791d8cc21f; header 1233 B SHA 63b0b3e389b5ef3c677e2bfac1abaed761684af5b6ac430daaa67b984dbb5321. Actual boot/outer byte identities checked against uploaded Linux and prior trace-off pack. Reverse only bit and Image hashes reproduces complete prior trace-off binding. Workload header/metadata identical. Same trace0, 32/8, 4608 B window, base 0x7fe00000 reservation 1MiB, same four boot extents; retained FSBL, PMU, DT, initrd, BL33 exact. No board authorization. Export ACCEPTED offline.

Next [BL31-only runner](../scripts/m08_application_track_a_packed_live_pack.py) replays exact export and accepted native/physical receipts, consumes no guard, compares actual vendor and effective TF-A sources; only generated binding header may change. Reuse prior trace-off loader, alter title and three hashes only, maintain single release and 480s UART gate. Require identical 10583 instruction words, unchanged RW, RX allowed only two new digest byte arrays and equal-length native build timestamp; record and retain any unexpected difference for review. This is a stricter comparative guard than trace-off transition because geometry is identical. Five synthetic tests pending. No physical release. Native compiler/XSDB must run owner-local.

Board off, after exact-HEAD CI/local tests:
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_packed_live_pack.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb aarch64-linux-gnu-gcc tclsh
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_packed_live_pack_XXXXXXXX")"
python3 scripts/m08_application_track_a_packed_live_pack.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_track_a_packed_live_pack.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```
Expected five tests OK and M08_TRACK_A_PACKED_LIVE_NATIVE_PACKAGE_REVIEW_ONLY. Upload original even on failure; preserve successful compiled artifacts if any reviewer refuses. Next independent native package review and distinct cold full1024 launcher with packed numeric/traffic review. No reroute, no rebuild of accepted controls, no physical launch yet.
