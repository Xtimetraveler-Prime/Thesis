# M08.6.4 — Track B native timing ACCEPTED; exact offline export and disabled Linux pilot

2026-12-16 America/Denver | PR #96 | routed functional revision `94c9fbf26278ca9ef2a8a99e00dd28235d30ef7b`. Native route acceptance only, not bitstream or physical acceptance.

## Independent review

Original `~/Thesis_Evidence/M08/m08_option_b_native_route_b_KkOMUToz/original_option_b_native_route.tar.gz`, 577988 B, SHA256 `af7333a09366166f063c5c2ba1926e4db0291a68778f9a65b7a3aac37e2ebbc6`; 122 unique safe members, 86 files, 85/85 complete ledger, ledger SHA256 `61e2f14b27efc921ca904d89228c3a9adb44970c45990ddb1180b8c6162f4d51`. All 19 captured source Git blob identities independently match exact routed tree. Vivado 2025.2, xck26-sfvc784-2LV-c. Route-only status, no board access, bit/XSA absent. Checkpoint remains owner-local (13604711 B; SHA256 receipt `fac5b1045d66121bfb22fc60a9005f40e9ab7f6c6c38b45072fd5a4ee5e87c70`); verify bytes before export.

| Metric | First | Second | Third | Fourth ACCEPTED |
|---|---:|---:|---:|---:|
| WNS ns | -1.208 | -0.213 | -1.283 | +0.492 |
| WHS ns | +0.016 | +0.004 | +0.012 | +0.011 |
| TNS ns | -15602.125 | -0.688 | -1397.327 | 0 |
| Setup-failing endpoints | 49349 | 4 | 6362 | 0 |

THS/TPWS zero, WPWS +3.500ns, 56268 timed setup/hold endpoints, 17707 pulse-width endpoints, all constraints met; all twelve check_timing categories zero. Two propagated 10ns clocks, only PL0 timed paths, clean clock interaction, empty CDC report (not generic CDC proof). All 27737 routable nets routed, zero errors. DRC only DPOP-3/4 on weight-reader req_offset1 DSP, methodology0. Worst path failed_reg to control CSR bit0, 27 logic levels, 9.324ns (2.927 logic/6.397 route). No timing waiver. Hold margin remains small; preserve accepted exact DCP, no reroute.

18695 LUTs (17671 logic, 1024 LUTRAM), 16232 FF, 1 DSP, 0 BRAM/URAM. First failure 39523 LUT / 49480 FF; measured reductions 52.698% / 67.195% across all repairs. Accumulator hierarchy shows 576 LUTRAM, consistent with reset-free validity-qualified storage; no exclusive attribution to one change. No new physical speedup or energy claim.

Exact routed revision CI17/17 PASS; actual [host](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49859469748/job/153640037077) and [real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49859469614/job/153640036947) logs reviewed last turn: 1396/1399 M08, 2282/2285 full, 1397/1399 real RTL; accumulator sums210/5050 and fault11, argmax1792 each, causal tick fault8, protected6, status8. Owner uploaded `axi_prediction_bank_replay.json` 1269 B SHA256 `f6a9dd9d443866f9ef3160982c6114b5d966698a82cdfc937ee9e16b22600dbe`, exact previously accepted report digest, ordinal0 pixel SHA `5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3`. Traced/untraced A2625 beats/1413 bursts/42000 B cycles38249/38227; B77845/6559/1245520 cycles475848/475829; empty zero DDR, cycles21532/51519. Script requires actual three-frame/78-tick independent oracle and fault marker for both. Report lacks revision field; association relies on owner's executed command, not embedded provenance. No repeated trained replay or route required.

## Next implementable increment

