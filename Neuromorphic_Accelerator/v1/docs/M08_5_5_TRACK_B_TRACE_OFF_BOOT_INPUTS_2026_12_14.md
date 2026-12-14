# M08.5.5 — trace-off export accepted; boot inputs and clock review

2026-12-14 | PR #95 | exact export owner/inspected parent `a09d443514584366790edf87ae3ab4e8fa28eaf7`. Offline only.

## Accepted original evidence

Uploaded original `~/Thesis_Evidence/M08/m08_track_b_trace_off_native_export_hwUcs4mk/original_application_track_b_trace_off_native_export.tar.gz`, 12140885 B, SHA256 `993020cc5b03368e1c3ad6c3dfd22864424bcf27fcf3f5bdb154faeee978156a`. Independent review of actual bytes: 80 unique safe members, 69/69 ledger entries; nested original route and Linux byte-identical to separately uploaded originals (124/124 and 110/110 ledgers); 48/48 archived inputs match exact Git path/blob at recorded owner revision, 42 overlapping route inputs byte-identical. Actual bit header, payload extent/digest, XSA ZIP CRC, exact embedded bit and routed HWH, PS initialization and export log verified. Native result all authorization flags false, no reroute. Actual reopened report 13587/13587 routed, zero errors/DRC/methodology, 32209 setup/hold endpoints, 9679 pulse endpoints; WNS/WHS/WPWS +1.672/+0.015/+3.500 ns, zero failures. Export stdout records bitgen success, hardware platform creation, exact marker and exit0. Fan GND_OBUF_A12 owner export checks. Owner-local DCP/XPR bytes not independently accessible; export launcher verified checkpoint before/after and reports pin original digest. No native rebuild.

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| Bit | 7797842 | 97611b16f4cf99b6eb1014e9967b3058a8f1141845aa2ba56809602eae2b0dd1 |
| Bit payload (offset 150) | 7797692 | 9674a986644fe07be82aa5bd4f9c3f7cefa53249a83f54a897afcd3c550c03d5 |
| XSA | 1494706 | 82a212b08bd677c55a053db1d89a8b5120c6c73ecda93609a25469aebd43ce60 |
| HWH | embedded | 0e6077482094eb205b032ca740f43594e5b55e50602ef4bdb54d32f50d021cf7 |
| Copied XPR (receipt) | not uploaded | 9743d76e3f608ee5610adfe4655ecb33c20e15856526a4553c9b0737dc77e13e |

All three XSA PS init files byte-identical to route copies and prior protected PS pins: C `81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a`, header `f4f546b1c971a06443518c0d131524f1ddc528b42b6a1ac94eaa5793ccb3a281`, Tcl `71935b6863ab26358a56fe98d54591e43c00d723ba7fc0906f49ca15b99a54dd`. HWH unique PS, 128-bit AXI HPM0/HP0, UART1 MIO36..37, PMU GPO3 enabled/4/5 disabled, UART1/LPD bus/PL0 99.999001 MHz. Scope: compatible PS init, not yet proved linked PM config or firmware equivalence. Prior physical guards untouched.

## New increment

[Distinct boot-input launcher](../scripts/m08_application_track_b_trace_off_boot_inputs.py) pins actual export and nested originals; verifies source and report provenance and reopened route reports. Integrates distinct read-only clock topology/coverage review into boot admission, avoiding a separate owner invocation: exact PL0-only timed pair, 32209 endpoints, all 12 zero categories, direct AXI/reset/startup wiring, scoped CDC header-only. Writes clock review with report digests; retains full_timing_coverage_accepted and cdc_full_coverage_proven false (not blanket CDC/reset proof). Reuses the established final-DT semantic-delta helper and checks actual 8388608 B kernel runtime, 3348 B initrd, nonoverlap and deny/reserved memory. Fresh baseline FSBL from new exact XSA in Vitis 2025.2, six C/header pairs checked with only known wrapper. Reuse accepted PMU bytes via existing audit, require actual linked PM config words identical. No Vivado/Linux rebuild, no PMU compile. The distinct new XSA is the reason to establish fresh baseline BSP/FSBL; no proof of whole baseline binary equivalence yet. Retain workspace for protected patch and future binding, no hardware release. Seven new focused tests (five inherited boundary cases with actual synthetic DT, two clock/reopened report regressions); not native vendor evidence. New CI pending at preparation.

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
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_trace_off_boot_inputs.py' -v
EXPORT_B="$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_native_export_hwUcs4mk"
ROUTE_B="$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_native_route_NspTe55I"
LINUX_B="$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_off_U0eGw0mq"
# source actual installed Vitis 2025.2 settings64.sh if not already sourced
command -v vitis
vitis -version
command -v fdtput dtc aarch64-linux-gnu-readelf mb-objdump
```

Expected seven tests PASS. Check exact CI green, prerequisites and no existing successful trace-off boot-input original. Run once:
```bash
BOOT_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_boot_inputs_XXXXXXXX")"
python3 scripts/m08_application_track_b_trace_off_boot_inputs.py --export-archive "$EXPORT_B/original_application_track_b_trace_off_native_export.tar.gz" --route-archive "$ROUTE_B/original_application_track_b_trace_off_native_route.tar.gz" --linux-archive "$LINUX_B/original_application_track_b_linux_build.tar.gz" --out "$BOOT_B"
cat "$BOOT_B/receipt/result.json"
cat "$BOOT_B/receipt/ps_init_review.json"
cat "$BOOT_B/receipt/boot_layout.json"
cat "$BOOT_B/receipt/bsp_init_review.json"
cat "$BOOT_B/receipt/clock_review.json"
sha256sum "$BOOT_B/original_application_track_b_trace_off_boot_inputs.tar.gz"
```

Expected M08_TRACK_B_TRACE_OFF_BOOT_INPUTS_BASELINE_REVIEW_ONLY; baseline_fsbl_built/linked, dt_candidate_created and pmu_config_compatible true; pmu_rebuilt, protected_firmware_built, all authority false. Share actual output and original archive; preserve workspace. If refusal after baseline link, preserve first receipt/workspace, review same original, no automatic rebuild. Next protected FSBL and general-ABI BL31/binding then offline package and distinct one-shot physical gate. No merge, frozen twin/TEST access or hardware launch.
