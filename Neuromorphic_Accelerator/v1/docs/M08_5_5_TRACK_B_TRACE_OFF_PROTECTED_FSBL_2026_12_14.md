# M08.5.5 — three-image trace-off baseline accepted and protected FSBL binding

2026-12-14 | PR #95 | inspected parent/owner baseline revision `63c27e68b2681967297c270cb0fbf36c6d0f0dfc`. Offline only.

## Actual baseline and clock evidence

Owner original `~/Thesis_Evidence/M08/m08_track_b_trace_off_boot_inputs_7G0teomN/original_application_track_b_trace_off_boot_inputs.tar.gz`, 25581516 B, SHA256 `e26b86ff05d778cbed39b1c473bb7aa0658cd1191a07d88d570675536851f40a`. Independently inspected actual bytes, 183 unique safe members, all 128 ledger files exact, ledger SHA `1becaaefb5a467c1df9c201728c4325efc530c35f9076ae04e103f650f301c12`; 59/59 source blob digests found in exact Git revision. Original nested export, route, Linux digests and ledgers exact, seven Linux payload/metadata files and effective workload header byte-identical. Vitis log actual link of fsbl.elf and platform build success, baseline completion marker and exit0. Both archived ELF copies byte-identical. ELF 420960 B SHA `9273d674463571350e7c585e0a94935a9f26634ff50017a49396d98205b80cb4`; actual ELF PT_LOAD bytes at 0xfffcc300 match 1772 B linked config and original PMU reviewed config SHA `3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4`. Nested PMU original SHA `7e55ff7cf536f42c5fc261ddf3ea48ebbeb94e32a7cec6941fb13dfb41c5fdec`, PMU ELF SHA `8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f`. Six C and six header BSP copies owner PASS, known exact wrapper; actual IPI metadata matches prior. Candidate DT 46310 B SHA `f389e5de6f89ae3fdf0d9ca0742cc930c833a0c9909b105592616fee1d048c68`, kernel [33554432,41943040), DT [100663296,100709606), initrd [102760448,102763796), BL33 [134217728,134221824), BL31 [0,2097152), DMA [2145386496,2146435072). Owner nonoverlap checks PASS. Clock review actual PL0-only timed pair 32209 endpoints, zero failures and all 12 categories zero, direct 128-bit AXI, 99999001 Hz metadata, CDC header only (no blanket CDC or full timing coverage proof). Exact corrected commit 18/18 CI successful. Preserve earlier environment refusal archive SHA `3efb8958048158367b4c026cc55c21b2b007c3840ded51407fb764aeae957e25` (missing Vitis, no build). Do not repeat baseline, Linux, Vivado or PMU.

## Next increment

[Protected FSBL builder](../scripts/m08_application_track_b_trace_off_protected_fsbl.py) distinct from accepted trace-one gate. Replays exact baseline original, source and nested originals, linked config, BSP/init and IPI, clock receipt, DT byte replay and exact layout. Checks local workspace against archived originals before modifying only existing FSBL sources in place (native CMake absolute paths). Applies already reviewed DDR protection/hardened/volatile handoff patches in same order; checks changed-source native compile/link, fixed handoff symbol, preserved PM config and changed ELF. Generates exact trace-off binding for 1000 hidden/8 lanes/97536 B window/1MiB reservation, hashes Image, candidate DT, initrd, BL33, bit, accepted PMU, new FSBL and original three-frame workload header. No new BL31, no boot or physical authority. Five focused tests adapted from trace-one, including strict rejection message/profile/pixel identity. New CI and owner native protected build pending. Retain all 96 lifetime exchanges; no merge or frozen twin changes. After new FSBL evidence, build general-ABI BL31 with new binding, package and exact three-image physical gate. New profile requires actual resulting hashes; do not substitute trace-one firmware or repeat consumed pilot.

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
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_trace_off_protected_fsbl.py' -v
command -v vitis fdtput dtc aarch64-linux-gnu-readelf
vitis -version
```

Expected five tests PASS. After exact new CI and local checks, reuse successful original baseline workspace; no baseline regeneration. Existing Vitis 2025.2 environment and compiler companion required.

```bash
BOOT_B="$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_boot_inputs_7G0teomN"
FSBL_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_protected_fsbl_XXXXXXXX")"
python3 scripts/m08_application_track_b_trace_off_protected_fsbl.py --baseline "$BOOT_B/original_application_track_b_trace_off_boot_inputs.tar.gz" --out "$FSBL_B"
cat "$FSBL_B/receipt/result.json"
cat "$FSBL_B/receipt/binding/binding.json"
sha256sum "$FSBL_B/original_application_track_b_trace_off_protected_fsbl.tar.gz"
```

Expected M08_TRACK_B_TRACE_OFF_PROTECTED_FSBL_BINDING_REVIEW_ONLY; baseline_recovered/workspace_modified/protected_fsbl_built/binding_created true; pmu_rebuilt/bl31_built and all authority false. Share original archive and output. If error, preserve first receipt and patched workspace, do not rerun native compile automatically. No board access.
