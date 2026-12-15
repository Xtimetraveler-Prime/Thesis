# M08.5.5 — selected ordinal1023 trace Linux/binding preparation

2026-12-15 | PR #95 | inspected parent 59a43d8aa2fcbc7a2188479e51e3af2b10f1ae19. Initial source implementation verified in CI; owner first attempt refused before native compilation, corrected source CI and native verification pending, no physical result.

The [population acceptance](M08_5_5_TRACK_B_FULL1024_PHYSICAL_ACCEPTANCE_AND_COMPARISON_2026_12_15.md) and [trace-one acceptance](M08_5_5_TRACK_B_TRACE1_PHYSICAL_ACCEPTANCE_2026_12_14.md) remain unchanged. The new [offline builder](../scripts/m08_application_track_b_selected_trace_linux.py) checks both pinned physical archives/ledgers, source identities, exact pack/staged bytes and prior readbacks, and the tenth/twelfth persistent guard copies. It reopens the pinned trace-one Linux original and replays its source admission. Selects final 784 bytes only, compares the header derived independently from trace-on ordinal0 and trace-off full1024 (all other weight/record/header bytes must match), and validates the original scalar row order and selected input. Independent host-only recurrence must match ten counts/prediction, produces 26260 rows and 78780 fields, and cross-checks the accepted final untraced raw row. Original scalar FNV is recorded but its scope is not reproduced by this step. No oracle outputs in effective device source.

Build only workload-dependent Linux using the original trace-enabled configuration/upstream pins; require actual owner and linked Image evidence, exact source overlay except workload header, actual 315120-byte trace workspace and 315204-byte capture symbols, exact Image replay and boot memory bounds. Reuse the exact original PID1/initrd, BL33, bitstream, protected FSBL and PMU; regenerate the DT from unchanged disabled original and require byte identity to previously bound DT. Generate fresh trusted binding (not BL31), archive inputs and results even on failure. No vendor FPGA/Vitis, board interaction, new release, or allocation-release authorization.

Six focused tests exercise double derivation, invalid input/metadata, independent synthetic recurrence causality, final untraced row cross-check, geometry and original SHA refusal. The metadata fixture mocks the recurrence; real recurrence runs separately in test and with exact owner data during native prep. Existing CI wildcard discovers the new tests. No private owner archive or native cross-compiler is accessible in the assistant runtime; exact trained derivation and build remain owner-local. No new hardware permission or change to accepted records. The later exact cold gate must independently verify **all twelve** persistent prior guards (not merely the two checked by this prep).

## Exact-functional CI verification (2026-12-15)

Functional revision `2a514784ff2298dcc9b31d71d23cb69ac4e4e6c5`: all **18/18** push/PR workflows completed successfully (nine each). Independently read the actual [push M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49559147708/job/152593747871) and [PR M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49559163364/job/152593805069) logs. Both ran all six focused selected-trace tests successfully, 1278 M08 tests (1275 passed, 3 skipped), 40 inherited M07 tests passed, and full shared-import discovery of 2164 tests (2161 passed, 3 skipped). Icarus 12.0 was installed and real inherited RTL regressions ran. Skips: owner-only frozen assets not in Git, unavailable AArch64 cross assembler/linker, unavailable real U-Boot/DT tools. The selected-trace tests are source-only, not native compilation or exact trained recurrence evidence. The actual builder, independent recurrence, frozen-pool parser and original Linux replay checks were reviewed at this revision; no new defect established by this review.

The owner-local selected Linux original, existing physical archives/guards, native Linux checkout and cross-compiler are not accessible in this session. No selected native execution or independent selected original inspection is claimed. The next gate is one owner-local Linux/binding preparation from the existing accepted inputs (or submission of its existing original if already run), followed by review of actual bytes before implementing the distinct BL31/pack gates. Do not regenerate a completed receipt, reroute/rebuild the trace-on outer artifacts, or replay physical experiments. This status update changes documentation only.

## First owner refusal and source correction (2026-12-15)

