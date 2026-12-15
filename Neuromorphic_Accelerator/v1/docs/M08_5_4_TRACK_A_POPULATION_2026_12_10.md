# M08.5.4 — four-frame physical acceptance and full1024 compact timed baseline (2026-12-10)

## Actual physical original independently accepted

Owner original `m08_application_track_a_batch_physical_BNyjRVAC/original_application_track_a_batch_physical.tar.gz`, 31,980,656 B, SHA256 `82187bc5a1cb1a38d2424829cd1e470bdba77e35dac8b2de45ea73ae1d87ed15`, owner revision `8f933a9fdc95278f8f688beffd89d383f2ac5201`. 131 unique safe tar entries, 118/118 ledger exact (SHA dc986557b4c7345773ec1ba49c3387c3e8db86a00f4c8a67ca0a16847b4b6a1e). Nested exact accepted native original 160/160 ledger, 80 identical source files plus two new launcher/test Git blob identities independently verified at owner revision (3903ac842bad29a1b13a929b9567ffaeb02075ce and 4abe688e565a54d36328c7526126e1e29796d9bf). Exact successful new guard SHA 0731970e8946cec6a5532fd76bc9e244d9923016085695f69abe5da375762878; preserve all originals and all consumed guards.

Actual host exclusive /dev/ttyUSB1, empty prelaunch, XSDB exit 0. Actual JTAG chain XFL1RK5M5ILQA xck26, both BOOT_MODE_USER and BOOT_MODE_POR zero, FSBL staging verified, PCAP_STATUS a0002fde, exact bit and eight staged input files, six actual DDR readbacks all byte-equal to 5,542,556 B transport; all three exact 136 B M08W snapshots, bound DT prefix and two transport zero bytes unchanged. One release, UART only thereafter. XSDB 3468 B SHA 37749c442956893f48ef5388ca6367cd230227e98ceee7dd7ccf9700abc8c293. UART 114751 B SHA 9a9438bc05f620aa44a1a8a474d3a0dc7a2f392d31a07d46cc85a90bd04e798a. Actual HP0 XMPU3 ctrl=00000008 poison=00100000 lock=00000001 isr=00000000, startup qualification PASS, boot hashes verified, Linux boot, CLAIM seq95, ARM seq297, owner terminal rc0 frames4 capture1 retained1, complete hex and idle. No allocation release/global drain claim.

Independent scalar replay from actual linked original header (strict thresholds, exact phase-crossing encoder, prior hidden spike causal routing, fresh frame, signed24 saturation) matched every row from UART hex decoded directly; 52688 B capture SHA 50aaeca4e2ba40ad0347df41f28c33a568d50c079bcf59a5a0a966bf67792391. All 4368 rows, 13104 fields, four epochs, predictions and ten-count vectors exact:

| Frame | Prediction | Hidden spikes | Output counts | Capture SHA256 |
| --- | ---: | ---: | --- | --- |
| 1 | 1 | 201 | 0,25,0,0,0,0,0,0,0,0 | edaec8048a9c000b86269525971048c5b28168ef222b9008607b6704b364f03a |
| 2 | 2 | 190 | 0,0,25,2,0,0,0,0,7,0 | 705ab006a5305b4c50db7645898ba8468c731006da5af2ee6401b5b015cd16d2 |
| 3 | 1 | 222 | 0,25,0,1,0,0,0,0,17,0 | b8f0621a60640a03f7a8a8cee1e4044608bc6d602de8b38dea5c46e29d02fdce |
| 4 | 7 | 151 | 0,0,0,3,0,2,0,23,0,20 | 54182faa4c3076268057af570aeddd85afc10871613aab4af5bb16280fafbfdc |

First frame hash equals accepted single-image pilot; 108 commands, 1316 reads, 648 writes, 502784 bytes reported, exact independent expected counters. This is ACCEPTED four-frame physical correctness and a cross-session first-frame anchor, not population accuracy, externally observed AXI traffic or measured service latency. Host timestamp 14:15:18–14:15:57 and release–capture 14:15:45–14:15:57 encompass boot/serial transfer, not image latency. Original review flags preserved.

## Next experiment: full original 1024, compact timed readout with trace-capable PL

