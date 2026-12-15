# M08.5 — diagnostic Test3 preflight accepted; one cold attempt authorized

Original owner preflight archive 33641716B SHA256 1c38a2314095941fe8450ec6604c69ffa5b5c6640888e23b1e5b664e6a4f0908. Independently inspected 102 safe unique members, 92 regular files, 91/91 SHA ledger; 70/70 archived source Git blob identities at 8dd61613a411b63a5d0225cb40f74eb2c2fc9a9a. CI 18/18 at this preflight source revision. Exact native original 3b93c0c6... and consumed prior Test3 preflight d9e12f9f... verified. Actual native result PASS; manifest SHA469417a402781ffb2d3d6c5c8e63cb263955d2b39692694ba63f9f5b6622d04f. Eight payloads, new PMU and two BL31 LOADs exact against native ELF (including zero-fill); all other five payloads and bit byte-identical to old Test3. Six staging ranges 5427964B. Actual XSDB terminal smoke PASS at /home/dna/Vivado/2025.2/Vivado/bin/xsdb, no target connection. Independently replayed direct runner transform byte-exact, 23583B SHA17916fee846501080557ee810c40ec10ab225feace5c3afb66b28f6277e1baaf, actual sandbox Tcl definitions-only PASS, one release and only UART thereafter.

Owner standing physical authorization explicitly reaffirmed; authorize one supervised cold diagnostic attempt using only the distinct launcher scripts/m08_m085_test3_diagnostic_physical.py after source checks. Do not repeat previous Test3, Tests1/2 or builds. Launcher automatically finds exact preflight under M08, rechecks native/prior provenance and source identities, reserves distinct persistent exclusive attempt before UART/XSDB, retains old guard untouched, privately stages exact payloads, uses original exclusive UART/PTY and bounded runner. Operator cooling observation recorded. Diagnostic COMPLETE or UNAVAILABLE with original failure+retained owner/idle is still nonzero workload failure; raw incomplete evidence preserved. Successful capture requires old independent numeric oracle, still not independently accepted physical DDR. No warm reuse, no allocation release or post-release debugger access. If reset, panic, thermal or cooling issue, stop/power off; no retry. First fault could be absent or earlier than active-generation gate; preserve original. No measured physical bus counts.

Board off: pull current branch, run diagnostic tests, source accepted XSDB settings. Verify JTAG boot and UART device, supervise cooling and cold power-on. Run once with fresh directory:

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_m085_test3_diagnostic_physical_XXXXXXXX")"
read -r -p "Actual cooling observation: " COOLING
python3 scripts/m08_m085_test3_diagnostic_physical.py --run-test3-diagnostic --approve-cold-test3 --out "$OUT" --uart /dev/ttyUSB1 --cooling-note "$COOLING"
```

Power off promptly on completion/fault. Upload original_test3_diagnostic_physical.tar.gz whether rc0 or rc1, report actual cooling during/after; preserve attempt guard. No subsequent attempt before original evidence review. M08.5 remains active.
