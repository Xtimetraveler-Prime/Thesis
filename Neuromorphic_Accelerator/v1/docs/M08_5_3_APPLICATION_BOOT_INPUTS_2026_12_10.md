# M08.5.3 — NPS1 exact export acceptance and native boot-input integration

## Original offline export accepted (not a physical package)

Owner supplied original `m08_application_native_export_rX5T7liu/original_application_native_export.tar.gz`, 1,953,965 bytes, SHA256 `8f1b34bc128fe0b79ff0373180fe390f1058d0fa3fc90acbab508b97671b602a`. Independently inspected uploaded bytes: 19/19 ledger entries and exact file set, unique safe regular members; ledger SHA256 `031890332b600013036fd29d744e1c74732d0721da69be8139d00d1d28c10c45`. Six archived input Git blobs all match exact owner revision `e75423e0e896392cb978203f72eb38f45ae7ed79` (18/18 CI successful). Original route/Linux/checkpoint identities agree with [accepted offline route](M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md). Actual Vivado 2025.2 stdout contains standalone export completion marker, successful bitgen, fixed hardware-platform export, exit=0. Original project and DCP not independently uploaded again; native exporter reports their checked identity. No new route, Linux rebuild, board access or release.

| Artifact | Bytes | SHA256 |
| --- | ---: | --- |
| bit | 7797842 | 239382e5213b6709fe6116fda4b8b574c6f3309ad261b91e38381b7b83fdfc34 |
| bit payload | 7797692 | 7cc2a300096804b3682399a05080fc46e7e468043420a0b15155af864f88d2d8 |
| XSA | 1519982 | 51a93b6abaa83fb5c8b011aebb3fae76452a767a55e105dce20e5f918fb79632 |
| HWH | 187892 | b77f8d34e58fa3c9641cfe8b1b5b4d2367fbf05f37acee34d1c3be3533b273c8 |
| psu_init.c | 727380 | 81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a |
| psu_init.h | 1381546 | f4f546b1c971a06443518c0d131524f1ddc528b42b6a1ac94eaa5793ccb3a281 |
| psu_init.tcl | 708450 | 71935b6863ab26358a56fe98d54591e43c00d723ba7fc0906f49ca15b99a54dd |

XSA CRC check, unique safe names and embedded bit byte equality observed. Actual HWH identity agrees with exporter receipt (original route HWH comparison performed by owner exporter, not independently replayed against the original route archive in this session). HWH PS parameters UART1 enabled MIO36/37, UART1/LPD/PL0 99.999001 MHz, GPO3 enabled and GPO4/5 disabled; HPM0 and HP0 128-bit. XSA metadata part xck26-sfvc784-2LV-c, board 1.4, fixed platform, expected top, FULL_BIT. XSA PS init C is byte-hash identical to earlier accepted console init; this suggests compatible PS configuration but does not authenticate a new BSP/FSBL/PMU or physical reset. Re-observed native 15664/15664 routed, zero routing errors, setup +1.219 ns, hold +0.015 ns, pulse-width +3.500 ns, 0 failures, all 12 check_timing categories zero, separate DRC/methodology zero, fan GND_OBUF_A12 marker. XSA metadata says pre_synth/Post-Synthesis; the actual bit and native reports establish routed export, not that label alone. Export accepted only offline; preserve originals.

## Implemented next increment

New [boot-input runner](../scripts/m08_application_boot_inputs.py) takes the exact three accepted original archives. Pins new export and ledger, compares embedded bit, HWH and all three PS init files against accepted route, verifies original Linux and workload. It uses the actual XSA-derived console rates, builds a new offline DT candidate from accepted disabled DT, enables only application owner and UART1, disables legacy PWM fan node, uses two fixed clocks, removes obsolete firmware-dependent UART properties, sets fixed chosen/console/initrd properties. Validates entire parsed tree against the exact property delta, preserves protected 1 MiB reservation, BL31 low reservation, other nodes, single CPU and disabled firmware, checks boot extents/range overlap. Copies unchanged Image/padded Image, initrd, BL33 and original inputs. Candidate DT is not authorization to load or boot.

New fresh Vitis platform baseline is generated from exact XSA with existing offline Vitis 2025.2 script; no old workspace mutation, no Vivado invocation. Gate requires actual native FSBL link log and AArch64 executable, independently extracts exact 443-word console PM configuration from linked ELF using existing checked symbol parser, requires generated BSP psu_init.c/h byte match, preserves native build artifacts. Baseline is **not** protected/volatile FSBL, does not claim PMU safety, no TF-A build or package gate yet. Need review actual generated BSP/config and FSBL source; then apply exact protection/handoff changes and establish PMU compatibility (reuse unchanged accepted protected PMU only with independently established compatibility, otherwise build needed changed firmware). Final binding and application TF-A build must follow actual final payload identities; no Test4 bit/BL31/old allocation reuse. No new loader or physical access. If native baseline fails after a successful build, inspect retained original and workspace rather than repeat it.

[Four focused tests](../tests/test_m08_application_boot_inputs.py) cover exact archive rejection, synthetic XSA PS/clock/init mutation, native log/link rejection and actual synthetic DTB transformation via dtc/fdtput with scope and rearm negatives. Functional source+tests revision `4b469b22cca0c6f4ce5645dbf101cf64f28282f6`; Both actual [push RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48628059640/job/149444106597) and [PR RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48628082908/job/149444189624) passed all four new methods, each 948 M08 tests (947 PASS, one inherited skip), with Icarus 12.0 and real dtc/fdtput on a synthetic DT. At last check 16/18 workflows successful, two still running. No native Vitis claim. Native Vitis and owner-local archives (other than supplied export) unavailable to assistant; no native test execution claimed. No RTL or frozen model changes.

## Owner-local commands

Board remains off; no physical launch. From existing branch after pull:

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_boot_inputs.py' -v
```

Expected four tests OK; stop on failure. Install device-tree-compiler if absent. Source installed Vivado/Vitis 2025.2 environment as usual (no Vivado invoked), confirm vitis, dtc, fdtput, aarch64-linux-gnu-readelf. Then once:

```bash
BASE="$HOME/Thesis_Evidence/M08"
EXPORT="$BASE/m08_application_native_export_rX5T7liu/original_application_native_export.tar.gz"
ROUTE="$BASE/m08_application_native_route_h0GdOY/original_application_native_route.tar.gz"
LINUX="$BASE/m08_application_linux_kj9IBA/original_application_linux_build.tar.gz"
OUT="$(mktemp -d "$BASE/m08_application_boot_inputs_XXXXXXXX")"
python3 scripts/m08_application_boot_inputs.py --out "$OUT" --export-archive "$EXPORT" --route-archive "$ROUTE" --linux-archive "$LINUX"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_boot_inputs.tar.gz"
cat "$OUT/receipt/result.json"
```

Expected (not observed) `M08_NPS1_BOOT_INPUTS_BASELINE_REVIEW_ONLY`. Upload original boot-input archive even on failure; keep generated Vitis workspace intact. Do not rebuild accepted export/route/Linux or run a board test. Next: independently review actual DT, generated BSP and linked FSBL/config and implement protected boot firmware plus final binding and application BL31. M08.5.3 remains active.
