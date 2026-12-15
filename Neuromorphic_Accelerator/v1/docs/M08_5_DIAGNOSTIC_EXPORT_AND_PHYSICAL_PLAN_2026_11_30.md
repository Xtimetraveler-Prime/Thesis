# M08.5 — volatile native boot package accepted; exact checkpoint export and first physical diagnostic plan

## Original owner evidence accepted (offline only)

Owner revision a1dc109948efc09328f43db1c9c3111ee2f87b32. Original uploaded archives independently inspected with tarfile: unique safe regular/directory members, exact ledger, no extras, all 31 input records matched committed Git blobs. Eleven upstream TF-A file blobs matched pinned revision. Native compile and link logs actual exit0 and success markers.

| Receipt | Bytes | SHA256 | Ledger |
|---|---:|---|---:|
| original_volatile_fsbl_review.tar.gz | 501614 | bb218b3cc037fae498f7a92a01c90e1b75726c32e199733dcdff227d2819c2d0 | 22/22 |
| original_tfa_build_receipt.tar.gz | 299016 | d2ecc89d876749944c688ebea89eac035d2797b12b2688be2934ead9ca87a8f2 | 35/35 |
| original_volatile_boot_pack.tar.gz | 2293236 | 56b02cf1a4db4712627edb3c456f03ca3442d848519951f9da0c2a4696a8bc3e | 22/22 |

FSBL native AArch64 EXEC 416696 bytes SHA351dc18d8421e053a1ca5672f82d8e8886a4d284a56e4feaf1a03b028124f2ab, entry FFFC0000, LOADs FFFC0000..FFFD8A40 RWE (vendor combined LOAD), FFFD8A40..FFFD9808 RW, FFFE9E00..FFFE9E88 RW, FFFF0040..FFFFFC40 RW. Exact 443 words at FFFCBE40 unique in file-backed LOAD, SHA 3a323c01f2f8328817ded7c47e852837535f2c2394380603d44a508b5e3308f4. Native staging and final markers present, ATFHandoffParams 136 bytes at fixed OCM. Actual Vitis build recompiled xfsbl_handoff.c, linked, exit0. Volatile BL31 621808 bytes SHA50bca564802b78b0bf12349a363a33d6d75a5560e4d86fc43871ca545bec5c5e, entry1000, RX LOAD 1000..d000 (49152 file/memory bytes), RW LOAD d000..1c000 (13595 file, 61440 memory bytes); independently reconstructed both exact packed LOADs and zero fill. Actual pinned setup includes finalized-only JTAG handoff, GGS6 consume/readback, ten PS registers and XMPU lock, refusal service. All original eight payload lengths/hashes verified, FSBL bytes equal native ELF, PMU bytes equal original accepted PMU, BL33 raw segment independently reconstructed from original ELF, protected DT byte exact prior receipt. Original accepted Image SHA 7f2fd022e7f0df4132f40cabfb1ae9041ff4b59d512d40f42a41ae1a06bb78a4 independently recovered as exact 4648968-byte prefix of packed 5242880 bytes; remaining 593912 bytes zero. CPIO exact accepted SHA e0fa7e34b89279a61083b576284461fb71738372f404ab7d72db27963f92af25, actual dev/console char 5:1, sys directory, 2696-byte /init. No further rebuild of accepted diagnostic FSBL/PMU/BL31/BL33/Linux/DT/route.

## Offline export from exact accepted DCP (new native action)

`scripts/m08_m085_diagnostic_export.py` requires exact accepted pack/FSBL/TF-A original archives and actual checkpoint on owner disk (8724596 bytes, SHA 19870b45a87a4c33783e09566bbfc1465ee6a3bf6a24158d6e77c8854101dad6). Reverify all eight payload hashes, source revision and checkpoint, work on separate copy. New Tcl opens only this routed DCP, checks part xck26-sfvc784-2LV-c, 19583 fully routed/routable nets, zero routing errors, DRC and methodology clean, nonnegative global timing, PL0 period10ns, fan GND->OBUF A12 LVCMOS33. No synthesis, implementation rerun, timing waiver, property override, hardware connection or flash. Native write_bitstream only after checks. Validate Xilinx .bit header, exact device/length/config sync, bind byte hash to eight unchanged payloads in diagnostic_manifest.json, archive even failure. Header checks not configuration or functional proof. This image contains active RTL: **the bitstream by itself is not a deny-only hardware architecture or authorized standalone image.** It is only paired with exact deny-only firmware/DT and a controlled diagnostic; ARM still false. No BOOT.BIN, QSPI modification, hardware access, inference, or physical release. The owner may generate this artifact offline; physical steps below are a review plan, not authorization to execute.

