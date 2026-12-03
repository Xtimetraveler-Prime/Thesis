# M08.5 — corrected XMPU native pack accepted; one cold Test3

Owner original archive 41629014 bytes SHA256 11086805971306eccc08ad0e7fc5b39b4fcf9781bf0e925d807138959cc2a132. 186 unique safe members, 155 files, 154/154 ledger; 77/77 archived source blob IDs at 277c93c0eaa5d5ba3ab232dabdee1661de3fd6c0; 18/18 workflows PASS. Original nested diagnostic physical 105, preflight 91, diagnostic native 111 ledger entries independently validated. All upstream/patched files and effective package match prior except exact XMPU header overlay. Actual make exit0, ELF linked, 10655/10655 instruction words match actual executable. BL31 652864 bytes SHA a8ee6bfaee5ac3139246122d4e7a728e1b97b8ff94fb2e2bf23293d2a810e377. Entry1000 RX file/mem57344, RW f000 file13635 mem77824. Both LOADs exact bytes including zero fill; unchanged six other payloads and bit. Linked policy 1490: reads offsets 100/104 at 1508/1528, compares 7fe00 at1514, exact MID03ff0280, cfg7 and other region disabled. Actual installer bl31_setup at5290 and52a4 loads 7fe00 for writes offsets100 and104 through m085_xw; poison, default deny, mask, cfg, prelock check, lock1 and postlock check unchanged. No full formal control-flow proof. Actual native smoke at accepted XSDB path PASS. Runner diff exactly two CSR words, two LOAD hashes and profile comment; single release and original terminal diagnostic wait preserved. Actual independent Tcl definitions-only PASS. Sandbox archived-source regression attempt could not import transitive boot_firmware_patch not in archived source set; full repository CI at build revision passed. No claim sandbox full regression pass. Native acceptance offline only, not silicon proof.

Manifest SHA b4650da577487fc968206e3570de12fc93b8b8b05a636276c1a4aff8cc246dea, runner a51d654a769a08b38c55ff93cd1f4bc3c656dc5adb480f4d6f07e2f4668c666c. Staging 5427964 bytes not accelerator traffic. Exact new physical launcher validates source and archive before persistent one-attempt reservation, original guards unchanged, no cooling-note prompt, actual exclusive UART/PTY and bounded host runner. Owner standing authorization reaffirmed. One supervised cold run only, cooling and power off on fault/completion. Preserve all raw evidence, no retry or allocation release. Success requires corrected startup, actual 66048 capture and original independent 24-value/full-pool oracle; terminal diagnostics remain nonzero workload failure. Independent physical review still required.

From v1, board off, source regression then run once on cold JTAG-mode KV260:

```bash
python3 -m unittest discover -s tests -p 'test_m08_m085_test3_xmpu*.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_m085_test3_xmpu_corrected_physical_XXXXXXXX")"
python3 scripts/m08_m085_test3_xmpu_corrected_physical.py --run-test3-xmpu-corrected --approve-cold-test3 --out "$OUT" --uart /dev/ttyUSB1
```

Upload original_test3_xmpu_corrected_physical.tar.gz on any outcome. Previous attempts consumed, no rebuilding PMU/bit or BL31. M08.5 active, PR95 draft/unmerged. Prior correction reasoning: [source](M08_5_TEST3_XMPU_ADDRESS_CORRECTION_2026_12_02.md).
