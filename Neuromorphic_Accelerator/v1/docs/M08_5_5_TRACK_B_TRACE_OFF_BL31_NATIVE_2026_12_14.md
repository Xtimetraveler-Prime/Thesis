# M08.5.5 — trace-off protected FSBL accepted; BL31 and offline package

2026-12-14 | PR #95 | exact protected FSBL owner revision `eb45900d6c1d4a3e2d49b828b80479d8a75e9043`. No physical release.

## Actual accepted protected original

Owner `~/Thesis_Evidence/M08/m08_track_b_trace_off_protected_fsbl_vbRWCzLc/original_application_track_b_trace_off_protected_fsbl.tar.gz`, 33209872 B, SHA256 `f21e744820852ff9e7865c03c4e7e882c47e98d02397a5c2629fc48bf6c1041a`. Independently opened actual bytes: 139 safe unique members, all 125 ledger files exact, ledger SHA `dbe3d42600651e3f89d3e0e46b0c75059ec206e7c18098e878d9c3236447830b`; 96/96 Git blob digests found at owner revision. Nested baseline byte-identical to separately uploaded original; nested baseline/PMU/export/route/Linux ledgers 128/35/69/124/110 exact. All 11 baseline copies exact, 2/2 protected source patch replays and 2/2 headers exact. Native log actual changed-source compile and linked FSBL, marker/exit0. Protected ELF 417400 B SHA `2cc66914f3e61a35988c6e268f72f4567a973f9c0605a451bc7bab357832e754`, observed copy identical; actual ELF entry 0xfffc0000, XPm_ConfigObject at 0xfffcbe80 (1772 B, byte-identical to baseline and original PMU config), ATFHandoffParams at 0xfffe9e00 (136 B). Actual PMU unchanged. Independently recomputed canonical binding and all four boot payload and three outer hashes; binding SHA `889afa02c98e7c33e968c5525d3725e02c649fa3d294c32a2a24d4af01a4bc00`. General profile 1000/8/trace0/window97536, three original images; actual Image 8388608 B, DT 46310 B, initrd 3348 B, BL33 152 B. Previous exact CI 18/18 successful. No repeat successful builds.

## New increment

[Distinct BL31 builder](../scripts/m08_application_track_b_trace_off_tfa_native.py) pins exact protected original and replays baseline, source, patch, PM config and binding. Builds general ABI 0x10000 from prior exact vendor TF-A source, unchanged provider, full IPI transport, retains 96 exchanges/LIVE. Actual trace-off provider fixture initializes 1000/8/trace0 and exercises 96 lost-witness fault positions. Checks actual native compile/link, linked ELF instruction words and unique descriptor trace0 and four payload rows; records actual six nonoverlapping LOAD/payload extents.

[Offline package builder](../scripts/m08_application_track_b_trace_off_native_pack.py) can run in the same owner session after successful BL31 build, avoiding another upload cycle. Owner digest identifies original but is NOT independent admission. Requires same committed revision and verifies original archive, all inputs, protected original, upstream/effective TF-A, real fixture, native log, instruction words, full linked descriptor/table and inventory; reuses embedded scoped clock review, no additional clock build. Derives only from accepted Test4 loader, with trace-off structural UART gate requiring three complete frames, 252 capture bytes (4 lines), single ordered CLAIM/ARM, terminal retained owner. Two zero bytes pad only debugger DT transport (bound DT remains 46310 bytes), require aligned six nonoverlapping DDR extents, exact loader hash and no stale payload identity. Tcl definitions-only syntax and XSDB offline terminal smoke (no board). Package remains review-only, no physical mode. Native and pack receipts require independent review and exact hashes pinned in subsequent one-shot physical gate including ten prior guards; do not execute generated Tcl directly. Six BL31 tests and three pack tests, new CI pending.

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
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_trace_off_tfa_native.py' -v
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_trace_off_native_pack.py' -v
command -v git make cc aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objdump tclsh
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
command -v xsdb
```

After tests and exact CI PASS, if no successful new original exists:

```bash
FSBL_B="$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_protected_fsbl_vbRWCzLc"
TFA_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_tfa_native_XXXXXXXX")"
python3 scripts/m08_application_track_b_trace_off_tfa_native.py --protected "$FSBL_B/original_application_track_b_trace_off_protected_fsbl.tar.gz" --out "$TFA_B"
cat "$TFA_B/receipt/result.json"
cat "$TFA_B/receipt/lifetime_test.txt"
cat "$TFA_B/receipt/linked_binding.json"
sha256sum "$TFA_B/original_application_track_b_trace_off_tfa_native.tar.gz"
```

Only if M08_TRACK_B_TRACE_OFF_BL31_NATIVE_PAYLOAD_REVIEW_ONLY and exit0:

```bash
NATIVE_B="$TFA_B/original_application_track_b_trace_off_tfa_native.tar.gz"
NATIVE_SHA="$(sha256sum "$NATIVE_B" | cut -d ' ' -f 1)"
PACK_B="$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_track_b_trace_off_native_pack_XXXXXXXX")"
python3 scripts/m08_application_track_b_trace_off_native_pack.py --native "$NATIVE_B" --native-sha256 "$NATIVE_SHA" --out "$PACK_B"
cat "$PACK_B/receipt/result.json"
cat "$PACK_B/receipt/manifest.json"
sha256sum "$PACK_B/original_application_track_b_trace_off_native_pack.tar.gz"
```

Expected M08_TRACK_B_TRACE_OFF_OFFLINE_PACKAGE_PREFLIGHT_ONLY. Share both original archives and result/manifest output. Preserve linked BL31 and first failure if any; no automatic rebuild. No merge, frozen twin or TEST access. Next exact package/guard/one-shot gate and independent three-frame numerical reviewer. Physical authorization remains false.
