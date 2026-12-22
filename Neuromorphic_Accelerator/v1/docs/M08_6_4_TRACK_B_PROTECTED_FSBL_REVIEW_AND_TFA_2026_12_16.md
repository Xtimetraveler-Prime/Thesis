# M08.6.4 — scaled protected FSBL original review and native NBO1 TF-A candidate

2026-12-16 America/Denver | PR #96 | inspected original build revision `17c16f7b443108f8bc17afc0208b563f35aa0b67`. No physical release.

## Independent original inspection

Owner-uploaded `original_option_b_track_b_protected_fsbl.tar.gz`, 36,246,980 B, SHA256 `b5384cc8a564554a263f06f511318c018fb4780b527687a3117c4ec0bb69d1de`. 147 unique safe members, 133 files, 132/132 ledger, ledger SHA256 `4d79f89292517689cdb8384a3339451961ddf76285dfa87cffb4b4869dd4f3e5`. All nested ledgers independently verified, including baseline 132/132, export42/42, route85/85, Linux82/82, PMU35/35 and nested historical PMU originals. Baseline archive is the already accepted exact original. Thirteen copied baseline payload/metadata files match byte-for-byte; before vendor C sources match baseline, effective two headers match archived inputs. Re-executed the archived pinned pure vendor patch functions against before sources: both effective C files exact. The seven core build/patch source blob identities were independently matched against the live Git revision; full 105-input Git/working-tree replay still required by the new gate.

Actual Vitis2025.2 log records compile of both changed C objects and link of fsbl.elf, completion marker and exit0 (LTO serial warning). Independently decoded ELF64 little-endian AArch64 symbols and file-backed sections: protected FSBL 417328 B SHA `8549f10659005809df5c64d7109e432acc14a106f16edaf824dee243fee38e28` equals observed ELF, changed from baseline. XPm_ConfigObject at 0xfffcbe80, 1772 B exactly equal to baseline linked at 0xfffcc300 and archived PMU reviewed configuration (SHA `3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4`). Fixed ATFHandoffParams 0xfffe9e00 size136. PMU ELF unchanged and equal to both nested original copies. Disabled console DT, boot layout, original frozen 1000-hidden/16-lane/trace1 single frame, 806656 B weight image, 1MiB reservation and source payload unchanged. Receipt explicitly review-only, no binding, BL31, owner enable, PMU rebuild or physical authority. Native ELF/patch/ledger evidence passes independent review; full archived source and nested provenance replay is not yet independently executed against a checkout. Do not rebuild FSBL.

## Scaled secure binding candidate

[Runner](../scripts/m08_option_b_track_b_tfa_native.py), [focused tests](../tests/test_m08_option_b_track_b_tfa_native.py), and [scaled provider callback test](../tests/m08_option_b_track_b_lifetime_test.c) are a distinct Track B native workflow derived from the accepted compact NBO1 runner. No edits to its pinned compact files. `--review-only` checks exact original SHA, all 105 captured inputs against original/current Git/worktree, nested baseline/export/Linux, source patch replay, linked PMU config and receipt scope without writing or compiling. Native mode repeats this gate before creating the offline enabled-owner DT (one semantic status delta), page-rounded extent and measured boot binding, with **1000 hidden, 16 lanes, trace1, whole 1MiB 0x7fe00000 reservation**, all four payload hashes and exact outer bit/PMU/FSBL. Reject compact linked descriptor, wrong geometry, missing or altered table. Uses original retained PMU, fixed NBO1 FID, unchanged general provider/TF-A source and all96 LIVE checks; actual C callback test covers each fault position before and after publication, 192 modeled faults, and rejects compact CSR descriptor under scaled binding. Callback witnesses are modeled, not physical IPI proof. Native runner uses pinned vendor Git object and verifies compile/link, actual machine words, ELF load extents and linked descriptor/table before producing offline inventory. No XSDB, loader or board authority. No RTL/neural/source changes to accepted compact/twin.

Pre-increment exact CI at inspection: 12 successful, 5 in progress (push+PR; no failures observed yet); host and real RTL discovery jobs actually running. New focused tests and new exact-head CI pending; assistant scratch has no full checkout/vendor tools (GitHub DNS unavailable). No vendor build or board test performed. Full review-only replay and exact new source CI are required before native build.

## Owner-local verification (board off)

Run commands in order, stop on any failure; check exact HEAD CI before native build. Do not repeat the consumed FSBL build.
```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
# Continue only on agent/neuromorphic-accelerator-v1-phase3-lifetime with a clean worktree.
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_tfa_native.py' -v
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_protected_fsbl.py' -v
```
Expected 5 new and 4 predecessor tests PASS. The new C marker is `M08_OPTION_B_TRACK_B_LIFETIME_PASS live=96 fault_positions=192`.
```bash
BASE="$HOME/Thesis_Evidence/M08"
# Locate exactly one original by the reviewed SHA; do not rebuild it.
mapfile -t FOUND < <(find "$BASE" -mindepth 2 -maxdepth 2 -type f -name original_option_b_track_b_protected_fsbl.tar.gz -exec sha256sum {} + | awk '$1=="b5384cc8a564554a263f06f511318c018fb4780b527687a3117c4ec0bb69d1de" {sub(/^[^ ]+  /,""); print}')
test "${#FOUND[@]}" -eq 1
PROTECTED_B="${FOUND[0]}"
python3 scripts/m08_option_b_track_b_tfa_native.py --review-only --protected "$PROTECTED_B"
```
Expected `M08_OPTION_B_TRACK_B_PROTECTED_FSBL_ORIGINAL_REPLAY_PASS`. If missing/multiple exact originals or any mismatch, stop; preserve and report original. Only after focused tests, replay and exact CI PASS:
```bash
command -v fdtput
command -v aarch64-linux-gnu-gcc
command -v aarch64-linux-gnu-readelf
command -v aarch64-linux-gnu-objdump
TFA_B=$(mktemp -d "$BASE/m08_option_b_track_b_tfa_native_XXXXXXXX")
python3 scripts/m08_option_b_track_b_tfa_native.py --protected "$PROTECTED_B" --out "$TFA_B"
cat "$TFA_B/receipt/result.json"
sha256sum "$TFA_B/original_option_b_track_b_tfa_native.tar.gz"
```
Expected `M08_OPTION_B_TRACK_B_BL31_NATIVE_PAYLOAD_REVIEW_ONLY`, binding/inventory/BL31 true, all physical/boot/arm flags false. Upload original even if later gate fails; do not automatically rebuild. Next independently review native original then separate scaled capture oracle, offline pack, and cold traced pilot qualification. M08.6.4 ACTIVE; no reroute, bitgen, Linux/FSBL/PMU rebuild, repeated trained replay, consumed guard removal, TEST, retraining, frozen twin changes or merge.