## First physical session plan — review after actual bitstream receipt, explicit owner approval required

Use AMD UG1089 Interfaces (J20 selects JTAG rather than default QSPI, J13 fan connector) and Fan and Heat Sink (default fan runs at constant speed; do not infer that every pre-PL JTAG condition is cooled). UG1137 Loading PMU Firmware in JTAG Boot Mode and UG1209 2025.1 Loading U-Boot Using XSCT/XSDB establish vendor PMU-before-FSBL ordering, and release only A53 #0 for the initial cold attempt. UG1725 2025.2 Loading U-Boot over JTAG describes the vendor narrow PMU debug-gate mask and raw binary download. Exact target list, command availability, actual DAP access while FSBL waits, and transfer rate are not yet physically observed. No use of U-Boot or flash commands. Sources:
- https://docs.amd.com/r/en-US/ug1089-kv260-starter-kit/Interfaces
- https://docs.amd.com/r/en-US/ug1089-kv260-starter-kit/Fan-and-Heat-Sink
- https://docs.amd.com/r/2023.1-English/ug1137-zynq-ultrascale-mpsoc-swdev/Loading-PMU-Firmware-in-JTAG-Boot-Mode
- https://docs.amd.com/r/2025.1-English/ug1209-embedded-design-tutorial/Loading-U-Boot-Using-XSCT/XSDB
- https://docs.amd.com/r/2025.2-English/ug1725-xsdb-reference-guide/Loading-U-Boot-over-JTAG
- https://docs.amd.com/r/2025.1-English/ug1725-xsdb-reference-guide/mrd
- https://docs.amd.com/r/en-US/ug1725-xsdb-reference-guide/verify
- https://docs.amd.com/r/2025.2-English/ug949-vivado-design-methodology/Analyzing-a-Design-at-Different-Stages-Using-Checkpoints

### P0: preflight and operator safety
Fresh original evidence directory and full raw UART + XSDB transcript, manifest hashes, actual native tools. Board completely unpowered before changing J20, fan installed correctly, remove unrelated boot media, disconnect network, preserve stock flash. Use accessible power disconnect and active operator supervision, actual airflow before PMU/FSBL or independent cooling; if fan does not operate, cooling is uncertain, unexpected current/heat/fault, or tool hangs, power off rather than try more operations. No unattended staging. No physical overtemperature test or deliberate thermal fault. No assumption about watchdog activation. No retry, reset, reprogram or arbitrary accelerator MMIO during same powered session; recover only separate verified cold attempt. Do not initiate until explicit approval of exact bundle.

### P1: initial cold observation
Power once in JTAG mode, observe fan/temperature/cooling and record actual USB/serial interface; UART1 115200 8N1 no flow control, capture from before execution. XSDB connect and list targets; ensure exactly intended local KV260, no other JTAG chain, actual IDs (not guessed). Read boot mode via reviewed PS register and target status only as needed; do not probe A4000000/A4001000. Record native help for dow, verify, fpga, mrd/mwr; native target selection/command syntax must match. If readiness not established, stop and power off. Debug opens trust boundary; no ARM provider can rely on this session.

