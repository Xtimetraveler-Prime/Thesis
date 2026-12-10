# M08.5.4 — distinct trace-off native route and kernel build candidate (2026-12-10)

Previous [trace-off source](M08_5_4_TRACK_A_TRACE_OFF_SOURCE_2026_12_10.md) at c002f03f4bd92694604ee3c7cc527ffe5dac0ae5: owner reports four focused tests PASS. Actual push and PR [RTL jobs](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48666211825/job/149579926879) ([PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48666223769/job/149579967344)) each 1016 PASS + one inherited skip, Icarus 12.0, all four trace tests and both markers observed. All 18 workflows green.

New [native runner](../scripts/m08_application_track_a_trace_off_native.py) automatically finds exact accepted scheduled Linux archive SHA a8843710099056c983ef60996e5ca13f65ad0e55a145f9cf2e4ffffde60eb53a, validates ledger, source chain, original full1024 header, scheduled owner and closed config. Stages distinct trace-off source from that input. No failed physical archive needed, no original experiment/build repeated.

- Route: unchanged accepted Vivado 2025.2 Tcl, except profile/geometry report strings; exact original Tcl blob and all 11 route RTL files pinned to accepted route revision. Staged real top changes TRACE only; direct HPM0/HP0, reset observer, secure origin, fixed fan, 100 MHz and interface validation retained. Native result must have exact trace-off geometry and finite nonnegative global/register slack. Captures original logs, BD/IP/reports and unique DCP digest; retains DCP workspace. Rejects any bit/XSA/PDI. Review full DRC, methodology, timing and route reports independently; marker is not acceptance.
- Linux: exact prior effective overlay with only workload header and scheduled owner changed. Clean pinned vendor checkout; unchanged closed configuration; actual cross-compiled owner and linked vmlinux, linked raw timing/yield relocations, objcopy replay, exact config. Reuse unchanged disabled DT, initramfs and BL33 only if independently derived boot layout equals prior. No DT enable, new firmware binding, bit or physical authority. If layout changes retain build and review; do not automatically rebuild.
- New focused tests: actual generated trace-off native wrapper with HPM/HP0 BFM and independent scalar recurrence, two consecutive frames; upper response ID fault and default deny; exact Tcl/driver delta and wrong-geometry/timing/report/artifact/receipt negatives. Synthetic report is not vendor evidence. New CI and owner replay pending at publication.

Board off, from v1, run:
```bash
export PYTHONDONTWRITEBYTECODE=1
command -v cc iverilog vvp
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_trace_off_native.py' -v
```
Expected four methods OK and M08_TRACK_A_TRACE_OFF_NATIVE_TOP_RTL_PASS. After focused and exact-head CI pass, one new offline route and one new kernel-only build (distinct from accepted originals):
```bash
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
BASE="$HOME/Thesis_Evidence/M08"
ROUTE="$(mktemp -d "$BASE/m08_application_track_a_trace_off_route_XXXXXXXX")"
python3 scripts/m08_application_track_a_trace_off_native.py route --out "$ROUTE"
(cd "$ROUTE/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$ROUTE/original_track_a_trace_off_route.tar.gz"
echo "$ROUTE"
```
```bash
command -v aarch64-linux-gnu-gcc
LINUX="$(mktemp -d "$BASE/m08_application_track_a_trace_off_linux_XXXXXXXX")"
python3 scripts/m08_application_track_a_trace_off_native.py linux --out "$LINUX"
(cd "$LINUX/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$LINUX/original_track_a_trace_off_linux.tar.gz"
echo "$LINUX"
```
Expected review-only markers M08_TRACK_A_TRACE_OFF_ROUTE_REVIEW_ONLY / M08_TRACK_A_TRACE_OFF_LINUX_REVIEW_ONLY, NOT observed. Preserve originals and route workspace, share both original archives (including failures); do not rerun after a reviewer refusal. Exact new route review precedes export; compare new PS init/HWH against accepted FSBL/PMU inputs before considering reuse, new Linux/bit/profile requires new BL31 binding. No physical launcher exists. M08.5.4 remains active.
