# M08.5.5 — distinct scaled disabled Linux build and route preparation

2026-12-14 | Functional revision `897d49abc87abe4e01cb00443443753cc6fb1cac` | PR #95. Native build tooling only; board off; no programming artifacts or physical release.

## Prior gate accepted at reported scope

At session-start HEAD `9ed941ab94dcc5493e248c8e8c87116ea4182c61`, the [actual real C/RTL push job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49334102978/job/151811013682) passed all eight new native source tests and the full 1172-test suite (1170 passed, two inherited/owner-only skips). Both actual new top trace modes and disabled top passed. Owner supplied successful staging stdout and full manifest; original admission header SHA `c45d03a4cd3587bda61e606e51e83945a8809887d4d8ef81fa55d35d31b51473`, directory `~/Thesis_Evidence/M08/m08_track_b_source_20261214T161510Z`. Both profiles have the expected geometry, counters, allocation, capture sizes and false authorization. The owner did not paste the focused unit-test log, so rely on actual CI rather than inventing a local test pass. Staged bytes not independently opened here; new builder replays every source byte against the generator and pins the owner-reported top/owner digests. Original trained C/RTL gate remains accepted at owner-reported scope. See [prior record](M08_5_5_TRACK_B_NATIVE_GEOMETRY_SOURCE_2026_12_14.md).

## Implementation and scope

[New build tool](../scripts/m08_application_track_b_linux.py) derives a distinct offline Linux build path from the previously reviewed disabled Linux procedure without modifying accepted sources. It verifies both staged profiles, exact source bytes and all manifest fields, exact original three-frame admission header and original pixel SHA. Trace-on pilot uses the first 784 bytes of the existing three-frame pool prefix and changes only APP_FRAMES, APP_TRACE and app_pixels in the pinned header; trace-off keeps the exact original three-frame header. No golden results in the device workload. Keep the original files unchanged. Both profiles supported, but build trace-on first and review its real receipt before further work. Avoid unnecessary parallel native builds.

The tool checks committed source inputs, clones the existing pinned local vendor Git object into a fresh workspace, reuses the exact accepted closed Linux configuration, overlays the new static owner and original NAP1 runtime, builds actual AArch64 Linux and replays Image objcopy. It checks the owner symbol sizes (3,136,000 B input weights, 40,000 B readout weights, 32,320 B records, 784 B/image pixels, 315,204 B capture for trace-on/one, 315,120 B trace workspace; trace-off capture 252 B for three), linked inter-frame scheduling, actual ARM64 Image header size/entry, disabled DT and sole 1 MiB allocation. Output-only PID1 uses profile-specific capture size, exact BL33 entry stub, actual padded Image length; DT/RAM/reserved and non-overlap checked with original helpers. This is build/admission evidence only, not final native LOAD/protection verification. BL31 reservation remains reserved, not rebuilt. Retain all 96 lifetime exchanges; no replacement, new firmware binding or physical qualification.

The tool also derives route-only Tcl for the exact chosen scaled top from the pinned original topology script, preserving direct 128-bit interfaces, retained reset, fan, startup, timing/DRC/CDC reports and no bitstream/XSA output. Tcl is archived, **not executed**. A separately checked route launcher must bind the actual successful Linux receipt, source snapshot and exact SHA before running Vivado 2025.2. No route/bitstream acceptance inherited. Do not manually invoke the generated Tcl at this checkpoint.

[Four new tests](../tests/test_m08_application_track_b_linux.py) exercise owner-reported stage replay and mutations, exact pixel-selection logic with synthetic fixture (production pin unchanged), distinct route-only Tcl, and symbol extent parser mutations. No native build or vendor simulation claimed by these tests. New exact-head CI pending at checkpoint; no assistant checkout/toolchain or original local archives. Build failure must preserve the original receipt; if only reviewer fails, repair review against existing build rather than rebuilding automatically.

## Owner-local commands

KV260 off. Use the original source staging directory and admission directory. Do not rerun earlier accepted tests or regenerate staging. Check branch first and preserve local changes.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_linux.py' -v
```

Expected four tests PASS (not yet observed). Stop on failure. Locate the exact existing NATIVE_SOURCE if shell variable lost:

```bash
ADMISSION="$HOME/Thesis_Evidence/M08/m08_track_b_source_20261214T161510Z"
echo "$NATIVE_SOURCE"
find "$HOME/Thesis_Evidence/M08" -maxdepth 2 -path '*/m08_track_b_native_source_*/manifest.json' -print
```

If needed set NATIVE_SOURCE to the original manifest parent, not a new directory. Verify the required offline tools (existing vendor checkout/accepted archives also needed):

```bash
for tool in git make gcc flex bison bc dtc fdtoverlay aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objdump aarch64-linux-gnu-objcopy aarch64-linux-gnu-ld; do
    command -v "$tool" || break
