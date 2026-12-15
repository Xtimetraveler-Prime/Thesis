# M08.5.5 — selected ordinal1023 native Linux acceptance and BL31/pack gates

2026-12-15 | PR #95 | owner Linux revision `03720428523b61f351ba4a5850c6ce2775717654`. No physical release.

## Original Linux/binding acceptance

Owner original `~/Thesis_Evidence/M08/m08_track_b_selected_trace_linux_tbOIyQ2U/original_application_track_b_selected_trace_linux.tar.gz`, 153035473 B SHA256 `415acf7316723e06eb7c0973f268166ea44c0e9427b5beda7b90b3b794b8f1a6`. Actual uploaded bytes: 230 unique safe members; 202/202 ledger entries exact, ledger SHA `e262c22b647f7b8946039667d189f77719fdcfe9e9368fd89a042f3adf8c2317`. Actual nested full1024, trace-one physical and Linux originals match prior accepted hashes; 194/161/110 ledger entries exact; nested pack ledgers 163/132 exact. All 142 overlapping input sources byte-identical; two new builder/test Git blobs `43eba13145e28c2330f1ee9e4ea331b8c1ea3229`, `d80a67849fdd14b1916f8c33b016492066f7aed8` matched exact owner revision. Nine native command logs exit0, actual owner/vmlinux bytes and recorded Image replay. Actual ELF symbol file-backed input weights3136000, output weights40000, records32320 and pixels784 independently matched generated arrays byte-for-byte. Capture315204, trace workspace315120 per native symbols. Effective source only workload header changed; original config, BL33 ELF/raw, PID1 ELF/initrd and disabled DT exact prior bytes. Image7794696 B SHA `ecbe6570e29a28f2534cdf5591e2528142f367d1726240ec2dc4a64e27160643`, exact zero-padded 8978432 B SHA `846170793ebd89f246269a249d6dde65e33b70954f38c3610f4a022e29d8365a`; actual runtime extent [33554432,42532864). Owner.o SHA `e45e6275b71d47b3340113cc64a4dbffd386b8024e1a80b4b42839771c05e8a2`, vmlinux SHA `94f163a8ca8286fd3170dbcf3e0baf32b802dfcae2ec80a23e0d7605c004f518`. Native Image objcopy replay observed in original log, not rerun by assistant. Exact previous trace-on bit/FSBL/PMU and bound DT46310 B, initrd3372 B and BL33 152 B; canonical binding independently regenerated from JSON digest `bb2b24625346e06eabb82467a2726988a220657f1e3963b1922582455206ec59`.

Original full pixel pool SHA `739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e`; exact ordinal1023 TRAIN42925 final784 bytes SHA `a20102b38cf5fc2f33c1c98e051051ea2151acb64a262cd879c30d5fe52743e1`, matches original scalar row. Header SHA `a2af0c79a5932bee0d13e8e2ed1dfe4f1aae27012afd5454bdbb3f8402bb7b2e`. All frozen weight/record arrays identical to both previous accepted profiles. Independent NumPy signed64 recurrence yields all ten counts [25,0,0,0,0,0,0,0,0,0], first argmax0 and trace hash `87b47fba1ecb9eebf29f22878706731879f1f9c32732ef3cbbf746bc8fe06c86` across 26260 rows of count/spike/voltage (78780 fields), matching host reference. This is not a physical trace or reproduction of the twin FNV scope. No TEST access. Original flags Linux/binding true, all build/board/release flags otherwise false. Preserve the first refused receipt and all accepted runs; no Linux rebuild.

Corrected owner revision CI: 17/18 workflows successful, both actual [push M08](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49562811706/job/152606867983) and [PR M08](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49562832274/job/152606938979) passed seven focused tests, 1276/1279 M08 and 2162/2165 full-discovery (3 skips each). Push M05 standalone bridge workflow [failed](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49562811735/job/152606866129) at apt package-repository HTTP403/no longer signed (exit100), before RTL invocation; PR M05 PASS. No M05 source change or claim of green 18/18 on this revision.

## Next offline gates

New [BL31 builder](../scripts/m08_application_track_b_selected_trace_tfa_native.py) replays selected archive, source identities, frozen rows and binding; uses the same general ABI0x10000 and trace-on lifetime C fixture (96 exchanges, 96 fault positions), pinned TF-A Git/overlay, actual linked descriptor and four boot rows. New [package builder](../scripts/m08_application_track_b_selected_trace_native_pack.py) replays new native results and exact inventory, preserves prior trace-on clock scope; derives only the allowed BL31/Linux payload anchors from accepted aligned prior transport. Six disjoint aligned spans, unchanged bit/FSBL/PMU/BL33/initrd and DT46310 + two zero transport bytes, exact 315204 B/4926-line capture, one cold release and UART-only tail. Source only; new native, smoke and CI results pending. No physical launcher or new guard reserved, all twelve persistent guards required in future exact physical gate. Do not launch old pilot. Preserve any failed receipt, no automatic rerun.

## Owner commands (board off)

From existing active branch:
```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_selected_trace_tfa_native.py' -v
python3 -m unittest discover -s tests -p 'test_m08_application_track_b_selected_trace_native_pack.py' -v
command -v git make cc aarch64-linux-gnu-gcc aarch64-linux-gnu-readelf aarch64-linux-gnu-objdump tclsh
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb
```
After five new focused tests and exact-head CI PASS:
```bash
BASE="$HOME/Thesis_Evidence/M08"
LINUX="$BASE/m08_track_b_selected_trace_linux_tbOIyQ2U/original_application_track_b_selected_trace_linux.tar.gz"
sha256sum "$LINUX"
TFA="$(mktemp -d "$BASE/m08_track_b_selected_trace_tfa_native_XXXXXXXX")"
python3 scripts/m08_application_track_b_selected_trace_tfa_native.py --linux "$LINUX" --out "$TFA"
cat "$TFA/receipt/result.json"
cat "$TFA/receipt/linked_binding.json"
```
Expected M08_TRACK_B_SELECTED_TRACE_BL31_NATIVE_PAYLOAD_REVIEW_ONLY. Only on success:
```bash
NATIVE="$TFA/original_application_track_b_selected_trace_tfa_native.tar.gz"
NATIVE_SHA="$(sha256sum "$NATIVE" | cut -d ' ' -f 1)"
PACK="$(mktemp -d "$BASE/m08_track_b_selected_trace_native_pack_XXXXXXXX")"
python3 scripts/m08_application_track_b_selected_trace_native_pack.py --native "$NATIVE" --native-sha256 "$NATIVE_SHA" --out "$PACK"
cat "$PACK/receipt/result.json"
cat "$PACK/receipt/manifest.json"
sha256sum "$NATIVE" "$PACK/original_application_track_b_selected_trace_native_pack.tar.gz"
```
Expected M08_TRACK_B_SELECTED_TRACE_OFFLINE_PACKAGE_PREFLIGHT_ONLY. Upload both originals for independent inspection before implementing the distinct cold gate. No board operation.
