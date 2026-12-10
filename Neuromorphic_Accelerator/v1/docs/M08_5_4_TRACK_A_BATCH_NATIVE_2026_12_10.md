# M08.5.4 — four-frame native Linux accepted; BL31 and offline package continuation (2026-12-10)

## Actual owner originals

Both originals were independently inspected, with unique safe regular file/directory tar paths, exact complete SHA256 ledgers and every first-party source Git blob compared at owner revision `b8cb1e6b3c5b4821e2cfa427dbc929768b51522c`.

| Original | Bytes | SHA256 | Ledger |
| --- | ---: | --- | --- |
| original_application_track_a_batch_inputs.tar.gz | 32,051 | f48b8f365bc180f4736047b346740490aa379a7539027a50c0c1ef4b1bf072a6 | 8/8; 14 unique members |
| original_application_linux_build.tar.gz | 5,961,000 | 2475df9b5fdba64bbf857af72f54ea8e8d2f625c0ee23f5851f9eb2a583f1c38 | 70/70; 93 unique members |

Batch ledger SHA b556fad5f3ece4ec455edafcd1e3352b55bf6d9712c2896b622ecc899ba54c66; Linux ledger SHA 8eb5d14186c1f390d0110400b73424b5b46ba4c32402e1616c4dff3b48c7fd82. Actual statuses NPS1_TRACK_A_FOUR_FRAME_INPUTS_PREPARED_ONLY and M08_APPLICATION_LINUX_BUILD_ONLY_PASS. Batch two and Linux twelve Git inputs all independently matched; eight Linux vendor blobs match pinned 31626ef92ff11f9d3dee01926720572666fcc65a source pins. Native Linux workspace path m08_application_linux_JCsbkhLa. Actual native owner compile and vmlinux link/objcopy exit 0; accepted/resolved config equal SHA 723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595. No owner DT activation or physical release.

Exact workload header SHA 410a9bf07374664b5d44c7e4995e59aa9dff26bb0597778bea8379af13144c4a, 84,057 B; four raw frames 3136 B SHA a9814d46323a81009aee608f8001476601e3f08e3f1ea4ffdc9a415f45712ed8. Independent byte replay of old header changes only APP_FRAMES 1U to 4U and original pixel array, exact new header; all weights/records and first frame match accepted pilot. Workload JSON identical between both originals. Owner batch receipt attests exact full frozen pool admission (the entire 1024-image pool is not supplied here). Actual linked AArch64 vmlinux and relocatable owner.o both contain exact four arrays:

| Symbol | Linked vmlinux VA | Bytes | SHA256 |
| --- | --- | ---: | --- |
| app_input_weights | ffff800080293958 | 100352 | 95ef0800241a23c71609e520aca933413c6ed57a4a127f114d8e0170a04e0560 |
| app_output_weights | ffff8000802920d0 | 1280 | 3644b9a5c001b479592efdbef6e4b772182fc89cd74038019e571b15fb3700be |
| app_records | ffff8000802925d0 | 1344 | 183d26f0252e1f9285ee2cec598cf24d6d5b120fc9c412abe4dfa98bba2f9a51 |
| app_pixels | ffff800080292b10 | 3136 | a9814d46323a81009aee608f8001476601e3f08e3f1ea4ffdc9a415f45712ed8 |

Independent ELF section reconstruction of allocated file-backed sections (same excluded notes/comment as archived objcopy command), zero-filled gaps, yields exact 4,648,968 B Image SHA 28f1c008d275be4694ba3333e1ac61eabba7d3aad22a1915f5caa9268bd06e42; actual ARM64 header offset=0, runtime size=5308416, flags=10. vmlinux SHA 5d02c0c7b6800b305e361459904dd06ca2a98fd9b877ae9e5f3a525f15e5d07b, owner.o SHA 69a599b4367bd409b451e12ce6dc9b105446d2ead236e63134015aa85d83cd52. Actual init.elf capture symbol size 52688, ELF present in exact initramfs, native compile -DAPP_CAPTURE_BYTES=52688 exit 0.

