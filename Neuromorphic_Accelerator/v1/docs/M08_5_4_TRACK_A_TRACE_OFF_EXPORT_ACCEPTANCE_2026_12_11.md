# M08.5.4 — trace-off export acceptance and BL31-only package candidate (2026-12-11)

Original `~/Thesis_Evidence/M08/m08_application_track_a_trace_off_export_8AzOLGM9/original_track_a_trace_off_export.tar.gz`, 2,147,037 B SHA256 0ded061d6a82367a39700f92e73f3281c079f620bb22c2074de722fa69eb576f, owner cb16c2679c1f52851b6ab8f88cdd440a4e93a4ba. 41 safe unique tar members, 35/35 ledger SHA eb6b1d5d1ca26a3f84ae057b67f0046b6d8ab81ea8cb9b339691cbe268b45793. All 15 archived input Git blob identities match owner tree. Exact-head CI 18/18; [push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48677345526/job/149618793375) and [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48677356065/job/149618830453) each 1025 PASS + one inherited skip; all five focused export tests pass. No separate owner-local transcript supplied.

Actual bitgen and XSA success, exit 0; 68 Board 49-26 warnings for unrelated unavailable board catalog entries on project open, bitgen 0 warnings/errors. Export timing +1.597/+0.018 ns, zero TNS/THS/TPWS and failing endpoints, 13070 fully routed nets, zero errors/DRC/methodology, GND OBUF A12. Independent bit container parsing: xck26-sfvc784-2LV-c, design nps1_application_route_wrapper, 2025.2, 7797842 B SHA ed53ec5e7c137799ae1d17c2af035519e8661cc5d79bd0c079ad94e40e5b3b6c, payload offset 150 and 7797692 B SHA cd60f3bd849626ad0f6b370040a44020590826b9e996ac7bed7716b078f5136b. XSA 1461409 B SHA 6529e818f8ca6a905c61d1f55870ec77bd2d83729398fc9299e50398b6f31cba, 13 members CRC pass, embedded bit exact. Actual HWH and all three PS init files byte-identical to prior supplied trace-off route; PS init hashes equal accepted trace-on pins. Owner-side exact old/new HWH semantic comparison succeeded in original runner (old HWH bytes not uploaded this turn). No reroute; original DCP identity pinned by owner export. No firmware build or physical run.

Binding SHA f91ff10dcb4d566bad42882f8884cf27347ad143ea0476ee5bdf18083b53d8f0 independently reproduced from canonical JSON; actual C initializer digests match. Reverse exactly four changes (trace, Image SHA, bit SHA, header SHA) to reproduce previous binding 4b057c90f329ac1013c8f64a79fd0394cd5ffb3f178d6a3b8df77d7ba7b3e337. Actual header and metadata byte-identical to both earlier uploaded native originals, actual padded Image/initrd/BL33 hashes checked from Linux archive. DT, protected FSBL and PMU identities retained; actual bytes from exact old native package must be checked owner-side. Export and binding inputs ACCEPTED offline, no inherited physical authority.

## New package increment

[BL31-only runner](../scripts/m08_application_track_a_trace_off_pack.py) admits exact reviewed route/Linux/export and old route/native originals; repeats byte/semantic checks, canonical binding regeneration, boot layout and source pin checks without rebuilding unchanged artifacts. Vendor TF-A clone pinned, effective overlay changes only generated binding header. Native linked BL31 must contain exact live descriptor and four boot descriptors, reject old trace descriptor, retain old RW LOAD and RX/RW extents. Records machine-word delta directly checked against old/new ELF, plus RX byte delta; trace constant may change compiled instructions so identical instructions are not a prerequisite to producing an offline review artifact. Independent review required before physical acceptance. Inventory validates actual BL33 ELF, protected FSBL, payload hashes, ranges and exact two-byte DT padding. Derives offline Tcl from exact prior scheduled loader, only title, bit/Image/RX hashes changed; same six staged extents, one release and UART-only gate, definitions-only Tcl syntax and offline XSDB terminal smoke. No physical launch entrypoint or new guard. Original export nested; large prior package retained on owner PC, not duplicated in receipt. New four synthetic source tests cover wrong export, actual descriptor shape via fixture, code-delta recording and refusal, exact loader delta/faults; pending CI and owner replay. No new native build observed.

Board off, after exact-head CI and focused tests:
```bash
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_trace_off_pack.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb aarch64-linux-gnu-gcc tclsh
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_trace_off_pack_XXXXXXXX")"
python3 scripts/m08_application_track_a_trace_off_pack.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_track_a_trace_off_pack.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```
Expected four tests OK and M08_TRACK_A_TRACE_OFF_NATIVE_PACKAGE_REVIEW_ONLY, not observed. Preserve original even on failure and share; no reroute, kernel/FSBL/PMU rebuild, repeat accepted physical or launch. Next independent native machine-code, descriptor, inventory and loader review, distinct package-specific supervised cold launcher, physical full1024 trace-off. M08.5.4 active.
