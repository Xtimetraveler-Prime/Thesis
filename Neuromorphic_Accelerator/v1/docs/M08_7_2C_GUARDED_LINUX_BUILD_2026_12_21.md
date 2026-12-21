# M08.7.2C — guarded compact native route acceptance and disabled Linux build

2026-12-21 America/Denver. Prior functional commits 1aeb580c827f8047677eb517432f44564b74e2aa and a4eb5f69002f063e9db6493e4005e4d45d901636 each exact CI 17/17 success, job conclusions checked (detailed logs not reread). [Owner M08](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50077096439/job/154387576419), [native source M08](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50081336588/job/154402613136), [native real RTL](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50081336406/job/154402612653). Owner-local prior portable C PASS. PR96 remains open draft unmerged.

Actual owner original original_option_b_guarded_native_route.tar.gz uploaded, 649692 B SHA256 19b71337a77e1c01df581880b5ac5aa235ae0f432bcc58801ad45281614b25f5, 174 members, 134 files, 133/133 ledger verified. Route revision 66b13a6557939a925ab6575dd9ee256c8f6f06c6. Original 39 source files; independent re-execution of archived projection in scratch produced byte-exact 18 RTL files, nine owner files and Tcl. Unique DCP bytes 9566538, SHA256 3a77071f8afb7308715c764bb8730df972466915fba29e72a506158667effd05 (digest only, actual owner-local DCP not mounted). Native compact 32,16,1, 10 ns setup +0.973, hold +0.011 ns, active observer963 registers, zero routing errors, DRC/methodology0 as prior archive review. 11825 LUT,9863 FF versus accepted baseline10865/10254; implementation resource/timing delta, not measured service overhead. Accept scoped route only; no export or reroute of accepted originals. No physical release, target performance, TF-A or boot authorization. Track B guarded route not yet run.

Functional revision 31c9c1e1c0d176210bd01d47c4e75c6e2060a12a: distinct [stage](../scripts/m08_option_b_stage_guarded_linux.py), [build](../scripts/m08_option_b_build_guarded_linux.py), [tests](../tests/test_m08_option_b_guarded_linux.py). Exact accepted archive size/digest, full ledger, 39 original files against archived revision and present checkout, regenerated 18+9+Tcl projection, exact ABI/capture geometry and checkpoint identity are required before vendor clone. Reuse original admitted population reconstruction (TRAIN order1024, 26112 B weights, 802816 B pixels, no expected outputs), disabled DT, Kbuild, upstream pinned checkout and accepted kernel config, cross build and Image replay, boot layout and BL33 review. New owner sysfs option_b_profile_capture_v2, 344 B/frame, 352256 B capture, 31 PL words/10 PS buckets, trace off. Check actual owner and PID1 linked symbol extent and distinct capture paths/markers; include exact route archive and binding report in Linux receipt. Existing builder untouched; fourteen reversible copy-edit anchors checked. Scratch Clang/LLD AArch64 static PID1 compiled from actual archived projected source, readelf shows capture 0x56000, no interpreter, new markers/path present (Clang omitted GCC-only -no-pie flag; not the approved GCC native build). Full new suite/native GCC build not executed in assistant scratch: no checkout or cross GCC/vendor tree. New exact CI pending. No changes to frozen twin or all18 guards/full96/TEST seal.

Owner commands (Linux PC, existing evidence directories):

```bash
cd ~/Git/Thesis
git status --short
git switch agent/neuromorphic-accelerator-v1-phase3-lifetime
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
BASE="$HOME/Thesis_Evidence/M08"
export M08_GUARDED_ROUTE_ARCHIVE="$(find "$BASE" -type f -name original_option_b_guarded_native_route.tar.gz -exec sha256sum {} + | awk '$1=="19b71337a77e1c01df581880b5ac5aa235ae0f432bcc58801ad45281614b25f5" {print substr($0,67);exit}')"
test -f "$M08_GUARDED_ROUTE_ARCHIVE"
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_linux.py' -v
```

Expected 4 tests OK with zero local skips, route binding marker. CI may skip the optional original route check only because archive external. Stop on failure. Reuse existing full1024 population input or stage exact same admitted inputs from originals:

```bash
WEIGHT_FILE="$(find "$BASE" -type f -name track_a_input_hidden.nwb -exec sha256sum {} + | awk '$1=="2f145e025f5301640a05d114f0eefe0138528b503a6f39e1660c6bcf94ef1c9f" {print substr($0,67);exit}')"
PIXELS="$(find "$BASE" -type f -size 802816c -exec sha256sum {} + | awk '$1=="739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e" {print substr($0,67);exit}')"
test -f "$WEIGHT_FILE" && test -f "$PIXELS"
IMAGES="$(dirname "$WEIGHT_FILE")"
INPUTS="$(mktemp -d "$BASE/m08_option_b_guarded_linux_inputs_XXXXXXXX")"
WORKLOAD="$INPUTS/track_a_population"
python3 scripts/m08_option_b_prepare_package.py --hidden 32 --trace 0 --first 0 --frames 1024 --images "$IMAGES" --pixels "$PIXELS" --out "$WORKLOAD"
```

If originals outside BASE use their actual paths; no retrain, TEST or oracle regeneration. After source tests pass, established GCC toolchain and prior accepted vendor clone/config receipt required:

```bash
LINUX_A="$(mktemp -d "$BASE/m08_option_b_guarded_linux_a_XXXXXXXX")"
python3 scripts/m08_option_b_build_guarded_linux.py --route-archive "$M08_GUARDED_ROUTE_ARCHIVE" --workload "$WORKLOAD" --images "$IMAGES" --pixels "$PIXELS" --out "$LINUX_A"
cat "$LINUX_A/receipt/result.json"
echo "$LINUX_A/original_option_b_guarded_linux_build.tar.gz"
```

Expected M08_OPTION_B_GUARDED_LINUX_BUILD_ONLY_PASS; owner_enabled/physical_authorized/dt_enabled false, linux_built true. Return original archive on success or failure. New route export, protected FSBL/PMU and TF-A exact package binding only after native Linux audit, new release gate, no physical action yet. Track B separate route and Linux evidence later. No merge.
