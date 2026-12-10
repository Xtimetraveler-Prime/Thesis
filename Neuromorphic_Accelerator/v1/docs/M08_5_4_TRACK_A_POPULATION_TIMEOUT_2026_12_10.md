# M08.5.4 — full1024 timeout: physical partial acceptance and scheduling correction (2026-12-10)

## Actual failed original, preserve consumed experiment

Owner original `m08_application_track_a_population_physical_e7H2yR1w/original_application_track_a_population_physical.tar.gz`, 43,546,004 B SHA256 `44f6ee40d929477fa5cea187c2918f3172f3977e0717ec45b6aaa02a59fae187`, owner revision fcc37661c9372c97a227495e78676dced28a8f40. 136 safe unique tar entries, 123/123 SHA256 ledger entries verified (ledger SHA 3892e75d59efcee4cc3aee3483a5764c8b7ae2e86f060043d57805fbb93fb999). 89 archived source files, 87 byte-identical to accepted native original, two new physical launcher/test Git blob IDs 09dc69c66ec568d3b493ed92dd76f2436503a1b8 and 509ff925b064baa2f2ee673bc078c6be64ccde2e. Nested native original byte hash exactly accepted 24cb7046... . Guard SHA 15520d40f0c5ba25a721894207e0cbee5c260f5868a5dc422f630fa0266c9bd1; never delete or reuse. Preserve original failed receipt without altering host outcome flags.

Actual exclusive /dev/ttyUSB1 and empty prelaunch, JTAG modes both zero, PMU/FSBL, PL configured, PCAP a0002fde, all eight staged files/bit exact accepted native bytes, six actual DDR readbacks equal transport (6,394,500 B), all three 136B stage snapshots SHA 596f76a8cffa965f5158a82939e8da88e4b5bf76909456d743cc1b2cee4a0242. One release at 14:46:49, UART-only tail, XSDB timeout at 14:51:49 (exact 300s), exit 1. UART 104816 B SHA 3ba1b2d325b8a14482b553cf04e79fd971c02c051ef3c8bf01540c769a34ca0c. Startup qualification PASS, boot hashes verified, HP0 XMPU locked, Linux boot, CLAIM seq95, ARM seq297. Actual owner marker M08_APPLICATION_OWNER terminal rc=0 frames=1024 capture=1 retained=1 followed by INIT and CAPTURE_BEGIN. No CAPTURE_END or IDLE marker; final UART line truncated. Thus driver reports completion of all 1024 and publication of capture; independent full numerical/timing acceptance is **INCOMPLETE**, not a hardware numerical failure and not a successful population benchmark. No further target access or release claim.

Direct decoding of retained UART hex body: 658 lines, last 110 hex chars, 84206 hex chars total = 42103 bytes, 501 complete 84B records (42084 bytes, SHA 0ae50d3b74c95faa4096d015ba5d4d2a9507f3d69835637f5c70582c96f12b37), 19 bytes of next frame. Independent integer matrix recurrence from all original frozen pixels (raw pool SHA 739006f0...) and linked original weights/records: exact 501/501 predictions, 5010/5010 counts, all 501 consecutive epochs and per-frame counters (27/329/162/125696/trace0), monotonic ordered timestamps. No data for remaining complete records; do not reconstruct missing actual results from expected outputs. Physical timer reported 99.99MHz and switched to arch_sys_counter before owner. Preliminary prefix-only latency (trace-enabled hardware, compact wire capture): min 283746228 ns, median 284079721 ns, nearest-rank P95 284393304 ns, max 486540776 ns, sum 142736859811 ns, span 142736906371 ns, mean 284903911.798 ns. 501-frame sum/501 is not full population latency. The first 501 trace is not a random sample or final benchmark. RCU warning overhead confounds service timing, not removed from these actual measurements.

## Root cause and bounded correction

The 300s observation limit covered boot, 1024 image services, and serial retrieval. Prefix latency ~284 ms implies roughly 291 s of image services alone if representative; 172032 hex characters plus CR/LF at 115200 8N1 require roughly 15 s even at ideal line rate. Actual timeout was during capture, after owner success. No evidence of wrong J20 or numerical fault. In addition actual log has five RCU stall reports (5252,21007,36762,52517,68272 jiffies) and stacks inside app_probe/na_exchange/app_live/SMC. Actual closed config CONFIG_PREEMPT_NONE=y, HZ=250, maxcpus=1. Long synchronous probe never yields between image services; this starves the RCU kthread. Do not suppress warnings or disable watchdogs. Provide process-context cond_resched() at each completed image boundary, after end timestamp and timestamp serialization and before next deadline, with explicit linux/sched.h include. Retain mutex/owner lifetime, per-image deadline, neural semantics, every SMC/health check, sentinel, quarantine, full capture publication and same trace-enabled bit. Timing boundary still excludes between-frame scheduling; measure total span as well. Native and physical evidence needed to show scheduling actually resolves warnings. The next gate chooses 480 s post-release observation cap (with 840 s host backstop) and unchanged 262144 B UART cap, no change to single-release/JTAG/staging/secure checks. This is a bound for a supervised experiment, not an execution guarantee.

[Recovery Linux builder](../scripts/m08_application_track_a_population_recovery_linux.py) pins exact failed original, guard, original sources/transport/readbacks/partial capture identity; recovers exact workload from accepted nested package, no pool regeneration. Replays prior Linux overlay and changes only effective owner source SHA 5ffc372e735479ce56f81bce2632199c9b90c7f7df1e6bd2af566010bd5d0067 -> 7a625348501f93c53d22a647d049b70a59968349e42515ae4e4185a9ac32df9f. Native builder checks actual cond_resched relocation, previous raw timer calls and standard Image replay. Emits longer structural UART gate only (not a runnable loader). Three focused tests check exact owner delta/outside timing, gate/full-vs-partial and wrong original refusal. Functional revision b36ca4ce851edcbba3010254fb5468957f429a7d; CI pending at implementation. No board IO, new physical launch or native build by assistant. Linux change requires new measured Image binding/BL31 and distinct package/guard after native review. No rebuild bit/PMU/FSBL or retrain/TEST, no repeat consumed package. M08.5.4 remains active.

## Owner verification — board off

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_population_recovery_linux.py' -v
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_population_recovery_linux_XXXXXXXX")"
python3 scripts/m08_application_track_a_population_recovery_linux.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_track_a_population_recovery_linux.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```

Stop if tests fail. Expected M08_APPLICATION_POPULATION_RECOVERY_LINUX_BUILD_ONLY_PASS. Upload original even if failed, preserve workspace and exact previous failed archive/guard. Next inspect actual linked scheduling call, preserved timing and weights, Image/DT/initramfs, generate new binding/BL31/package; distinct supervised cold experiment only after independent review. Require complete 1024 records, no RCU stalls, correct clock and all output parity. No comparative speedup or full population acceptance from prefix.