done
```

Build only the one-image trace-on pilot first:

```bash
LINUX_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_on_XXXXXXXX")"
python3 scripts/m08_application_track_b_linux.py --admission "$ADMISSION" --native-source "$NATIVE_SOURCE" --profile trace_on --out "$LINUX_B"
cat "$LINUX_B/receipt/result.json"
sha256sum "$LINUX_B/original_application_track_b_linux_build.tar.gz"
```

Expected status `M08_TRACK_B_DISABLED_LINUX_BUILD_ONLY_PASS`, actual linux_built true, route_prepared true, owner_enabled/dt_enabled/vivado_run/bitstream_created/firmware_binding/physical_authorized false. Share the original archive for independent review (or result, memory/layout JSON and SHA for initial diagnosis); on failure share existing receipt/result and first failing log, no automatic rebuild. No hardware manager, Vivado route or programming now.

## Next boundary

Review the actual new archive, exact source/effective overlay, actual Linux image memory bounds and disabled DT. Implement the exact route receipt gate and run distinct offline Vivado route only after that review; then assess DRC/timing and compatible boot/firmware binding, before any new physical gate. Preserve nine consumed guards, frozen twin, original TRAIN population and sealed TEST. No merge or board operation.

## Follow-up — exact observed Ubuntu GCC package revision

Owner first scaled native attempt at `2cba392fa72e79970a8a997222d224e7083d9606`: `~/Thesis_Evidence/M08/m08_track_b_linux_trace_on_kCl1eB8Q/original_application_track_b_linux_build.tar.gz`, owner-reported SHA256 `5115d7ed219014dc003b0e467bc9db0b1d2cb09276a058c3ea8b41847fe5f6f5`. Preserve the directory and archive unchanged. Original result INCOMPLETE, error "resolved config drift"; olddefconfig exit 0, kernel Image compile not entered, no native/physical authorization. Original archive not independently opened here. Owner's read-only diff shows exactly one changed line: CONFIG_CC_VERSION_TEXT from "aarch64-linux-gnu-gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0" to "aarch64-linux-gnu-gcc (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0". GCC numeric version 130300 and CLANG_VERSION 0 unchanged. Compiler log matches new version; owner reports ld 2.42 and host GCC 13.3.0 package 24.04.2. This establishes an observed config metadata delta, not identical compiler binaries or equivalent code generation.

Exact prior published HEAD `2cba392fa72e79970a8a997222d224e7083d9606` CI: 18/18 successful; [actual real C/RTL push job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49335414272/job/151815792826) 1176 tests, 1174 passed/2 skipped, four new Linux source tests passed. This does not certify native compilation.

Functional correction `3a7add4127420d21c3c65a1c1836602f2f90b694`: Track B builder alone accepts the original pinned config byte-for-byte or that one exact line replacement and verifies the actual compiler log's version and successful exit. All other bytes must match, including feature flags and other metadata; no arbitrary normalization or version wildcard. Retain accepted.config, actual prebuild.config, compiler.txt and config_review.json (both config SHA256s, log SHA256, explicit non-equivalence statement), and final resolved.config. Require exact equality with admitted resolved bytes after Image replay and at terminal success, not the old metadata string. Original vendor/config pins, Track A scripts, native Image/DT/range checks, firmware/physical gates unchanged. New test covers both admissible cases and refusal for unreviewed compiler, numeric/feature/whitespace/duplicate changes, mismatched/failing compiler log, and post-admission drift. New exact-head CI and actual native build pending at checkpoint; assistant has not run the repository suite or vendor tools.

### Owner-local recovery (supersedes earlier build command only)

Keep original failed archive; no successful native build to repeat. KV260 off. Use the existing admitted and staged source directories. Run:

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_linux.py' -v
```

Expected five tests pass; stop on failure. Then use a fresh build directory:

```bash
ADMISSION="$HOME/Thesis_Evidence/M08/m08_track_b_source_20261214T161510Z"
NATIVE_SOURCE="$HOME/Thesis_Evidence/M08/m08_track_b_native_source_20261214T162506Z"
LINUX_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_on_XXXXXXXX")"
python3 scripts/m08_application_track_b_linux.py --admission "$ADMISSION" --native-source "$NATIVE_SOURCE" --profile trace_on --out "$LINUX_B"
cat "$LINUX_B/receipt/result.json"
cat "$LINUX_B/receipt/config_review.json"
sha256sum "$LINUX_B/original_application_track_b_linux_build.tar.gz"
```

On success additionally share owner_memory.json and boot_layout.json plus original archive for independent review. Expected classification EXACT_OBSERVED_UBUNTU_GCC_PACKAGE_REVISION_ONLY and M08_TRACK_B_DISABLED_LINUX_BUILD_ONLY_PASS, all physical flags false. Any new difference or subsequent failure: preserve the new receipt and diagnose; no automatic rebuild, no route Tcl invocation, no board operation. Next task remains actual scaled disabled Linux receipt review and exact route admission.
