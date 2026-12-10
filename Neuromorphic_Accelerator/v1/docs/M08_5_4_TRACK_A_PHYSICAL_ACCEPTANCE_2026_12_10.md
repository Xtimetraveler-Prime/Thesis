# M08.5.4 — first physical NPS1 Track A accepted; four-frame continuation (2026-12-10)

## Original physical evidence independently accepted

Owner original `~/Thesis_Evidence/M08/m08_application_physical_Hqh2VCfk/original_application_physical.tar.gz`, 72,582,449 bytes SHA256 `4941ee2c9399bfe9a63fba10e25a4185a1482d791e63d58d8d30d879f9cf80f3`. Safe unique 117 archive members, 106/106 ledger exact (ledger SHA d2964d40b794ffce49f0ef6681b18442a933a839f71ee00bd593bba702ac3070). Exact owner revision 1908c725828bfc7113fa9785db3af7023735b77e; all 67 archived inputs verified (65 byte-identical to previously pinned original pack, two physical launcher/test Git blob IDs 9de24058240b56ef448cd26f306fc061cc15e6b8 / cf5cacc459878fda2702b40600697692cb1e8602 independently verified at owner revision). Original nested offline pack 87/87 ledger, second no-launch original 93/93, first nested no-launch original 89/89; exact hashes match previous acceptance. Successful one-shot attempt SHA 22e74f553d8345d95ce807bedde425966622848f2e87777a82e8fb15013d7805. Preserve all three guards and original archives. No repeat of consumed pilot.

Actual host result HOST_RUN_COMPLETE_OFFLINE_REVIEW_REQUIRED, XSDB launched once, exit 0, exclusive /dev/ttyUSB1, empty prelaunch capture and quiet pass, actual JTAG chain Xilinx X-MLCC-01 XFL1RK5M5ILQA xck26, both BOOT_MODE_USER and BOOT_MODE_POR = 00000000. FSBL M08W stage three exact 136-byte snapshots SHA 596f76a8cffa965f5158a82939e8da88e4b5bf76909456d743cc1b2cee4a0242. FPGA configured, PCAP_STATUS a0002fde, exact bitstream SHA 239382e5213b6709fe6116fda4b8b574c6f3309ad261b91e38381b7b83fdfc34. All verified transport bundle bytes equal accepted original pack except exact two zero DT transport bytes; all six actual DDR readbacks equal staged transport byte-for-byte (5,477,020 B); measured DT prefix unchanged, readback pad 00 00. One release marker, then UART only; XSDB log SHA 60c1e178e1c24096700d18929d68ba7daa29e20c1e0023d18d745e796c7d8af1. Actual UART 34,483 B SHA e194b2ece6df459e5a0bd28b58e112653483b1fee053ad19726542dffdec7657. BL31 PS route readbacks, XMPU3 ctrl=00000008 poison=00100000 lock=00000001 isr=00000000, startup qualification PASS, boot hashes verified, Linux 6.12.40+ one CPU EL2, reserved 1 MiB 0x7fe00000, assigned sole static owner, CLAIM op1 rc0 state1 seq95 and ARM op3 rc0 state3 seq297, owner terminal rc0 frames1 capture1 retained1, exact capture and idle. The observed owner success is scoped to the measured static kernel/firmware and retained lease; no generic process authentication, global drain, release or warm retry claim.

Actual original result NPS1_TRACK_A_NUMERIC_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Independent assistant scalar calculation from actual original header (25,088 input + 320 output weights, 42 admitted records, original 784 pixels) recomputed 25 injection ticks + one drain, causal prior-hidden routing, signed24 saturation, strict thresholds 32/8 and fresh frame. Decoded UART hex directly, compared exact binary capture and all 1,092 count/spike/signed voltage rows (3,276/3,276 fields), all ten counts and first argmax, frame1/27 commands, reported traffic 329 read bursts /162 write bursts /125,696 bytes. Capture 13,172 B SHA edaec8048a9c000b86269525971048c5b28168ef222b9008607b6704b364f03a. 201 hidden spikes, 25 output spikes; count vector [0,25,0,0,0,0,0,0,0,0], prediction 1. Independent review ACCEPTS physical Option A Track A **one-image full-trace pilot**, 32 hidden/10 output, eight lanes, 100 MHz routed design. Not population accuracy, label verification, independently instrumented AXI traffic, performance latency or energy. Host timestamps 13:30:11–13:30:43 include boot/JTAG/UART; no image-service timing. Reported counters are device/owner-reported and independently expected, not an external bus trace. Original result flags remain unchanged, allocation retained and global drain not established. Previous f8cac88 functional revision all 18/18 workflows passed.