Actual uploaded first selected-trace receipt: `~/Thesis_Evidence/M08/m08_track_b_selected_trace_linux_i1ukuXHg/original_application_track_b_selected_trace_linux.tar.gz`, SHA256 `e274bbeb9a593f6705d943ff8954061feaaecb44e374ed135958987330b43579`. Independently opened 157 unique safe members; all 146/146 ledger entries matched, ledger SHA `e1e0b3b20a299f9249470dca0fc85b7edc64aa007822ef0519db44c41a6f9394`. Owner revision `474d1ebe2675c430431a8d06c7ce20988b50aafe`; archived builder Git blob `e6e90ba8db2edb770440d4dbcda28a8ad7cfe26b` matches GitHub. Actual result INCOMPLETE, error "not accepted ordinal1023 pixels"; every build/release flag false. No selected reference, owner memory or binding generated. Earlier CI used synthetic fixture digests and did not exercise the production literal.

Root cause: the handwritten selected pixel SHA literal `a20102b38cf5fc2f33c1c98e051ea2151acb64a262cd879c30d5fe52743e1` has 61 hexadecimal characters, impossible for SHA256. Do not guess missing characters. The corrected builder admits the unchanged full1024 original and SHA-pinned scalar oracle (including row ledger and all 1024 row/pixel/index checks) *before* selecting the row. It obtains the selected digest from that authenticated ordinal1023 row, validates its 64-character lowercase-hex form and fixed TRAIN index/count/prediction, hashes the exact selected 784-byte slice, and independently checks the derived header's recurrence pixels. Workload, reference and result metadata carry the authenticated full digest. Both header derivations, full archive/pack/guard identities, independent recurrence and geometry gates remain intact. No new data selection, oracle access on device or weakened pin. Seven focused tests include malformed digest and wrong digest rejection and a synthetic 1024-row admission using the real full-population validator (including repinned-fixture wrong-row rejection). Corrected functional CI and native results pending. Preserve the first failure and use one fresh offline preparation only after corrected source verification; the accepted originals remain unchanged.

## Owner-local verification (KV260 off)

From the active branch (preserve local changes, no force):
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git fetch origin
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_selected_trace_linux.py' -v
```

Expected seven tests OK; the prior functional revision's CI is historical, not the corrected revision's result. Require corrected exact-head CI green before one fresh offline preparation. Stop on local failure or a functional revision mismatch. Only after source verification, use the original owner-local files (do not regenerate). Locate the exact trace-one Linux original with the SHA below; do not choose trace-off Linux.

```bash
BASE="$HOME/Thesis_Evidence/M08"
FULL="$BASE/m08_track_b_full1024_physical_Tmmn1DjD/original_application_track_b_full1024_physical.tar.gz"
PILOT="$BASE/m08_track_b_trace1_physical_VzqBuCIt/original_application_track_b_trace1_physical.tar.gz"
find "$BASE" -type f -name original_application_track_b_linux_build.tar.gz -exec sha256sum {} +
read -r -p "Exact trace-one Linux original path (SHA 782faa0fd456e168523682f3ac95f9999dadf315adf6f655ad448bc3fda2f85e): " LINUX
sha256sum "$FULL" "$PILOT" "$LINUX"
command -v git make gcc flex bison bc dtc fdtput aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objcopy aarch64-linux-gnu-objdump
OUT="$(mktemp -d "$BASE/m08_track_b_selected_trace_linux_XXXXXXXX")"
python3 scripts/m08_application_track_b_selected_trace_linux.py --physical "$FULL" --pilot-original "$PILOT" --linux-original "$LINUX" --out "$OUT"
cat "$OUT/receipt/result.json"
cat "$OUT/receipt/comparison_only_reference.json"
cat "$OUT/receipt/owner_memory.json"
cat "$OUT/receipt/binding/binding.json"
sha256sum "$OUT/original_application_track_b_selected_trace_linux.tar.gz"
```

Expected (not yet observed) M08_TRACK_B_SELECTED_TRACE_LINUX_BINDING_REVIEW_ONLY with linux_built/binding_created true; physical/BL31/FSBL/PMU/bitstream actions false. Preserve receipt even on failure; share original archive and result for independent review, not a repeated native run. Next: exact new binding/BL31 and pack gate only after native evidence review, then distinct selected physical gate with all prior guards; never launch either consumed script.
