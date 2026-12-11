# M08.5.4 — packed-live native acceptance and exact export (2026-12-11)

Both uploaded originals independently accepted offline. Route `~/Thesis_Evidence/M08/m08_application_track_a_packed_live_route_vJg6PZw8/original_track_a_packed_live_route.tar.gz`, 923890 B SHA 4ae26fbc319d6a392abe03ca7b315bc77d7eee96e2d548d49473b341b5f00e20, 175 safe unique members, 129/129 ledger SHA 4607ae1f80c854a53666ee5d935e378862c78ce7cbcb5e0d79c9e126f7e8dfda. Linux `~/Thesis_Evidence/M08/m08_application_track_a_packed_live_linux_yQXO7WeB/original_track_a_packed_live_linux.tar.gz`, 7203539 B SHA 01acfdc73eb9ebb707b2a2d2121a7e4f34c099d6b28b6257de09105dbb60efb7, 125 members, 94/94 ledger SHA a37bdb2561045bc64d5cc6d26472829753b7bbc05d95ae78c9f3be11b4c3f89d. Owner eb4f1b29321a901fc735009492bfbf973d6d9991; all 43 archived inputs identical across both and Git blob identities match owner tree. Exact archived generator replay matches four candidate files. Compared directly against earlier uploaded accepted trace-off route/Linux: only bulk/control/route Tcl delta, only effective native runtime header delta, all eight upstream files and retained inputs unchanged. All six candidates match across both. CI 18/18, [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48794844212/job/150017154020), [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48794856527/job/150017195363) each 1044 PASS + one inherited skip, four native tests and packed C/RTL marker pass. No separate local transcript supplied.

## Actual implementation

Vivado 2025.2, xck26-sfvc784-2LV-c, 100 MHz PL0, 17702/17702 routable nets fully routed, zero routing errors/DRC/methodology, all twelve timing check categories zero; WNS +1.091, WHS +0.013, WPWS +3.500 ns; TNS/THS/TPWS zero, 37455 setup/hold and 12308 pulse endpoints, no failing endpoints. Fan GND OBUF A12. Total LUT 14212 (14044 logic,168 LUTRAM), FF 11969, scheduler 5670 LUT/757 FF, mover 7084 LUT/5801 FF; no BRAM/URAM/DSP. Relative to trace-off +29.64% LUT and +32.34% FF; retain this candidate for matched physical traffic experiment, no claim of net speedup. DCP 10299695 B SHA 47fc0be1b4c8264d885eed627d92034004237fa1a6520c7d58da35c3b355d4d7 (receipt only; actual checkpoint remains owner-local). HWH SHA c8d059eb07c3463fc0c4bdd9b4de501b56f64c9b6df7060fb1768e36204e31b3; complete XML tree semantically equal to actual prior trace-off HWH ignoring only root TIMESTAMP/indentation. All three PS init byte hashes equal accepted pins.

## Actual Linux

Image 5500936 B SHA 450f7cc0310ab9c0dd37e5cd3d8fb08d5758207d7f943d78a254b1cfd2e448a5; padded 6160384 B SHA 77db12c00083f9dd51406d8c50343ab628f13d244a81d6e4604781b921d28f6e. Independent ELF64 AArch64 section reconstruction of Image exact, zero padding exact. owner.o SHA 565587d0ac5815d4713b41e027d572a63e474f00e63247acd3b718255836d3b2, vmlinux SHA 5fbfb95e8eda20fbe0a0af3b20c1ada3e5c28492de2a9df96a55cbaec8b05fe7. Actual linked arrays in both owner.o and vmlinux equal prior accepted pixels 802816 B SHA 739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e, input weights 100352 B SHA 95ef0800241a23c71609e520aca933413c6ed57a4a127f114d8e0170a04e0560, output weights 1280 B SHA 3644b9a5c001b479592efdbef6e4b772182fc89cd74038019e571b15fb3700be, records 1344 B SHA 183d26f0252e1f9285ee2cec598cf24d6d5b120fc9c412abe4dfa98bba2f9a51. Owner timing/yield relocations at 23ac/2790/2820 to ktime_get_raw/ktime_get_raw/__cond_resched. Config exact 41031 B SHA 723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595. No build warnings, all build/config/replay exits 0. Effective runtime SHA cf433055d2684cefe3e015aee45fe95eff07b95372264c2569fd3776d7427d37; scheduled owner SHA 783f0e9bffc4f103111a119fcc08efcd8e5d943d0b09f5919b9a52daafe199cc and workload header SHA 50d0865a43a7d6d6401a11e35c578942331322a5ce679ab6f576868c227eaf98 unchanged. Boot spans kernel [33554432,39714816], disabled DT [100663296,100709366], initrd [102760448,102763780], BL33 [134217728,134221824], exact prior. Owner remains disabled. No new physical claim.

## Next exact export

[Runner](../scripts/m08_application_track_a_packed_live_export.py) replays exact reviewed originals and source deltas, compares HWH/PS init, requires consumed physical guards, pins actual owner DCP and all archived project/source bytes before and after copying and export. Tcl differs from original only two route counts and expected slacks; no synthesis/reroute. Verify exact bit/XSA embedded bit/HWH/PS init, derive binding from accepted trace-off physical nested native pack; only bitstream and Image hashes may change, unchanged workload/geometry/retained FSBL/PMU/DT/initrd/BL33. Five new focused tests, pending CI/local replay. No BL31 build or physical launch yet.

Board off, after new exact-head CI and local tests:
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_packed_live_export.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_packed_live_export_XXXXXXXX")"
python3 scripts/m08_application_track_a_packed_live_export.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_track_a_packed_live_export.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```
Expected five tests OK and M08_TRACK_A_PACKED_LIVE_EXPORT_BINDING_INPUTS_REVIEW_ONLY. Upload original even on failure; preserve routed workspace and export. Next independent bit/XSA/binding review, BL31-only native package, then dedicated one-shot cold physical full1024 after review. No repetition of accepted builds or physical controls. M08.5.4 remains active.