### P2: volatile firmware load
Use vendor documented PMU debug gate operation (2025.2 UG1725 narrow mask 0x1c0 at FFCA0038), then actual MicroBlaze PMU target, download/verify accepted PMU ELF and run. Select actual A53_0 and initial processor reset-release only (do not release other cores or use system reset), download/verify accepted FSBL and run. Observe UART M085 JTAG STAGING ONLY once; do not halt/restart after. This staging record implies the specific firmware passed its PM init and DDR initialization, not proof of all hardware safety. FSBL has a 300s counter-based staging window; prepare all files and commands before powering. Actual elapsed time and counter progress must be recorded. No delay substituted for staging marker. If timeout/failure/missing marker, do not release.

### P3: PL and six raw DDR segments
After stage marker and exact staging record from fixed OCM, use actual FPGA target to configure only the approved bitstream via JTAG. Confirm native configuration success and physical fan. Select reviewed system-memory DAP target (not arbitrary processor halt); load exact binary payloads at manifest addresses with documented raw download and verify, never an ELF download that changes PC. All six raw segments must be verified byte-for-byte (5403392 bytes), including BL31 zero fill and padded Image. No writes to DMA pool or PL CSR. The actual DAP transfer while FSBL waits is unverified; if native command refuses, times out, changes execution state or verification fails, stop and power off without release. Do not bypass access protection or issue arbitrary debug resets. Read/record entire 136-byte M08W staging record before and after all loads: little-endian words 0x5738304d, 1, 0x08000000, 0, 0x10, 0, followed by 28 zero words; GGS6 must be FFFE9E00. No record rewrite, no user-set PC or fabricated M085. Require all actual download/verify results, PL completion, cooling and unchanged record. No automatic stage continuation from mere command exit.

### P4: one explicit final release (separately reviewed)
After P3 evidence and operator authorization, the only staging release is one aligned 32-bit word 0x4d303835 at FFFE9E80 (last flags low word); FSBL validates full record and itself enters BL31. Do not change handoff pointer or entry. Observe ordered raw UART transcript through final stage, ten actual PS values/masks, XMPU ctrl=8 poison=00100000 lock=1 ISR=0, BL31 fixed NS address, deny-service marker, Linux PID1 M085_RESEARCH_INIT then M085_CAPTURE_UNAVAILABLE and M085_INIT_IDLE_NO_COMMANDS. The existing FSBL PCAP/isolation polls can block; operator must be present and power off on failure. No commands to Linux, no accelerator MMIO, no capture expectation other than unavailable. A completed transcript is not authorization, and no inference is run in this first boot.

### P5: evidence acceptance and cold recovery
New offline `m08_m085_deny_uart_review.py` accepts only a single ordered complete original raw ASCII transcript, ten exact expected mask/readback values and lock status, final deny markers; rejects repeated/missing/misordered markers, actual PS/XMPU mismatches, panic/exception, unexpected inference capture, sysfs failure, and control bytes. Does not turn matching text into proof of physical safety, debug closure or authorization. Upload original raw UART and XSDB logs, artifact identity, elapsed/cooling observation, target listing and all readback/verify evidence, including failure. Power off; restore J20 only unpowered. Next determine actual boot result and remaining lifecycle protection (CCI/other DDR paths, FPD/LPD/XPPU, PCAP/debug/reset/clock, physical quiescence and real EL3 provider). Never use JTAG diagnostic as trust witness for full inference. No physical actions have occurred in this increment.

## Next owner verification (only one native action)
```bash
cd ~/Git/Thesis/Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_diagnostic_export.py' -v
python3 -m unittest discover -s tests -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
BASE="$HOME/Thesis_Evidence/M08"
EXPORT_OUT=$(mktemp -d "$BASE/m08_m085_diagnostic_export_XXXXXXXX")
python3 scripts/m08_m085_diagnostic_export.py --evidence-root "$BASE" --out "$EXPORT_OUT"
cat "$EXPORT_OUT/receipt/result.json"
ls -lh "$EXPORT_OUT/original_diagnostic_export.tar.gz"
```
Expected OFFLINE_DIAGNOSTIC_BITSTREAM_PASS, bitstream_created=true, arm_enabled/boot_authorized/physical_release=false. Upload original archive even failure. No further firmware rebuild/route. After actual bitstream provenance review, obtain explicit owner authorization and plan actual first powered observation. M08.5 active, draft PR95 unmerged.