New [scaled export](../scripts/m08_option_b_track_b_export.py) and [Tcl](../scripts/m08_option_b_track_b_export.tcl) derive from accepted compact exact-checkpoint export without editing it. Pin route SHA/size, exact source revision and current committed unchanged 19 route inputs, original DCP hash/size, original BD/HWH/IP and captured project files, fan XDC and wrapper. Copy project to fresh separate workspace, check original and copy before/after; open existing impl_1 only, assert relocation, exact part/board/top, original clock/slacks/counts, two reviewed DSP warnings only, clean methodology and timing coverage, fan GND/OBUF/A12 before export. Write bit and fixed XSA, re-review reopened reports and require bit header plus exact embedded bit and HWH from accepted route. Output review-only archive even on failure. No synthesis/reroute, boot, arm, DT enable or board. [Tests](../tests/test_m08_option_b_track_b_export.py) exercise failure guards.

Decision: export and existing disabled Linux build can proceed as independent offline tasks, instead of forcing Linux acceptance before bit generation. Neither grants binding or physical authority. Both exact archives must be independently reviewed before FSBL/PMU, TF-A, capture oracle and cold physical pilot. Existing [scaled-capable Linux source](../scripts/m08_option_b_build_linux.py) reconstructs exact ordinal0 806656-byte weight payload and 784-byte pixels; traced pilot capture 630308 B (26*1010*24+68), disabled owner, same protected 1 MiB pool. Reuse original admitted NWB1, original pixel pool (SHA 739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e), accepted vendor checkout/config. No golden output staged. Do not build scaled population yet. New source tests and exact new CI pending; vendor tools owner-local.

## Owner verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_export.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_linux_source.py' -v
```

After focused tests and exact-head CI pass, run both independent offline tasks; stop on any failed prerequisite.

```bash
BASE="$HOME/Thesis_Evidence/M08"
ROUTE_B="$BASE/m08_option_b_native_route_b_KkOMUToz"
which vivado
vivado -version | head -n 4
EXPORT_B=$(mktemp -d "$BASE/m08_option_b_track_b_export_XXXXXXXX")
python3 scripts/m08_option_b_track_b_export.py --route-dir "$ROUTE_B" --out "$EXPORT_B"
cat "$EXPORT_B/receipt/result.json"
sha256sum "$EXPORT_B/original_option_b_track_b_export.tar.gz"
```

Expected `M08_OPTION_B_TRACK_B_OFFLINE_EXPORT_REVIEW_ONLY`, all authorization flags false, reroute false, Linux binding false. Preserve original route workspace unchanged; submit original export archive even if failure. No original DCP regeneration.

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$BASE/m08_option_b_weights_9CDxP4fu"
: "${PIXELS:?Set PIXELS to original frozen 1024-image pool}"
test -d "$OUT/nwb1" && test -f "$PIXELS"
sha256sum "$PIXELS"
PILOT_B=$(mktemp -d "$BASE/m08_option_b_track_b_pilot_XXXXXXXX")
python3 scripts/m08_option_b_prepare_package.py --images "$OUT/nwb1" --pixels "$PIXELS" --hidden 1000 --trace 1 --first 0 --frames 1 --out "$PILOT_B/workload"
LINUX_B=$(mktemp -d "$BASE/m08_option_b_linux_b_XXXXXXXX")
python3 scripts/m08_option_b_build_linux.py --workload "$PILOT_B/workload" --images "$OUT/nwb1" --pixels "$PIXELS" --out "$LINUX_B"
cat "$LINUX_B/receipt/result.json"
sha256sum "$LINUX_B/original_option_b_linux_build.tar.gz"
```

Check full pixel pool digest before preparing; stop if it differs. Expected `M08_OPTION_B_INPUT_PACKAGE_REVIEW_ONLY`, then `M08_OPTION_B_LINUX_BUILD_ONLY_PASS`, owner/dt disabled, no BL31 or board. Submit original Linux archive even if failure. Retain all15 consumed guards, all96 exchanges/LIVE, three failed routes, accepted compact artifacts, sealed TEST and frozen twin. M08.6.4 ACTIVE until scaled pilot and population acceptance; M08.7 pending. No merge, physical launch, allocation release, flash or warm rearm.
