# M08.6.4 — scaled native TF-A review and independent traced capture oracle

2026-12-16 America/Denver | PR #96 | inspected native build revision `b878323668dbdf5f12e2ac0d45a04bf1e2dfea58`. Offline only.

## Native original

Owner original `~/Thesis_Evidence/M08/m08_option_b_track_b_tfa_native_TJWCZHaJ/original_option_b_track_b_tfa_native.tar.gz`, 41,338,975 B SHA256 `e0fbc4d7c9e721ab7188ee07217e9e398c1c4e03cce980d1a76b2cfa44edea81`. 231 safe unique members, 196 files, 195/195 complete ledger (ledger SHA `c875eb11d123a9668c519b7731b090367f9176fb3532a8bdfbf24007cc6139b1`); nested protected FSBL132/132, baseline132/132, export42/42, route85/85, Linux82/82, PMU35/35 and qualified TF-A42/42 verified. Actual native runner completed prior protected-source replay and compiled/linked BL31 exit0. 120 captured source files; eleven core native/firmware/RTL/owner/weight source Git blob identities independently checked against exact revision. Full source/overlay replay against owner checkout is the next offline gate, not claimed independently completed here.

Actual AArch64 ELF64 entry0x1000, 654944 B SHA256 `f30cccc095b48dc1977382aef971f3fcef5f25f7f5537fee0ec486092f48e6ed`. Independently materialized RX 0x1000/57344B and RW 0xf000/126976B including zero-fill, both byte-exact to inventory. All 10574 distinct disassembly machine words compared to ELF bytes. Linked descriptor at RX offset45856 and four-row boot table at45616 each unique and exact, 1000 hidden/16 lanes/trace1/1MiB/0x7fe00000; canonical binding SHA `880979fefc67b42fba20ffb261d5d7cfb299b864e2ff054db96b8aa72927643d`, inventory SHA `2086b48d602dfe4afa2eae0bb2a73e885cc1abb34c3aedf9ae205c63fdc643e8`. 10/10 inventory artifact byte counts/digests, retained bit/FSBL/PMU/kernel/initrd/BL33 exact to original. Independently parsed FDT: only /axi/nbc1@a4000000 status disabled→okay, 46310 bytes SHA `51ec7eab8aa259eaa1912f6e10faac27154bc4d0878eb3cd3b3d346d01e76f68`. No hardware flags. Native ELF/binding/inventory evidence reviewed PASS within stated scope; no rebuild. Original scaled C lifetime test actual native log PASS; separately compiled and executed the exact archived C test and headers in assistant scratch using cc -std=c11 -O2 -Wall -Wextra -Werror -pedantic, exit0 and M08_OPTION_B_TRACK_B_LIFETIME_PASS live=96 fault_positions=192. Modeled callbacks, not hardware IPI proof. All96 retained.

## Independent host-only expected capture

Decoded actual archived NWB1 signed8 input arrays (806656B, weight SHA `de18977dcb438f0696a67868c8c183f36660af073bea125f10a945aa30019c90`), verified both internal payload digests and zero row padding, and original 784-byte ordinal0 TRAIN-derived pixels SHA `5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3`. Independent NumPy integer accumulation, full decay/strict threshold, causal hidden-to-readout delay and drain, first argmax. 26 ticks × 1010 neurons × 6 fields = 157560 fields; 26260 rows; 68-byte header + 630240 trace bytes = **630308 B** expected capture SHA `57a1abbbf1a5f376dc04727b8441f845ad5c0dca38aed5c67221ef634883d34b`. Prediction1, counts [0,25,0,0,0,0,0,0,0,0]. 1212 external and 1489 delivered hidden events; no dropped drain spikes. Each scaled input row has 63 16-byte beats (1008B), split into bursts of ≤16 beats without crossing row or 4KiB page; readout row one beat. Expected 6559 read bursts, 77845 beats, 1245520 AXI bytes, zero writes. Matches the earlier accepted trained replay metric scope. These are expected, not measured. Trace-one pilot is correctness-only; no physical service timer in this build. UART duration is not service latency.

New [scaled capture reviewer](../scripts/m08_option_b_track_b_capture_review.py) replays original protected archive, all source identities, vendor pins, generated overlay, binding and linked inventory without compilation; recomputes using frozen scalar oracle and enforces independent capture SHA. Separate host-only expected output; never staged or provided to DUT. [Tests](../tests/test_m08_option_b_track_b_capture_review.py) cover exact extent, causal traffic including 4KiB split, malformed/duplicate UART envelope, changed field localization, malformed input arrays and wrong archive. Existing UART log optional only; matching log alone not physical acceptance. New focused tests not run in full checkout; exact new CI/local pending. At inspection parent CI12 successful/5 running, no failures observed; earlier real RTL and host jobs still in progress. No new vendor/physical result.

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
python3 -m unittest discover -s tests -p 'test_m08_option_b_track_b_capture_review.py' -v
```

Expected 6 focused tests PASS. Stop on failure, check exact new CI; board stays off. Reuse existing native original:
```bash
BASE="$HOME/Thesis_Evidence/M08"
TFA_B="$BASE/m08_option_b_track_b_tfa_native_TJWCZHaJ"
command -v fdtput
sha256sum "$TFA_B/original_option_b_track_b_tfa_native.tar.gz"
CAPTURE_B=$(mktemp -d "$BASE/m08_option_b_track_b_capture_review_XXXXXXXX")
python3 scripts/m08_option_b_track_b_capture_review.py --native "$TFA_B/original_option_b_track_b_tfa_native.tar.gz" --out "$CAPTURE_B"
cat "$CAPTURE_B/receipt/result.json"
sha256sum "$CAPTURE_B/original_option_b_track_b_capture_review.tar.gz"
```

Expected M08_OPTION_B_TRACK_B_OFFLINE_CAPTURE_ORACLE_ONLY, native_replayed/oracle_created true, expected capture digest above, physical/boot/arm/timing false. Upload original review archive even on failure; no native retry. Next independently review the original capture, derive distinct offline scaled loader from exact accepted loader inputs and validate structural UART extent (9849 lines) and word-aligned FDT transfer without changing FDT semantic totalsize. No physical release, no reroute, bitgen, Linux/FSBL/PMU/BL31 rebuild, repeated accepted replay, consumed guard removal, TEST, retraining or merge. Preserve 15 guards and frozen twin; M08.6.4 ACTIVE; M08.7 after scaled physical pilot and population.
