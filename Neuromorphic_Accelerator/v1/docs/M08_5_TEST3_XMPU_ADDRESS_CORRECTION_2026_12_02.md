# M08.5 — XMPU address-field correction / combined native pack

Prior physical result: [first-fault original](M08_5_TEST3_DIAGNOSTIC_PHYSICAL_RESULT_2026_12_02.md). Exact original 38321828B SHA 9d8ff1d8386f72ba6f88cd39538de8df09d36818091529009776883630230922. Captured XMPU3 read-permission ISR2, address page 0x7fef0000, MID0x280, no capture. Previous cooling-note cleanup revision a50a1225ab5cd403198a71a0e81f4bbcd3800ef2 CI18/18.

## Evidence-based correction

UG1087 DDR register R06_START/R08_END fields register[27:8]=physical[39:20], lower 8 bits reserved. UG1085 conflicting example writes 0x3ff for first GiB. Independently inspected AMD/Xilinx QEMU implementation at revision 51b3f81a0b37d382aef642015ae83973fdf06b1d, hw/misc/xlnx-zynqmp-xmpu.c Git blob b5afbbf25c7969b81765d9ec728bec55159fd0ef, lines 277–327 and 787–795: read register words, shift left 12, align with mask derived from addr_shift=20 when align is set, match masked ID and address. This corroborates the address-field placement, not silicon or complete emulator region semantics. Equal-end special handling increments raw end by 1<<addr_shift before left-shifting by 12; this is inconsistent with the one-granule hardware description, so do NOT reproduce that end calculation. UG1087/UG1085 inclusive granule boundary is the reference. No vendor-generated nonzero isolation register file was obtained. Actual hardware proof remains pending.

- https://github.com/Xilinx/qemu/blob/51b3f81a0b37d382aef642015ae83973fdf06b1d/hw/misc/xlnx-zynqmp-xmpu.c#L277-L327
- https://docs.amd.com/r/en-US/ug1087-zynq-ultrascale-registers/R06_START-XMPU_DDR-Register
- https://docs.amd.com/r/en-US/ug1087-zynq-ultrascale-registers/R08_END-XMPU_DDR-Register
- https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/Program-the-DDR-XMPUs

Correct start=LO>>12, end=(END-1MiB)>>12, both 0x0007fe00. Exact one-granule static assertions and independent C address-decode tests, reject old words, wrong MID/security/outside interval, other enabled region. Intended [7fe00000,7ff00000) unchanged. Pool [7fef0000,7ff00000) unchanged. CTRL8 poison00100000 mask/ID03ff0280 config7 lock1; no change to permissions, no enable other region, no unlock, no fault clear. In alternate right-justified interpretation corrected value is far outside available DDR, not a wider region. Correction not proof of isolation or workload pass. Keep historical files byte-identical; install new header only as a distinct effective TF-A package overlay. Both actual Tcl gate and independent Python reviewer expect all 12 corrected CSR observations; old profile still validates historical words only. Preserve diagnostic PMU and post-release gate.

## Consolidated native build/preflight

New scripts/m08_m085_test3_xmpu_corrected_pack.py verifies original physical evidence and nested accepted preflight/native chain, exact historic source and staged bytes; clones the existing diagnostic native TF-A workspace at pinned vendor revision without old working changes; replays all prior patched files and effective package except exact corrected XMPU header; compiles only BL31 with same native flags, records actual effective package, compiler, map/readelf/disassembly, checks all listed executable words and actual LOAD geometry. Changes only two BL31 LOADs and two Tcl expected CSR words in runner (plus profile comment). Reuses PMU, bit, FSBL, Linux, DT, initrd, BL33. Actual definitions-only Tcl and owner XSDB board-off smoke. One original receipt even on failure. Independent linked-code and package review before physical launch. No more intermediate PMU or Vivado builds, no cooling note, no new milestone/branch/PR; no retry of consumed packages.

Owner commands (board off, from v1):
```bash
python3 -m unittest discover -s tests -p 'test_m08_m085_test3_xmpu_corrected_pack.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_m085_test3_xmpu_corrected_native_pack_XXXXXXXX")"
python3 scripts/m08_m085_test3_xmpu_corrected_pack.py --evidence-root "$BASE" --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_test3_xmpu_corrected_native_pack.tar.gz"
```
Expected OFFLINE_TEST3_XMPU_CORRECTED_NATIVE_PACK_PASS, no board/ARM/physical flags, BL31 built, XSDB smoke passed. Upload original even if failure; do not rerun a successful native build if a later gate fails. Once independently accepted, bind distinct one-use physical launcher without a cooling prompt. Prior Tests1/2 accepted; both Test3 attempts consumed. M08.5 ACTIVE, PR95 draft/unmerged.