Keep exactly the accepted eight-lane trace-enabled bit, PMU, FSBL, geometry and neural semantics for this first full-population baseline. Hardware trace mode remains enabled: PL still emits count/spike/voltage results, the PS still decodes/validates pages. Suppress full row copying and publication in the kernel only, not PL computation or ownership checks. This is a deliberate choice to avoid another route/export and establish full-population readout and timing before a distinct trace-off bitstream. Do not label it optimized trace-off performance. Four-frame full-trace parity and 1024 readout-only parity are separate scopes.

[Population source](../scripts/m08_application_track_a_population.py) admits only exact accepted four-frame original and pinned original full 802816 B pool, preserves original weights/records and first four frames, replaces only APP_FRAMES and pixels. Uses separate workload profile and deterministic exact source transform of accepted owner, without modifying pinned old source files. One immutable 84-byte record per frame: original 17 little-endian u32 fields (frame, prediction, ten counts, commands/reads/writes/bytes, wire trace=0), then two little-endian u64 raw monotonic ns timestamps. Kernel `ktime_get_raw_ns()` spans per-frame deadline setup, configuration/reset, input encoding, PS synaptic/routing work, PL commands, memory transfers, final readout, secure live check and compact result commit; excludes timestamp serialization, initial allocation/ARM/na_init, final tail sentinel and final population publication, sysfs read and UART. Monotonic raw ns is kernel timekeeping output, not raw A53 or PL cycles; verify physical clocksource and actual compiled timing calls on native/physical review. Sum of service intervals vs population first-start/last-end span distinct. Report median, nearest-rank P95, and throughput from explicitly stated interval, no comparison speedup before auditing twin scopes. Preserve per-image 5s deadline, ownership, terminal quarantine, retained allocation and no partial publication. No golden output staged.

Expected (not measured): 1024 frames, 26624 ticks, 27648 commands, reported 336896 read bursts, 165888 writes, 128712704 bytes, compact 86016 B capture (1344 hex lines). All counters below u32 wrap for this population. Independent review checks every epoch/count/prediction/traffic and timestamp ordering, no full-trace claim for these frames. The original TRAIN pool remains owner-local. No TEST access or retraining.

[Separate native Linux builder](../scripts/m08_application_track_a_population_linux.py) derives from accepted Linux runner, replays exact old overlay using reconstructed four-frame header, substitutes full header and deterministic timed owner only; same vendor/config/DT/BL33/PID1 source and actual capture-size compile define. New linked Linux Image and initrd require new binding/BL31 and exact offline loader/timeout review. Actual owner build pending; no new hardware authority. Four focused tests in [population tests](../tests/test_m08_application_track_a_population.py), functional revision ae299f1014bfc6ee737d63f5d02348ae7b5d6701. CI pending at implementation.

## Owner verification, board off

```bash
cd ~/Git/Thesis
git status --short
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_population.py' -v
BASE="$HOME/Thesis_Evidence/M08"
PIXELS="$HOME/Thesis_Evidence/p08_a3_2_stage1024_20261019T003150Z/p07_a4_pixels_raw.bin"
POP="$(mktemp -d "$BASE/m08_application_track_a_population_XXXXXXXX")"
python3 scripts/m08_application_track_a_population.py --out "$POP" --pixels "$PIXELS"
(cd "$POP/receipt" && sha256sum -c SHA256SUMS)
cat "$POP/receipt/result.json"
```

Expected four tests and NPS1_TRACK_A_FULL1024_INPUTS_PREPARED_ONLY. Only if passed:

```bash
LINUX="$(mktemp -d "$BASE/m08_application_track_a_population_linux_XXXXXXXX")"
python3 scripts/m08_application_track_a_population_linux.py --out "$LINUX" --workload "$POP/receipt/workload"
(cd "$LINUX/receipt" && sha256sum -c SHA256SUMS)
cat "$LINUX/receipt/result.json"
sha256sum "$POP/original_application_track_a_population_inputs.tar.gz" "$LINUX/original_application_track_a_population_linux.tar.gz"
echo "$POP"
echo "$LINUX"
```

Expected M08_APPLICATION_POPULATION_LINUX_BUILD_ONLY_PASS (not observed). Upload both originals even on failure. Preserve generated workspace and accepted physical archives. Next verify actual new linked arrays and timing calls, capture extent, DT/BL33 and runtime memory footprint, then new measured payload binding/BL31, offline loader and bounded UART observation policy, distinct cold launch. No board operation in this increment. M08.5.4 remains active for full population and measurement.