Independent scalar predictions from actual uploaded four inputs (not physical results or labels): frame 1 counts [0,25,0,0,0,0,0,0,0,0], argmax 1, hidden spikes 201; frame 2 [0,0,25,2,0,0,0,0,7,0], argmax 2, hidden 190; frame 3 [0,25,0,1,0,0,0,0,17,0], argmax 1, hidden 222; frame 4 [0,0,0,3,0,2,0,23,0,20], argmax 7, hidden 151. Expected 108 commands, 13,104 trace fields, 52,688 bytes capture. No golden results included in boot payload.

## Binding and reuse decision

Disabled DT 46,070 B SHA cabba2ee6e40b2f8539f3a33a08ebbb4a839d79c0aa704a8e718e640bae36e55 exactly unchanged; initramfs extent 3356 unchanged, so original final DT 46,310 B (SHA 2b71d813f292e9d5e779c6831b1ddf6a264cc1c23a3f8c7c1e68e318a242327e) remains correct. BL33 ELF/raw exactly unchanged. Preserve exact prior bit, FSBL, PMU, protected 1 MiB pool and 2 MiB BL31 reservation. New measured payloads:

| Payload | Base | Bytes | SHA256 |
| --- | --- | ---: | --- |
| padded Image | 0x02000000 | 5308416 | 62bd3fc8c7fdea0e19c0ca0e27604c82a812b05cff403ce9ea0379d77ee06c8b |
| retained DT | 0x06000000 | 46310 | 2b71d813f292e9d5e779c6831b1ddf6a264cc1c23a3f8c7c1e68e318a242327e |
| new initramfs | 0x06200000 | 3356 | 5dad8b106abd7f57538f39c4ed4470f93d1aeeee12e25eb7da7916724ada9a40 |
| retained BL33 | 0x08000000 | 152 | e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb |

Independent canonical binding calculation from old actual binding and new measured values: **0c4d24bd018ee360de0bf9e33dba9a051d022b16b9428c53d9860b62f4d9d405**. Retain two-byte DT transport alignment, not part of firmware measurement. Kernel runtime ends 0x02510000, no overlap. If BL31 retains its two accepted LOAD geometries, staging total 5,542,556 B. Actual BL31 still to be built. Independently substituted new batch gate, Image/initramfs values into actual previously accepted aligned Tcl (old BL31 only as offline syntax fixture), definitions-only tclsh exit 0 and sole syntax marker. This is not new native BL31/loader acceptance.

## Implementation

[New native package runner](../scripts/m08_application_track_a_batch_native.py) checks exact both new archives, historical pilot replay, source identities, Linux overlay and vendor pins, actual original pilot native TF-A/FSBL/PMU receipts, binding and memory layout. Clones clean pinned vendor object, replays actual TF-A overlay with only generated binding header changed, builds BL31, checks native compiler/link, actual LOAD geometry, embedded boot/binding structures and disassembled words. Derives new offline loader from physically accepted aligned runner with exact four-frame gate and payload hash/length substitutions; checks staging geometry and single release, reruns definitions-only syntax and vendor XSDB terminal smoke (no connect/target). New manifest explicitly denies physical authority. No change to old source/guard, Linux rebuild, FSBL/PMU rebuild or route. Four focused tests cover wrong original, linked objects/geometry, aligned loader transformation and DT/BL33 reuse rejection. Functional revision `4cc1ba1a14d60bc5904d857cc3619d0d54c410a6`; Both actual [push integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48647239619/job/149512606449) and [PR integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48647255740/job/149512665308) passed all four new methods and 979 tests each (978 PASS, one inherited skip), real Icarus 12.0. Actual owner new build required. Old pilot package must not be used for changed Image.

## Owner verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_batch_native.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb
command -v aarch64-linux-gnu-gcc
command -v tclsh
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_batch_native_XXXXXXXX")"
python3 scripts/m08_application_track_a_batch_native.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_track_a_batch_native.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```

Stop if four focused tests fail. Expected NPS1_TRACK_A_FOUR_FRAME_NATIVE_PACKAGE_REVIEW_ONLY (not yet observed). Runner locates exact originals by hash, no path guessing; retained original pilot, two new originals and previously accepted vendor workspace required. Upload new original even if failed; preserve linked build, do not repeat it merely because a later gate fails. Next independently review actual new linked BL31 and final package, then bind separate cold one-use launcher and four-frame UART/numeric review. M08.5.4 remains active. No physical execution or latency/accuracy claims in this increment.
