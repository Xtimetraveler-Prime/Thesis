# M08.5.5 — scaled trace1 baseline boot acceptance and protected FSBL binding

2026-12-14 | Functional revision `be74a3faa4093a931c87af6bfecb3adda439a840` | PR #95. Offline only.

## Owner baseline result

Owner reported M08_TRACK_B_BOOT_INPUTS_BASELINE_REVIEW_ONLY after restoring Vitis 2025.2. Original `~/Thesis_Evidence/M08/m08_track_b_boot_inputs_trace_on_ujvVpxkL/original_application_track_b_boot_inputs.tar.gz`, SHA256 `988fe25ff6c1d272c6ac7aafd55042fa1de4fc9ab39e3e4ebf5388d2944e8873`. Expected baseline build revision `d49d8f8249790e645421115cb94a0ab7ad0f838c` (not independently observed in pasted output). Baseline FSBL SHA `6499d4cb87c24e2d30a0b2e3cc4c7d82a74c20a663ce1ea7dce5160a20b36435`; linked XPm_ConfigObject at 0xfffcc300, bytes SHA `3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4`; identical to accepted PMU config. PMU SHA `8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f`; no PMU build. All three PS init hashes equal previous protected profile, six C and six header copies passed exact wrapper-only rule. UART and PCLK 99999001 Hz. Candidate DT SHA `cecf1b82a7c3861501cf8a74139ac270e2124e7f4e07e0a9f6193937536d1d7c`, 46310 B. Kernel runtime 8978432 B, spans kernel [33554432,42532864), DT [100663296,100709606), initrd [102760448,102763820), BL33 [134217728,134221824); BL31 [0,2097152), application DMA [2145386496,2146435072), distinct PMU reservation [2146435072,2147483648). All reported boot intervals nonoverlap and inside low RAM. Owner gate passed, original archive and workspace not opened by assistant. All physical flags false. Preserve previous missing-Vitis failures, original Linux/route/export and baseline; no rebuild. [Prior baseline builder](M08_5_5_TRACK_B_BOOT_INPUTS_2026_12_14.md). Exact previous HEAD CI 18/18 PASS, [real job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49360842005/job/151907210861) 1189 tests, 1187 passed/2 skips, five new tests passed.

## New increment

[Protected FSBL builder](../scripts/m08_application_track_b_protected_fsbl.py) accepts exact reported baseline archive and expected revision, replays ledger, source identity, native compile/link and all PS/BSP-init evidence, linked AArch64 ELF config, IPI metadata, nested export/route/Linux and workload, candidate DT byte replay and boot layout. Reuses accepted PMU receipt and disassembly audit, requires same actual PM config bytes. Exact workspace check before mutation; original generated CMake paths are absolute, so patch only the existing verified FSBL source workspace in place, preserving original archive and baseline ELF/source copies. Apply the existing reviewed DDR protection, hardened handoff and volatile startup patches in their established order, with exact handoff headers, run only the existing native Ninja FSBL target. Require actual changed-source compile/link, changed ELF, identical linked PM config bytes, fixed handoff symbol at 0xfffe9e00. Generate expected boot binding for 1000 hidden, 8 lanes, trace1, window 97536, 1 MiB reservation; hash original padded Image, candidate DT, initrd, BL33, exact bit, reused PMU, new protected FSBL and original workload header. No BL31 build, no physical authorization, no Linux/PMU/Vivado/baseline rerun. Five focused tests cover wrong archive, wrapper, mutation gate, exact baseline scope/geometry and patch order; new CI and owner native protected FSBL pending. If reviewer fails after a successful link, preserve existing workspace and receipt; never repeat completed native build simply to resolve review.

## Owner-local commands

Keep KV260 off; existing Vitis 2025.2 environment in same shell, actual cross readelf and fdtput, accepted PMU original and original compiler companion mb-objdump. 
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_protected_fsbl.py' -v
command -v vitis fdtput aarch64-linux-gnu-readelf
vitis -version
```
Expected five tests PASS. Stop if Vitis unavailable or not 2025.2.
```bash
BOOT_B="$HOME/Thesis_Evidence/M08/m08_track_b_boot_inputs_trace_on_ujvVpxkL"
FSBL_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_protected_fsbl_trace_on_XXXXXXXX")"
python3 scripts/m08_application_track_b_protected_fsbl.py --baseline "$BOOT_B/original_application_track_b_boot_inputs.tar.gz" --out "$FSBL_B"
cat "$FSBL_B/receipt/result.json"
cat "$FSBL_B/receipt/binding/binding.json"
sha256sum "$FSBL_B/original_application_track_b_protected_fsbl.tar.gz"
```
Expected M08_TRACK_B_PROTECTED_FSBL_BINDING_REVIEW_ONLY, baseline_recovered/workspace_modified/protected_fsbl_built/binding_created true, pmu_rebuilt/bl31_built and physical/boot/arm/board flags false. Retain exact original baseline archive and patched workspace, share result, binding and archive SHA; on error share first relevant log, do not automatically rerun. Also send existing `$HOME/Thesis_Evidence/M08/m08_track_b_native_route_trace_on_TtkukhWf/receipt/route_cdc.rpt` for remaining native review. Next compatible retained 96-exchange BL31 build and exact package preflight; no board or prior repeat, no merge, frozen twin/TEST changes.
