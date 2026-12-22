# M08.6.4 — scaled capture original ACCEPTED offline; distinct loader preflight

2026-12-16 America/Denver | PR #96 | capture original revision `fafd6081b414e284581dc69276b5bdef4450f9e4`. No board or native rebuild.

## Independent original acceptance

Owner uploaded `original_option_b_track_b_capture_review.tar.gz`, 41,629,753 B SHA256 `75373fa436729e6b7ee40a04fbc1161e7b0d5518d307f251fc37f90e59ec8e90`. 144 safe unique members, 132 regular files, complete 131/131 SHA ledger (ledger SHA256 `80c23ab1511635adef9a28a8698898ce0a776ef69bb191f1af999741857fffc8`), 125 captured source files. All nested ledgers independently verified, including TF-A195/195, protected132/132, baseline132/132, export42/42, route85/85, Linux82/82, PMU35/35, qualified TF-A42/42. Four core capture runner/test/tick/model Git blob identities checked against exact revision; frozen scalar oracle blob `85d6574fe9f95f01f6db5b50dc32284538667098`. Full source/overlay replay is recorded successful in owner's original result (native_replayed/oracle_created true); independently re-admitted at next gate. Physical, compare, timing, boot and arm flags false.

Independently decoded archived NWB1 matrices and verified both weight payload digests and padding; recomputed all 26 ticks using independent NumPy integer sums, full decay and strict threshold, one-tick routing, and exact 4KiB/16-beat row-limited bursts. **630308/630308 bytes identical**, SHA256 `57a1abbbf1a5f376dc04727b8441f845ad5c0dca38aed5c67221ef634883d34b`, 26260 rows/157560 fields, prediction1/counts [0,25,0,0,0,0,0,0,0,0], external1212/hidden1489, 6559 bursts/77845 beats/1245520 expected bytes, zero writes and no dropped drain spikes. ACCEPT offline capture original and prior native binding within exact reviewed scope; no repeat. Host-only oracle must never be staged.

## Scaled offline loader

New [loader preflight](../scripts/m08_option_b_track_b_native_pack.py), [UART gate](../scripts/m08_option_b_track_b_uart_gate.tcl) and [focused tests](../tests/test_m08_option_b_track_b_native_pack.py) adapt accepted compact loader without changing its source. Exact capture SHA/revision/ledger, full source/overlay replay and oracle metadata checked. Derive only from pinned original Test4 native loader (not consumed attempt), preserve exact release/readback sequence, allowlist eight transport aliases plus bit only. Six nonoverlapping DDR transfers total **8163996 B** (BL31 RX57344/RW126976, padded Linux7929856, DT46312, initrd3356, BL33 152). Bound FDT totalsize46310 and measured SHA unchanged; two trailing zero bytes solely for word-aligned transport. No expected output staged, no launch mode. Candidate bundle is not release authority. Definitions-only Tcl and private-PTY XSDB offline smoke; owner-local original Test4 archive and Vivado2025.2 required. Preserve 15 consumed guards and all96 exchanges.

Scaled traced UART envelope has 9849 hex lines, final line72 hex characters, 1260616 hex characters total. 115200 baud 8N1 (10 wire bits/byte), including CRLF, requires at least 111.14s for capture alone; compact 90s deadline is inadequate. Distinct bounded UART deadline **240s** covers nominal capture/boot overhead, not a timing guarantee or permission to retry. Timeout/fault means power off, no post-release target access. Tests include actual Tcl parsing of scaled synthetic envelope and fault mutations, fake clock wait past compact deadline and bounded timeout, exact transport extents/DT padding, old loader anchor guards. Trace pilot correctness-only, not physical performance timing; UART transfer duration is not service time. No physical or native build performed. Exact prior CI at inspection 15/17 successful, 2 running; new tests and new CI pending. Assistant has original capture but not original Test4 loader archive or XSDB; no actual native loader derivation/smoke claimed.

## Owner-local verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v tclsh
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_native_pack.py' -v
```

Expected 5 focused tests PASS. After tests and exact CI, reuse existing capture original (no repeat):
```bash
BASE="$HOME/Thesis_Evidence/M08"
mapfile -t FOUND < <(find "$BASE" -mindepth 2 -maxdepth 2 -type f -name original_option_b_track_b_capture_review.tar.gz -exec sha256sum {} + | awk '$1=="75373fa436729e6b7ee40a04fbc1161e7b0d5518d307f251fc37f90e59ec8e90" {sub(/^[^ ]+  /,""); print}')
test "${#FOUND[@]}" -eq 1
CAPTURE_B="${FOUND[0]}"
command -v fdtput
command -v xsdb
PACK_B=$(mktemp -d "$BASE/m08_option_b_track_b_native_pack_XXXXXXXX")
python3 scripts/m08_option_b_track_b_native_pack.py --review "$CAPTURE_B" --out "$PACK_B"
cat "$PACK_B/receipt/result.json"
sha256sum "$PACK_B/original_option_b_track_b_native_pack.tar.gz"
```

Require exact one original (stop otherwise), Vivado2025.2 XSDB in PATH and original Test4 pack present. Expected M08_OPTION_B_TRACK_B_OFFLINE_LOADER_PREFLIGHT_ONLY, native_replayed/loader_derived/xsdb_smoke_pass true, physical/boot/arm/attempt_reserved false. Upload original archive even on failure; if only XSDB absent, reuse successful derived pack rather than repeating accepted work. No direct Tcl execution. Next independently accept offline loader and qualify distinct cold launcher with retained exact trained replay, guard inventory, UART/PTY and independent numerical review; separate release gate. No reroute, bitgen, Linux/FSBL/PMU/BL31 rebuild, repeated trained replay, consumed guard removal, TEST, retraining or merge.
