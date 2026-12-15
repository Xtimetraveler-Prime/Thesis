# M08.5.4 — full1024 native Linux accepted, BL31/offline package continuation (2026-12-10)

## Actual original receipt review

Both owner originals at revision `34e015a729e8aa83c98033f70f6669ad76a0b6eb` independently verified: safe unique regular files/directories and complete SHA256 ledgers.

| Original | Bytes | SHA256 | Ledger |
| --- | ---: | --- | --- |
| original_application_track_a_population_inputs.tar.gz | 285095 | a3a66e0ab4e382e3cc5f9f20e5054480cd68e17935ca1509d989a7d508ae04a7 | 8/8; 14 members |
| original_application_track_a_population_linux.tar.gz | 6871523 | 932dc72b14c0944ac88bd0b331ffdcf0aed2785b7b56646ca3e58c50987cb890 | 73/73; 97 members |

Actual statuses NPS1_TRACK_A_FULL1024_INPUTS_PREPARED_ONLY and M08_APPLICATION_POPULATION_LINUX_BUILD_ONLY_PASS. All 12 common first-party inputs and eight vendor blobs byte-identical to accepted four-frame Linux receipt; three new Git blobs at owner revision independently checked (population 9a64e58dc30aadb6e3610e63719714cef4171180, builder 67b7c840581bc7dad8526df4fc2b95ef1915979b, test 507be3de443ad1dd7f5f456afe0b94baea23c7b5). All three new inputs also present in population receipt. Previous ae299f1 population source CI 18/18 PASS.

Actual header 2192830 B SHA 887de8b010a78cdc51b7a47b62b272ff127174fefaac55bdeea58afd405ccb33; exact replay from four-frame header changing only APP_FRAMES and pixel array. All 802816 raw pixel bytes SHA 739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e match full frozen original pool; first four SHA a9814d46323a81009aee608f8001476601e3f08e3f1ea4ffdc9a415f45712ed8. Direct ELF extraction from owner.o and linked vmlinux: all four arrays match header exactly; input weights 100352 B SHA 95ef0800241a23c71609e520aca933413c6ed57a4a127f114d8e0170a04e0560, output weights 1280 B SHA 3644b9a5c001b479592efdbef6e4b772182fc89cd74038019e571b15fb3700be, records 1344 B SHA 183d26f0252e1f9285ee2cec598cf24d6d5b120fc9c412abe4dfa98bba2f9a51. Only two effective Linux files differ: workload header and static owner. Exact archived timed_owner transform replay matches effective driver byte-for-byte. Two actual CALL26 relocations to ktime_get_raw at owner.o offsets 0x2408 and 0x27e8; independent decoding of linked app_probe AArch64 BL instructions confirms targets at ffff800080229358 and ffff800080229738. Physical clocksource still must be checked; timestamps are kernel raw monotonic ns, not cycle counts. No hardware observations.

Actual Linux kernel compile/link/objcopy, PID1 and BL33 link exit 0. Closed config 41031 B SHA 723516fada65653749b1f56b3ae1d718c02f53c429d131001710c9a18f4ff595. Independent reconstruction of allocated ELF file-backed sections (excluding .note/.note.gnu.build-id/.comment) with zero-filled gaps exactly matches Image 5500936 B SHA 0fb69aebdd9c8d8b150ba85e6f795be0ca2f0b62ea3db248a9fea6afbc597543; header offset 0, size 6160384, flags 10. vmlinux SHA 77aadb57359f25f2a05f3ae30ad4776a52a0203a69b194e5e477ec15baa87c26; owner.o SHA b905560fc61edba6f94947ed201ba93647879bdabc15d6194f5e290f0ac086e8. PID1 actual capture symbol size 86016 B; compile define APP_CAPTURE_BYTES=86016, init.elf 2736 B SHA 74a36d28caca9da85a00f60d416e37f7350ac84f7e7bed8bd5844bf023c85867 present once in initramfs. No full trace copied/published; same trace-enabled hardware, same source protections; no accuracy or timing claim yet.

## Actual boot payload changes and exact binding