## Next bounded increment: four original frames in one session

Choose original validation indices **ordinals 0..3**, same frozen network, same 8 lanes, full trace, same physical bit/FSBL/PMU and protected geometry. The first image appears in a new contiguous batch as a frame-reset/cross-session anchor; this is not a replay of the consumed single-frame package. No selection by predicted class or retraining/TEST access. Four images permit checking successive frame numbers, fresh state/causality, per-frame counters and independent readout. Expected 104 ticks, 108 commands, 4,368 trace rows/13,104 trace fields, 52,688 capture bytes (824 hex lines), 1,316 read bursts, 648 write bursts and 502,784 reported bytes. These are predictions, not observations. Keep trace-enabled correctness separate from subsequent latency mode.

[New offline batch preparer](../scripts/m08_application_track_a_batch.py) replays exact accepted physical archive, source identities, aligned loader, readbacks, stage snapshots, guard, boot markers and numerical capture. Requires exact original 802,816-byte raw TRAIN-derived pool SHA 739006f03b37c36d7aa11b6b68612338fc5249c7f48b9d854520ee7e3ea9c06e, verifies first 784 bytes match accepted header, preserves exact original weights and records, replaces only APP_FRAMES and pixels with first four contiguous raw frames. No reloading checkpoint necessary because actual original linked workload was independently pinned. Emits standard workload header/JSON and UART-only Tcl gate with exact new capture extent. Four-frame binary reviewer requires consecutive actual epochs before comparing each fresh reference; does not feed expected values to hardware. [Four focused tests](../tests/test_m08_application_track_a_batch.py) cover wrong pilot, pool/header identity, per-frame mutations and Tcl structural gate. Functional revision 4606239778e39be61eec1c5d3b5df04c11416eea; Both actual [push integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48641618257/job/149492414971) and [PR integration](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48641634855/job/149492470325) passed all four new methods and 975 tests each (974 PASS, one inherited cross-assembly skip), real Icarus 12.0. Actual owner pool preparation/native Linux not run by assistant.

Native next step: existing offline Linux build runner creates **new** kernel/static owner and PID1 for four images; it also regenerates disabled DT/BL33 as normal build outputs, later compare/reuse unchanged accepted payloads as applicable. Existing bitstream, XSA, FSBL and PMU must be reused unchanged; no Vivado route or new baseline/PMU/FSBL build. Changed Image/initrd and potential DT initrd extent require a new boot binding and native application BL31, distinct package/loader/attempt after reviewing native results. No hardware launch in this increment. Full raw pool exists owner-local; assistant only has first accepted image and cannot independently inspect remaining three until owner returns original batch receipt. No timing or population claims.

## Owner verification (board off)

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_batch.py' -v
```

Expected four tests OK. Use original matched pool path documented in frozen twin P08-B1 source admission:

```bash
BASE="$HOME/Thesis_Evidence/M08"
PIXELS="$HOME/Thesis_Evidence/p08_a3_2_stage1024_20261019T003150Z/p07_a4_pixels_raw.bin"
sha256sum "$PIXELS"
BATCH="$(mktemp -d "$BASE/m08_application_track_a_batch_XXXXXXXX")"
python3 scripts/m08_application_track_a_batch.py --out "$BATCH" --pixels "$PIXELS"
(cd "$BATCH/receipt" && sha256sum -c SHA256SUMS)
cat "$BATCH/receipt/result.json"
```

Expected NPS1_TRACK_A_FOUR_FRAME_INPUTS_PREPARED_ONLY. Only if passed, build changed Linux/PID1 offline using already installed cross tools:

```bash
LINUX="$(mktemp -d "$BASE/m08_application_linux_XXXXXXXX")"
python3 scripts/m08_application_build_linux.py --out "$LINUX" --workload "$BATCH/receipt/workload"
(cd "$LINUX/receipt" && sha256sum -c SHA256SUMS)
cat "$LINUX/receipt/result.json"
sha256sum "$BATCH/original_application_track_a_batch_inputs.tar.gz" "$LINUX/original_application_linux_build.tar.gz"
echo "$BATCH"
echo "$LINUX"
```

Expected M08_APPLICATION_LINUX_BUILD_ONLY_PASS; upload both original archives, including failures, preserve workspace. Next review new header/pool, actual linked workload and native Image/initrd, preserve accepted physical evidence, then create exact new binding/BL31/package with unchanged accepted hardware. M08.5.4 remains active for expanded Track A, not yet full population/timing.
