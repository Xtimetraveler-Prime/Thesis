# M08.5.5 — scaled trace1 native export and baseline boot inputs

2026-12-14 | Functional revision `a4f3c53d16864cf2f276793cb933a3493d03f096` | PR #95. Offline only.

## Actual owner export and utilization

Owner reports M08_TRACK_B_OFFLINE_EXPORT_REVIEW_ONLY, no reroute, board, boot or arm authority. Original successful export `~/Thesis_Evidence/M08/m08_track_b_native_export_trace_on_0IhhSn9K/original_application_track_b_native_export.tar.gz`, SHA256 `f9fe42ba95d9304abf4d0a0a232ccb13a6e1e85d214aaa89be5835ff8e064ebd`. Bit 7797842 B SHA `dfc4aaffa77a52888208ed2d7d45e463217dc23498f9e363559365466d7faa61`, payload 7797692 B SHA `4fbe0e5f3d794c2825f7adf91a9a32bb28ed22a0510c06957f1bf2d36a94ce78`, XSA 1606483 B SHA `a0ef2209e1a63a2b5b37f2b14f652d046568ae05be7681e791dd610f5a924624`, embedded HWH SHA `c142dcb9bebd92c05d58b003c1cc2f681f258333ba7c7666030033528a22957c`. Exact prior Linux/route/DCP and XPR unchanged. Export checks max +0.373, min +0.016 ns, fan GND_OBUF_A12, physical_release NO. Owner output only; actual archive and revision not independently opened here. New gate allows only the expected docs-only recovery revision or its identical functional export parent; verifies archived inputs against both recorded/current source. Preserve successful and first failed export; do not repeat.

Actual routed hierarchical utilization reported: top 16150 LUTs (12838 logic, 3312 LUTRAM), 9745 FFs, 0 SRL, RAMB36, RAMB18, URAM and DSP. Accelerator 16140 LUTs and 9730 FF; bulk 14966 LUTs (11654 logic, 3312 LUTRAM), 8590 FF. Bulk ~92.7% of top LUTs. Distributed RAM and paging with eight lanes support scaled geometry without one neuron circuit per logical neuron. No speedup or physical performance claim; preserve architecture until baseline. Prior timing +0.373/+0.016 ns, pulse +3.5 ns, zero DRC/methodology/routing errors. CDC/PS protection still need actual review. [Prior export and CI record](M08_5_5_TRACK_B_NATIVE_EXPORT_2026_12_14.md), exact functional checkpoint 18/18 CI PASS, 1182 passed/2 skips.

## New boot-input increment

[Builder](../scripts/m08_application_track_b_boot_inputs.py) pins successful export and nested route/Linux originals; replays ledgers and committed inputs, route report provenance, exact bit/XSA/HWH/payload digests and native export log. Requires prior protected PS initialization hashes for C/header/Tcl and exact match to scaled route plus actual HWH UART/AXI/clock metadata (99,999,001 Hz). This is deliberately a strict compatibility condition: if PS init changed, inspect exact differences before reuse; do not assume equal clock alone establishes compatibility. Reuses existing final DT semantic-delta helper, enables only the static owner in an offline candidate, fixed console clocks and fan disabled in Linux, retains deny-only nodes and 1 MiB DMA/BL31 reservation, checks actual scaled kernel runtime and nonoverlap. No Linux build or Vivado export.

Build fresh Vitis 2025.2 standalone A53 baseline FSBL from exact scaled XSA. Reuse prior accepted PMU artifact through its existing native audit (no compile), require linked PM configuration words byte-identical to prior PMU configuration. Validate all six C/header copies each, allowing only the known exact FSBL-local header wrapper from prior Vitis run. Archive actual linked baseline, PM config, native logs, source workspace evidence, PS init and DT; preserve original fresh workspace for later protected FSBL patch. Baseline FSBL is not protected/released; BL31 not built, no new lifetime binding. Five tests (synthetic HWH, real synthetic FDT delta, wrong export rejection, baseline link evidence and known wrapper/PM config mutations); no assistant native run, new CI pending. If any review fails after actual FSBL link, preserve workspace/receipt, repair review instead of automatically rebuilding. If prior PS hashes differ stop before native compile. Next step exact protected FSBL and retained 96-exchange firmware binding after actual evidence.

## Owner-local commands

Keep KV260 off. Source installed Vitis 2025.2 settings and compiler environment in same shell. The known installed compiler path from owner output is `$HOME/Vivado/2025.2/gnu/aarch64/lin/aarch64-none/bin`; use existing Vitis installation, not another version.
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -2 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_boot_inputs.py' -v
```
Expected five tests PASS. Check `command -v vitis`, `vitis -version`, `command -v fdtput dtc aarch64-linux-gnu-readelf`. Existing protected PMU archive and original compiler companion mb-objdump required. Then:
```bash
EXPORT_B="$HOME/Thesis_Evidence/M08/m08_track_b_native_export_trace_on_0IhhSn9K"
ROUTE_B="$HOME/Thesis_Evidence/M08/m08_track_b_native_route_trace_on_TtkukhWf"
LINUX_B="$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_on_PZsffaDK"
BOOT_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_boot_inputs_trace_on_XXXXXXXX")"
python3 scripts/m08_application_track_b_boot_inputs.py --export-archive "$EXPORT_B/original_application_track_b_native_export.tar.gz" --route-archive "$ROUTE_B/original_application_track_b_native_route.tar.gz" --linux-archive "$LINUX_B/original_application_track_b_linux_build.tar.gz" --out "$BOOT_B"
cat "$BOOT_B/receipt/result.json"
sha256sum "$BOOT_B/original_application_track_b_boot_inputs.tar.gz"
```
Expected M08_TRACK_B_BOOT_INPUTS_BASELINE_REVIEW_ONLY, baseline_fsbl_built/linked, dt_candidate_created and pmu_config_compatible true, protected_firmware_built and physical/boot/arm/board flags false. Share result, ps_init_review.json, boot_layout.json, bsp_init_review.json and original archive SHA; retain workspace and exact archives. On failure share result and relevant log, no automatic native rebuild. Also share existing `$ROUTE_B/receipt/route_cdc.rpt` (not timing paths) for remaining native review. No programming, bitstream rerun, merge, frozen twin or TEST access; preserve nine consumed guards and all 96 lifetime exchanges.
