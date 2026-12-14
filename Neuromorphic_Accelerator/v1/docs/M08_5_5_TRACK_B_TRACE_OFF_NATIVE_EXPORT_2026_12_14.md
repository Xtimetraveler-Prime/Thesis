# M08.5.5 — accepted three-image trace-off route and exact checkpoint export

2026-12-14 | PR #95 | Inspected parent/route owner revision `2cc2aa0e5a05bdd91c01dedbef223331838c89ef`. Offline only.

## Actual native route acceptance

Owner original `~/Thesis_Evidence/M08/m08_track_b_trace_off_native_route_NspTe55I/original_application_track_b_trace_off_native_route.tar.gz`, 10135478 B, SHA256 `b6867143841c1856f83ae4bc0c4e051e961464b4bcd813b3938c4a1629b19030`. Uploaded bytes independently read; 167 unique safe members, all 124 ledger entries matched exact file set, ledger SHA256 `d490846c8898b941fa59e0de4958d60408b3dd52cbfda2e918ee78022318f95c`. All 42 archived source Git blob digests found at exact owner revision (including 31 original build inputs); 11/11 route RTL snapshots byte-identical to staged RTL in nested accepted Linux original, nested Linux SHA exact `e6ec8294e5e6fc7381d94672857143e276c5874a225b3bb0cc9a0c0ef0ddf811`. Route Tcl exact SHA `4428d5b15d49766999271f4b826261f2975a9416189bc261daeca1b37f1db1b7`. Actual Vivado 2025.2 exit 0 and completion marker, route_design Complete, 100%. Actual DCP bytes not uploaded; original receipt identifies 8319659 B and SHA256 `de77674ff45704633e2d8a770062c1d16f529f64882732589889a699aaf2ae03`; owner export checks actual original and copied checkpoint before and after export.

| Metric | Trace-on accepted | Trace-off actual |
| --- | ---: | ---: |
| Total LUTs | 16150 | 11756 |
| Logic LUTs | 12838 | 11084 |
| LUTRAMs | 3312 | 672 |
| FF | 9745 | 9004 |
| Routed nets | 17829 | 13587 |
| Setup endpoints | 55203 | 32209 |
| WNS / WHS ns | +0.373 / +0.016 | +1.672 / +0.015 |

Trace-off 24166 logical nets, 13587/13587 routable fully routed, zero routing errors, zero DRC and methodology checks; pulse +3.500 ns, 9679 pulse endpoints, zero setup/hold/pulse failures and all 12 check_timing categories zero. 27.21% fewer LUTs and 79.71% fewer LUTRAMs; no measured physical speedup. PL0 only timed pair (32209 endpoints); PL1 exists as a reported clock but no paths shown, CDC report header only. Validated direct 128-bit HPM0/HP0, 99999001 Hz metadata, actual clock constraint 10 ns, retained reset and startup observer wiring, active-low fan GND through OBUF, UART MIO36..37. Not blanket CDC/reset/lifetime proof. PS init C/header/Tcl digests respectively `81271586bfe2ac139b4160f7c9f9c706b62ac1ccb7f627a2d30a783ddbbbba5a`, `f4f546b1c971a06443518c0d131524f1ddc528b42b6a1ac94eaa5793ccb3a281`, `71935b6863ab26358a56fe98d54591e43c00d723ba7fc0906f49ca15b99a54dd`; compare exact accepted protected PS inputs before reuse, no generic equivalence claim. Native route accepted at report scope. Exact previous CI 18/18 success, [actual M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49385016013/job/151993596066) all four route tests PASS, 1224 targeted tests. No reroute needed.

## New export tool

[Separate launcher](../scripts/m08_application_track_b_trace_off_export.py) and [Tcl](../scripts/m08_application_track_b_trace_off_export.tcl) derive from the accepted trace-one procedure without changing it. Exact original route/ledger/Linux/source identities, actual 12 timing categories and endpoint/utilization checks, DCP size/hash, copied project artifacts including BD/HWH/PS init/RTL/fan verified. Linux review replay permits only its explicit review_revision changing from recorded route revision to actual new revision; every other field exact. Reopen copied project and existing routed run, recheck DRC/methodology, net counts, 10ns PL0, setup/hold, fan, then write bit and XSA (exact embedded bit/HWH required). No implementation launch, hardware access or release. Four focused synthetic tests; current CI pending at commit. Preserve original project and successful export if later review fails. Do not repeat accepted Linux or route. Next boot input/PS compatibility, protected FSBL/PMU and BL31 binding, clock/package and physical gates. No board power or merge.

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
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_trace_off_export.py' -v
ROUTE_B="$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_native_route_NspTe55I"
LINUX_B="$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_off_U0eGw0mq"
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
command -v vivado
vivado -version
```

After four new tests and exact CI pass, if no successful trace-off export already exists:
```bash
EXPORT_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_native_export_XXXXXXXX")"
python3 scripts/m08_application_track_b_trace_off_export.py --route-dir "$ROUTE_B" --linux-archive "$LINUX_B/original_application_track_b_linux_build.tar.gz" --out "$EXPORT_B"
cat "$EXPORT_B/receipt/result.json"
cat "$EXPORT_B/receipt/export_checks.txt"
sha256sum "$EXPORT_B/original_application_track_b_trace_off_native_export.tar.gz"
```
Expected M08_TRACK_B_TRACE_OFF_EXPORT_REVIEW_ONLY, reroute false, all authority false. Share original export archive, preserve workspace/route originals. Stop on failure; no automatic reroute or repeat export. No physical release.
