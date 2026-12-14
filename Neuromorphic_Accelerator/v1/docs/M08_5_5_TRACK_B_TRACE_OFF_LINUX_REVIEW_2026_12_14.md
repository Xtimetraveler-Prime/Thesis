# M08.5.5 — three-image trace-off disabled Linux admission

2026-12-14 | PR #95 | Inspected parent `c64de789593f041309fb83bf6a0fa586b5da5601`. Source-only preparation; no new native or physical result.

The [current accepted scaled trace-one result](M08_5_5_TRACK_B_TRACE1_PHYSICAL_ACCEPTANCE_2026_12_14.md) is not repeated. The distinct existing [Linux builder](../scripts/m08_application_track_b_linux.py) already selects `trace_off` (three original images) and emits route-only Tcl; its prior trace-one route consumer is digest-pinned and must not be reused. The new [read-only reviewer](../scripts/m08_application_track_b_trace_off_review.py) leaves both accepted tools unchanged. It performs a pre-build identity/prerequisite check and a separate post-build archive review, not a route or physical release. The archive digest is supplied as an observation; it is not a committed acceptance pin. A later exact trace-off route gate must pin the actual independently reviewed archive and profile.

Preflight checks the unchanged original admission header and pixel selection, both staged source profiles against the committed generator, exact committed build inputs, accepted closed configuration, original vendor Git commit availability and native build tool availability. No source regeneration or native tool build is performed. The owner must check for a previously successful trace-off build before starting one.

Receipt review uses the original ledger, exact Git blobs at the receipt and current revisions, original workload/manifest, exact upstream and effective overlay, trace-off Tcl, config review and native command success. Reopen archived owner.o/vmlinux/init.elf/bl33.elf with cross tools, check three-frame symbol extents and inter-frame scheduling, replay Image and BL33 objcopy byte-for-byte, review disabled DT and actual runtime Image/boot spans, and require exact padding/CPIO. No guessed trace-one Image extent. Output is review-only; no DRC/timing, PS init, exact bit/XSA, protected firmware binding, guard, or physical acceptance. A positive synthetic test exercises orchestration, not actual ELF or DT evidence. Five focused tests cover false flags, profile substitution, archive digest/programming artifacts, failed stages, native log/symbol extents and actual-span calculations using synthetic headers. Existing CI discovers these automatically. Local/native verification and exact new revision CI are pending at preparation.

## Owner commands (board off)

Use the existing original admission and staged directories. Do not repeat the source tests/build or trace-one run.

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_trace_off_review.py' -v
ADMISSION="$HOME/Thesis_Evidence/M08/m08_track_b_source_20261214T161510Z"
NATIVE_SOURCE="$HOME/Thesis_Evidence/M08/m08_track_b_native_source_20261214T162506Z"
python3 scripts/m08_application_track_b_trace_off_review.py preflight --admission "$ADMISSION" --native-source "$NATIVE_SOURCE"
find "$HOME/Thesis_Evidence/M08" -maxdepth 2 -path '*/m08_track_b_linux_trace_off_*/receipt' -print
find "$HOME/Thesis_Evidence/M08" -maxdepth 2 -path '*/m08_track_b_linux_trace_off_*/original_application_track_b_linux_build.tar.gz' -print
```

Expected five tests pass and `M08_TRACK_B_TRACE_OFF_BUILD_INPUTS_ONLY_PASS`. Stop on any failure, divergence or missing input. Check any existing trace-off receipts first; if a successful original already exists, reuse its archive. If no build has been attempted, create one distinct fresh directory:

```bash
LINUX_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_linux_trace_off_XXXXXXXX")"
python3 scripts/m08_application_track_b_linux.py --admission "$ADMISSION" --native-source "$NATIVE_SOURCE" --profile trace_off --out "$LINUX_B"
```

Expected `M08_TRACK_B_DISABLED_LINUX_BUILD_ONLY_PASS`; no route, owner enablement or programming. Stop on failure; preserve original and first failing log rather than automatically rebuilding. For the successful existing or new directory:

```bash
ARCHIVE="$LINUX_B/original_application_track_b_linux_build.tar.gz"
sha256sum "$ARCHIVE"
DIGEST="$(sha256sum "$ARCHIVE" | cut -d ' ' -f 1)"
python3 scripts/m08_application_track_b_trace_off_review.py review --linux-archive "$ARCHIVE" --sha256 "$DIGEST"
cat "$LINUX_B/receipt/result.json" "$LINUX_B/receipt/owner_memory.json" "$LINUX_B/receipt/boot_layout.json"
```

Expected `M08_TRACK_B_TRACE_OFF_LINUX_RECEIPT_REVIEW_ONLY_PASS`, 2352 pixel bytes and 252 capture bytes, actual Image/BL33 replay true, native/physical authority false. Share review output and original archive for independent review and exact native route admission. On review failure preserve the same original and diagnose. No Vivado invocation yet, no board, no merge.
