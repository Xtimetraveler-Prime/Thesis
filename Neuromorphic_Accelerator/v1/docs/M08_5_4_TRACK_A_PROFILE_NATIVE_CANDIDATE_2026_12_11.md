# M08.5.4 — timing profile native Linux/PID1 and binding-input candidate (2026-12-11)

Owner reports all five previous profiling tests PASS. Exact prior HEAD 1edc3d3bd9bc7fb4c0f3c76324c44e36ae173a68 18/18 GitHub Actions success; source profiling C/RTL result recorded in [source contract](M08_5_4_TRACK_A_PROFILE_SOURCE_2026_12_11.md). Proceed on existing draft #95; no accepted run repeated.

## Native integration decision

Reuse accepted trace-off PL bit SHA ed53ec5e7c137799ae1d17c2af035519e8661cc5d79bd0c079ad94e40e5b3b6c, exact accepted route/export, protected FSBL, PMU and BL33. The new Linux runtime/owner/accountant overlay is generated from original exact trace-on workload through validated trace-off source transform, compared against the native trace-off source, and restricted to two modified files plus one new header. No changed neural/RTL source or allocation, no rebuild of unchanged DT/BL33/PL/FSBL/PMU. A new Linux Image and new output-only PID1 are required. PID1 has an exact compile-time capture extent and EOF check; old binary cannot consume the new record. New initramfs generated using unchanged deterministic cpio source. If initramfs length changes, only the exact accepted bound DT chosen initrd-end property may change, with byte/semantic comparison and range validation. Disabled DT remains unchanged. New canonical secure boot binding permits only Image/initrd and if necessary DT size/hash changes. BL31 must later be rebuilt with that binding and independently reviewed, not reused as-is. No firmware build or runnable debugger loader in this increment.

[Native runner](../scripts/m08_application_track_a_profile_native.py) verifies accepted original trace-off physical, native and route receipts and frozen source chain, and consumed trace-on/trace-off/packed guards. It clones the original pinned local Linux source, requires exact vendor inputs and config, builds kernel and PID1, retains actual object/vmlinux/disassembly/Image and config, requires linked symbols and exact capture/data extents and raw-clock/reschedule relocations, replays Image objcopy and validates original reserved-memory boundaries. These checks do not prove native execution or instruction equivalence; independent review of actual output is mandatory. Rebuilt Image may have a larger footprint; the actual header and safe range are recorded rather than silently reusing the old transport extent. Build failure keeps original partial receipt; if binding review refuses after a successful build, retain existing native output for repair, not automatic rebuild.

## UART envelope

New capture 217088 B, 3392 lines ×64 B; 434176 hex digits, 440960 body bytes including CRLF, approximately 38.28 s ideal 115200 8N1 wire serialization (not measured). Prior cap 262144 B cannot hold this. Distinct proposed cap 524288 B, 83328 B remaining for startup/log overhead. Proposed 600 s after release and 960 s host backstop; prior 480/840 s. These are bounded conservative candidate values, not a guarantee or physical duration prediction. Per-frame 5 s deadline, exclusive UART, actual cooling, one-shot release and all fail-closed protection unchanged. Offline gate derivation only; future launcher must enforce the same exact cap/shape/timeouts on Tcl and host, review actual serial/boot evidence and use a new guard. New Python capture parser preserves prior marker/order/CLAIM/ARM/fault checks and rejects malformed/truncated/oversize streams. Profile numerical/timing review remains separate.

## Owner-local verification and native command

Board off. After checking current CI:

    python3 -m unittest discover -s tests -p 'test_m08_application_track_a_profile_native.py' -v

Expected five tests OK (synthetic source/admission only). Native Linux command requires the existing original accepted archives and original pinned Linux checkout under ~/Thesis_Evidence/M08, gcc/make/flex/bison/bc and aarch64-linux-gnu-{gcc,readelf,objdump,objcopy,ld}. No Vivado needed.

    BASE="$HOME/Thesis_Evidence/M08"
    OUT="$(mktemp -d "$BASE/m08_application_track_a_profile_native_XXXXXXXX")"
    python3 scripts/m08_application_track_a_profile_native.py --out "$OUT"
    (cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
    sha256sum "$OUT/original_track_a_profile_native.tar.gz"
    cat "$OUT/receipt/result.json"
    echo "$OUT"

Expected M08_TRACK_A_PROFILE_NATIVE_BINDING_INPUTS_REVIEW_ONLY, not observed until native owner run. Share original archive (including on failure), preserve workspace. Do not repeat prior accepted builds/runs, or launch any new package. Next independent native review then BL31-only binding/build and distinct package/physical release review. Current source tests and GitHub Actions do not perform native or physical work.

Functional candidate revision: `22512a4f70b98701246a33f244cd85a03a7af30b`. Initial exact-functional CI inspection: 10/18 workflows SUCCESS, 8 in progress, including both real RTL workflows. No native build or new physical result observed.
