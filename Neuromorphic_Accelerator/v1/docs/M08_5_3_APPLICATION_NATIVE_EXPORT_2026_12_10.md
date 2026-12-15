# M08.5.3 — NPS1 exact-checkpoint offline export candidate

The original accepted [native route and Linux](M08_5_3_APPLICATION_NATIVE_ROUTE_2026_12_10.md) are unchanged. This source increment adds a separate exact-checkpoint export runner and Tcl, not a new synthesis/route or physical package. The runner requires the exact reviewed 81-entry route archive, original Linux archive and matching 13 source blobs, the owner-local 9,008,493-byte routed DCP and the archived project BD/XCI/HWH/PS init/report identities. It copies the project, RTL snapshot and constraints into a fresh evidence workspace. The original XPR was not archived; its observed local hash is recorded, not represented as an independently accepted original hash. The copied project must resolve the implementation run and files inside the copy. Tcl opens the existing implementation only, checks the accepted route net count, timing, DRC/methodology and fan ground before bitstream and fixed XSA export. The XSA must contain exactly the exported bit and an exact accepted HWH; no extraction. Differences, missing source, nonrelocated project references, or vendor export failures stop the flow and retain a failure receipt. Native compatibility of project relocation and XSA HWH/bit identity remains to be established; do not relax the checks or reroute automatically.

Files: [runner](../scripts/m08_application_native_export.py), [Tcl](../scripts/m08_application_native_export.tcl), [tests](../tests/test_m08_application_native_export.py). Synthetic source tests exercise rejected receipt, altered project pins, symlink, copied checkpoint and XSA identity/unsafe member negatives and export-only Tcl scope. The existing M08 CI discovery includes the tests. No Vivado or real archive/DCP access in this assistant environment; exact-head CI and owner-local tests/export pending. No new RTL, physical authority, board access, ARM, firmware, kernel/DT change or performance claim.

## Exact-revision CI verification — 2026-12-10

Functional revision `c783dd2ddc985619c9daefd3b34095c8eb815160` and inspected documentation HEAD `a632e6a3fe8efbe479edb2a6fa5cdf88526d7405` each completed 18/18 workflows (9 push, 9 PR). Independently inspected functional [push job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48624583507/job/149431706602), [PR job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48624600286/job/149431762218), and checkpoint [push job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48624845655/job/149432654617), [PR job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48624862361/job/149432714919): each real Icarus 12.0 integration job ran 944 M08 tests, 943 passed and one inherited `test_real_cross_assembly_if_available` skipped (no AArch64 cross assembler/linker). All four `NativeExportTests` methods passed in each job. PR jobs checked out the integration merge ref; push jobs cover branch revisions directly. Export tests remain synthetic source validation, not Vivado execution.

Owner-local targeted replay and native export remain NOT RUN/UNAVAILABLE in this session: no actual owner checkout, Vivado executable, original route/Linux archives, owner-local DCP/project or new export archive available. No new functional change or native/physical operation is needed to resolve source CI. Next dependency is the exact one-time owner-local offline export below (if already performed, submit the existing original receipt instead of repeating it). Do not generate application boot/package inputs against a guessed or earlier XSA, or change the accepted route to compensate for an unobserved export result.

## Owner-local commands

From the active branch, after targeted source tests pass, source the installed Vivado 2025.2 settings as usual. Run only this offline export; do not launch a board test.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_native_export.py' -v
```

```bash
# Only after source tests pass and Vivado 2025.2 is available:
command -v vivado
BASE="$HOME/Thesis_Evidence/M08"
ROUTE="$BASE/m08_application_native_route_h0GdOY"
LINUX="$BASE/m08_application_linux_kj9IBA/original_application_linux_build.tar.gz"
OUT="$(mktemp -d "$BASE/m08_application_native_export_XXXXXXXX")"
python3 scripts/m08_application_native_export.py --out "$OUT" --route-dir "$ROUTE" --linux-archive "$LINUX"
# On success:
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_native_export.tar.gz"
```

Expected (not observed): four source tests OK; native status `M08_NPS1_OFFLINE_EXPORT_REVIEW_ONLY` only if exact DCP/project/bit/XSA gates pass. Stop on any failure; retain OUT and archive, including logs, and share the original export archive for review. No new firmware/package or physical release follows solely from the marker. Next: review native export, then application-specific FSBL/PS init, final DT/console, TF-A/PMU and payload binding; review memory/ownership before one-shot physical gate.