Disabled DT 46070 B unchanged SHA cabba2ee6e40b2f8539f3a33a08ebbb4a839d79c0aa704a8e718e640bae36e55; BL33 ELF/raw exact. Initrd extent **3332 vs 3356 B**. Directly parsed actual previously bound FDT: /chosen/linux,initrd-end eight-byte value at offset 35736, old 0x06200d1c to 0x06200d04. Exactly one changed byte at offset 35743 (0x1c -> 0x04), all other bytes identical. FDT totalsize remains 46310; transport two trailing zero bytes outside bound FDT, aligned total 46312. Updated bound DT SHA ace39c90b15717bb0879a66a39b28be38151cee0f3a342bde6e4e70df55192cb, padded SHA 97d4b7a2a088a281cb8941fa090f3fa56bc416710c6168e0bd50351ffd231c81.

| Payload | Address | Bound bytes | SHA256 |
| --- | --- | ---: | --- |
| padded Image | 0x02000000 | 6160384 | ab82f5ee9b0c2fc0f5fdd362e9e70763001971fc64a93c34bc175c9b1c0a9d1c |
| updated DT | 0x06000000 | 46310 | ace39c90b15717bb0879a66a39b28be38151cee0f3a342bde6e4e70df55192cb |
| initramfs | 0x06200000 | 3332 | b0a24c7b850bcbaf1352bce0b14861e2f6ad661e9a8a4fe2033a33ddc6bdde6a |
| BL33 | 0x08000000 | 152 | e31be23aee460e898732d177c4dd15a37f066515bb5bd6af7d5f155b871f2abb |

Canonical independently computed binding SHA **294760da1ea943cfcf29973fd60c7bd741853a3c4cb9aad1c33b22a1a5363a0c**. Kernel end 0x025e0000; retain prior bit/FSBL/PMU, protected DDR 1 MiB reservation and BL31 geometry. Expected aligned six-DDR staging 6394500 B if linked BL31 LOADs unchanged. This is boot staging, not inference traffic.

## New offline native package runner

[Population native runner](../scripts/m08_application_track_a_population_native.py) validates exact new originals, replays accepted four-frame physical original, exact source and vendor identities, Linux overlay and raw timing relocations. Updates exact bound DT only as above, validates semantic delta, constructs new binding, clones pinned vendor TF-A and applies only new binding header relative to accepted four-frame native overlay. Builds only BL31 and checks linked LOAD geometry, actual boot/binding tables and disassembly count. Derives loader from physically accepted four-frame Tcl: exact updated payload hashes/lengths, 1024 frame marker, 1344 hex lines/172032 hex characters, 300000 ms observation budget and 262144-byte UART log size check. Boot-mode checks, 240 s staging budget, single release, UART-only postrelease path and all protection checks unchanged. New 300 s limit is an explicit bounded experiment choice, not a claim that the full population will finish in that time; stop/power off on timeout. Preserve actual failures; no retry. Actual prior loader independently transformed with new Image/DT/initrd (old BL31 as offline fixture), definitions-only tclsh exit 0, empty stderr, and synthetic 1344-line structural fixture PASS. No target operations. Actual new BL31 and complete native package remain pending. Functional revision a976ecdf2cecafaa86f952f652b0ccef16a03594; Both actual [push integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48652788737/job/149532397333) and [PR integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48652804376/job/149532454559) passed all four new methods and 991 tests each (990 pass, one inherited skip), real Icarus 12.0.

## Owner verification — board off

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_population_native.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb
command -v aarch64-linux-gnu-gcc
command -v tclsh
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_population_native_XXXXXXXX")"
python3 scripts/m08_application_track_a_population_native.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_track_a_population_native.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```

Stop if tests fail. Expected NPS1_TRACK_A_FULL1024_NATIVE_PACKAGE_REVIEW_ONLY. Upload original archive even on failure; preserve workspace. No repeat accepted Linux/Vivado/FSBL/PMU or consumed physical experiments. Next independently review actual BL31/loader and native receipt; bind distinct supervised cold launcher to exact accepted package, review compact output counts and timings for every image. No physical execution in this increment. M08.5.4 remains active.
