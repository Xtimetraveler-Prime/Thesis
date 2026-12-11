# M08.5.3 — recover native baseline, protected FSBL and NPS1 boot binding

## Independently reviewed original boot-input receipt (2026-12-10)

Owner supplied original `m08_application_boot_inputs_uWjbsK9Z/original_application_boot_inputs.tar.gz`, 7,522,022 bytes, SHA256 `8ababa16fc72af5734e4284fbbe4c20e5d4ead88e585ecf3940b85d90e69053d`. 126 safe unique archive members; 77/77 ledger entries and exact file set, ledger SHA256 `7aea688361ffeb8278d70e17885311e1d36d2beaf0703bf03749c8afefb4644c`. All 15 archived source Git blob identities independently matched at exact owner revision `2e7e2fa805b6271f65d9b37f44951f5b5e52c450`. Functional predecessor 4b469b2 18/18 CI success; owner revision 17/18 (M05 push [run](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48628569943/job/149445931007) failed package installation: unable to locate iverilog, exit 100; PR M05 succeeded). No numerical failure inferred from package-install failure.

The original status remains INCOMPLETE with error `generated BSP PS init differs: psu_init.h`; do not rewrite it. Actual Vitis 2025.2 native log shows 27/27 FSBL steps, real link, platform build finished, standalone return marker and exit=0. Actual ELF copies are identical; AArch64 executable 420,528 bytes SHA256 `2a04879d21b4bd4bd7967ec6d277ec7fb5fa2adc787aa5459a566cc92c5c4d57`. Independent symbol-table extraction from ELF (not just readelf text) yields 1,772 bytes at 0xfffcc2c0, exact 443-word config SHA256 `3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4`, equal to previously reviewed console configuration. ATFHandoffParams is reported at 0xfffe9e00, 136 bytes. Native baseline accepted, not protected firmware.

All six generated psu_init.c files match XSA C exactly. Five generated headers match XSA header exactly; only FSBL-local psu_init.h has the exact 24-byte prefix `#include "xfsbl_hw.h"\n\n;` prepended to otherwise identical bytes (FSBL header SHA256 `c0da3691e2d4961f786251ca34e39d080752a11deb0c12d5ca132520af8e2635`). Actual compile log identifies xfsbl_hw.h as prior definition of CRL_APB_RST_LPD_TOP; macro redefinition warning, successful link. No general whitespace/comment tolerance. XPAR IPI metadata reports APU FF300000/mask1/buffer2, PMU target mask0x10000/buffer7; this matches earlier reviewed configuration, not live IPI. Original XSA and bit were independently byte-compared against previously uploaded export archive. Original Linux archive itself not resupplied; Image/padded Image hashes match previous record. Workload, DT and payload identities will also be replayed against original Linux archive locally.

Native DT 46,310 bytes SHA256 `2b71d813f292e9d5e779c6831b1ddf6a264cc1c23a3f8c7c1e68e318a242327e`: independently parsed old/new FDT, exactly two added fixed-clock nodes (99,999,001 Hz; phandles 0x9c/0x9d), owner status okay, UART clocks replaced and old assigned-clocks/power-domains/resets removed, chosen bootargs and initrd extent changed, fan disabled; no removed nodes or other property changes, identical memory reservation table and boot CPU. UART status, clock-names and stdout-path already equal desired values. Low 2 MiB BL31 reservation and protected 0x7fe00000..0x7ff00000 unchanged. Actual planned extents Image 0x02000000..0x02500000, DT 0x06000000..0x0600b4e6, initrd 0x06200000..0x06200d1c, BL33 reserved 0x08000000..0x08001000. No boot/ARM/board access. Candidate DT accepted offline only.

## New protected FSBL increment

[Recovery and native build runner](../scripts/m08_application_protected_fsbl.py) admits only this exact original archive and exact recorded refusal, verifies all source pins, actual linked baseline config, exact header transformation in only one FSBL-local path, IPI metadata, original export/route/Linux identities, exact DT byte replay and ranges. Reuses previously accepted protected PMU through existing accepted_pmu validator (actual MicroBlaze ELF, config in LOAD, source, native build, safety macros and disassembly), additionally demands new FSBL config equal PMU config. This is conditional offline compatibility, not new PMU compile or physical safety proof.

The actual archived vendor xfsbl_handoff.c and xfsbl_misc_drivers.c match existing pinned blobs (c7e35c1d and 0033e5f1). Replayed harden.patch_handoff on actual bytes in assistant Python: exact intermediate SHA256 cabeae1d63dcb02336d36fc967eb53586b977c2537d1f1b66c8466c0bd846cbf, the accepted input to existing volatile patch. New runner composes existing PMU-required misc patch and harden then volatile handoff patch. Verifies retained original workspace's archived generated sources, ELF, config and build mappings before changes; existing CMake absolute paths mean use same new application workspace, not old Test4 workspace or a copied stale path. Preserve immutable original archive and baseline ELF; only change two sources/add two headers, then existing Vitis/Ninja target fsbl.elf. Require both actual source compile observations, native link, changed ELF, exact linked PM config and fixed OCM handoff symbol. No baseline rebuild. Binding generated only after native success from exact padded Linux, final DT, initrd, BL33, new FSBL, accepted bit and PMU, and original workload header. Expected header is not BL31 self-hash or package/boot authority. New TF-A build still pending, no launcher or hardware release. If post-build review fails, preserve actual native result and do not rebuild automatically.

Four focused [source tests](../tests/test_m08_application_protected_fsbl.py) cover wrong archive, exact wrapper mutation/location/count, workspace drift and existing-patch composition. Functional source/test revision `7137e7aefcae40fd36dc5a47aad1dceedbdac9c4`; Both actual [push integration job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48630454712/job/149452637806) and [PR integration job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48630467337/job/149452684757) passed all four new tests, each 952 M08 tests (951 PASS, one inherited AArch64 cross-assembly skip), with real Icarus 12.0. At last inspection 15/18 workflows passed, three running. Native protected build not established by these tests. No Vitis available to assistant; original baseline build accepted without repeating; new protected native build NOT RUN.

## Owner-local commands

From existing branch, board off:

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_protected_fsbl.py' -v
```

Expected four tests OK. Stop on failure. Source installed Vitis/Vivado 2025.2 settings as usual; requires vitis, fdtput, aarch64-linux-gnu-readelf and previous PMU compiler companion mb-objdump. No Vivado invoked.

```bash
BASE="$HOME/Thesis_Evidence/M08"
BASELINE="$BASE/m08_application_boot_inputs_uWjbsK9Z/original_application_boot_inputs.tar.gz"
OUT="$(mktemp -d "$BASE/m08_application_protected_fsbl_XXXXXXXX")"
python3 scripts/m08_application_protected_fsbl.py --out "$OUT" --baseline "$BASELINE"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_protected_fsbl.tar.gz"
cat "$OUT/receipt/result.json"
```

Expected (not observed) `M08_NPS1_PROTECTED_FSBL_BINDING_REVIEW_ONLY`. Upload original new archive even on failure, retain exact workspace and original receipts; no automatic retry. Next review actual protected FSBL, PMU and binding, implement application TF-A native build and exact full boot package. M08.5.3 remains active.
