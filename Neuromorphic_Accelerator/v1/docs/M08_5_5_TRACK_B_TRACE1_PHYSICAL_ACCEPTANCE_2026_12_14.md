# M08.5.5 — first scaled Track B physical acceptance (trace-one)

2026-12-14. **ACCEPTED for this distinct cold, trace-enabled one-image Option A experiment.** M08.5.5 remains active; no full-population or generic lifetime acceptance. Follows [final cold gate](M08_5_5_TRACK_B_TRACE1_PHYSICAL_GATE_2026_12_14.md) and [approved scaling sequence](M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md).

## Original evidence and provenance

Owner uploaded `original_application_track_b_trace1_physical.tar.gz`, 48,753,505 bytes, independently calculated SHA256 `a3b156faf910223035043abc669320a864cba3b517318e8947e29badaefab5b1`. Original session path from guard: `~/Thesis_Evidence/M08/m08_track_b_trace1_physical_VzqBuCIt`. Owner revision `27645f6a05245c17adaf9a6661af94e17a3b2ebe`; exact push/PR CI 18/18 PASS, [actual real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49374003930/job/151954221738): 1215 tests, 1213 passed/2 skips, all six focused physical-gate tests PASS. Uploaded bytes opened and independently reviewed with Python, not merely owner summaries. 175 safe unique regular/directory archive members, 161/161 SHA ledger entries matched, ledger SHA `1014ec097259406d102e95ae52b969ee170111f1b420f32db839114c7c043fdb`. No extraction of arbitrary paths.

| Nested original | Exact SHA256 | Independently verified ledger |
| --- | --- | ---: |
| Offline package | c8f97b1057c23e60625d4e237dcd5105a6a54981f78b5c27e89432e3f335a4af | 132/132 |
| Native BL31 | e97acf773f8b454ee4deccea1623c0f8aeaf0d0d36c2a0943134acd96f5be9e0 | 172/172 |
| Protected FSBL | d1bee0744ab09acbd89e1045d23c29aa254c564222dcf995f67cca07d795bc15 | 117/117 |
| Clock review | c9c1f20654cc649d56c6a6702844487d94146dc015f59a4bd9e3a1f0529e83ab | 53/53 |
| Baseline boot inputs | 988fe25ff6c1d272c6ac7aafd55042fa1de4fc9ab39e3e4ebf5388d2944e8873 | 120/120 |
| Native export | f9fe42ba95d9304abf4d0a0a232ccb13a6e1e85d214aaa89be5835ff8e064ebd | 64/64 |
| Native route | e552691c3fb5b07eeed424b860b840e78226b7f8f5e052d8f9a529b3627db38d | 119/119 |
| Native disabled Linux | 782faa0fd456e168523682f3ac95f9999dadf315adf6f655ad448bc3fda2f85e | 110/110 |
| Prior PMU original | 7e55ff7cf536f42c5fc261ddf3ea48ebbeb94e32a7cec6941fb13dfb41c5fdec | 35/35 |

All match previously admitted digests (PMU nested identity preserved). All 108 packaged source inputs byte-identical to physical receipt, plus five added physical launcher/reviewer/test inputs independently matched Git blob IDs at owner revision: `61698cfb188df245d596b5aa1c9f2f99b82e786b`, `9de24058240b56ef448cd26f306fc061cc15e6b8`, `b92812d9dacc9f222efef9a2b01419b90c779c06`, `2b3656cb1edbc9353ca76d2b02d18c86c90032c1`, `7049026aea387dc8d4b6e787fb9a9d62275d7188` respectively Phase2D.2 launcher, original application launcher, scaled launcher, scaled UART reviewer, scaled test. Total 113 inputs. Not a new vendor build or reexecution of all historical source/native checks; prior local admission and exact archive identities retained. All six archived clock reports byte-identical to nested route originals. Reported PL0 timing: 55203 endpoints, zero failing, twelve zero check_timing categories, prior setup/hold +0.373/+0.016 ns; no blanket CDC/reset proof.

## Cold launch and protection

Original manifest SHA `37a49cacf6546076b875fcfef73e4bcb5761f8de88232738ce143ccd7e04dd4f`, independently derived exact transport runner `9802dc074eca0dfb629e4ee50cf0347f6aaaefa0474afafd88006445deb0ea9b` from original by single bound DT size/hash anchor replacement. Transport manifest SHA `b0d3abf21fc1d2d55d4f5080b351a6bb8dd426bd62cbf3db533f2e058447cea9`. Bitstream SHA `dfc4aaffa77a52888208ed2d7d45e463217dc23498f9e363559365466d7faa61` identical across export/native/package/physical copies. All eight transported payloads equal exact native inventory/package bytes except two zero bytes after authenticated DT totalsize46310. All six DDR readbacks byte-identical to aligned transport spans (9,212,588 bytes), three M08W stage records independently checked. Bound DT SHA `cecf1b82a7c3861501cf8a74139ac270e2124e7f4e07e0a9f6193937536d1d7c`, padded SHA `ae373845f5dd83541e8a4817ff0044c07532e37a3fb16c6acaaa300609566e28`. Original archived XSDB smoke 104 bytes exact previously accepted digest; definitions-only Tcl output pass, stderr empty. Actual XSDB exit0, dedicated PTY, exclusive UART, zero prelaunch bytes. Boot mode USER/POR zero (JTAG), exact bitstream configured; six direct readback markers, single FSBL release at 12:48:57, UART-only observation afterward, structural completion 12:49:54. Log evidence supports this procedure, not external observation of cooling or power state.

UART staging/deny, HP0 XMPU3 locked, startup qualified ARM disabled, four bound payload hashes verified before CLAIM; CLAIM seq95/state1 rc0, ARM seq297/state3 rc0, owner terminal rc0 frames1 capture1 retained1, dedicated PID1 idle no commands. No release operation, panic, SError, startup/transport failure or RCU/lockup warning in reviewed transcript. General ABI0x10000, original protected PMU, 96 exchanges/LIVE retained in admitted binary and modeled native fixture, not independently counted/timed on physical general firmware. No general fault coverage, global drain, allocation release or warm reuse claim. Original result flags remain false as designed (independent acceptance required).

Nine earlier guard SHA values all match owner final offline preflight and prior accepted records. Tenth consumed guard archive bytes SHA `62300999b2190aab1e6ae066915734e679b94647510aebc1c545b5641723c56d`, persistent name `m08_application_track_b_trace1_attempt_c8f97b1057c23e60625d4e237dcd5105a6a54981f78b5c27e89432e3f335a4af.json`. Bound to exact pack, runner, manifest, owner revision, session, approval, frames1 trace true. Preserve all ten; persistent disk copy was not separately accessed by assistant, require exact match in next local gate. No rerun of consumed pilot.

## Independent neural and timing review

Raw UART 647989 bytes SHA `5bccfd47ffed1068c91c590b6c4a3e7fdee94e2af9644ba14fdc780e8ecf604b`. Reconstructed exactly 4926 hex lines, 630408 hex digits, 315204 bytes; equals retained inference capture SHA `d99d2f2f72a193958b14b89b0cf6c9b48fb79851bb002b7edefbba94b2adf112`. Original header 2320510 B SHA `06965a63e458fe8148d4e4e6ddd75365d22a1d7f5ccbb133873a5cdd65ea8495`, identical to nested protected FSBL copy, exact original selected pixel SHA `5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3`. Parsed original 784000 hidden weights, 10000 readout weights and all 1010 full-decay eligibility records. Independently recomputed via NumPy signed64 matrix recurrence, not by executing archived launcher/validator: quota encoder phase=(t+17*i)%25, 25 injection ticks and drain, previous hidden spikes feed readout, signed24 saturation, strict thresholds32/8, zero reset, first-index argmax. Compared all 26x1010 rows (count/spike/voltage) and header counters. 0/78780 mismatches; counts [0,25,0,0,0,0,0,0,0,0], prediction1. This is agreement with independent model, not a separately verified dataset label or full-population classification accuracy. Original TRAIN pool and comparison oracle pinned, full external scalar report not separately opened here; no official TEST access.

| Quantity | Result |
| --- | ---: |
| Frames / ticks / neurons | 1 / 26 / 1010 |
| Input events (independent computation) | 1212 |
| Hidden spikes (independent and trace verified) | 1489 |
| Readout spikes | 25 |
| Trace rows / fields | 26260 / 78780 |
| Reported commands / reads / writes | 27 / 6984 / 3429 |
| Reported accounted AXI bytes | 2665728 |
| Raw begin/end ns | 147804238 / 495748258 |
| Service interval ns | 347944020 |
| Service ms | **347.944020** |
| Reciprocal service rate (not measured throughput) | 2.874 images/s |

Observed current range -268..178; hidden per-tick spikes 58,62,60,60,57,59,58,61,55,61,58,64,59,57,59,60,61,58,60,59,61,61,64,57,60,0. Physical timer log 99.99 MHz, clocksource arch_sys_counter switched before owner terminal; raw monotonic interval positive and below 5s. Includes per-frame encoding, PS accumulation/routing, command/transport, lifetime, neural execution and trace capture; excludes startup/ARM, UART serialization and offline review. Not PL-only latency. Device-reported/accounted traffic divided by interval ~7.661 MB/s, not measured bus saturation/bandwidth. No per-component attribution from general ABI. Prior trace-on native resources 16150 LUT, 9745 FF, 0 BRAM/URAM/DSP; same bitstream identity.

## Descriptive comparison and disposition

Frozen v3 authenticate-once Track B median 7225.137459 ms across 1023 ordinary frames, [approved reference](M08_SCALED_TRACK_B_AND_PHASE3_SEQUENCE_2026_12_14.md); ratio 20.7652 between that historical median and this single trace-enabled service interval. **Preliminary descriptive ratio only**, not matched speedup, not evidence of population throughput, repeatability, accuracy, or security equivalence. Different measurement boundaries and protection implementations; exact twin raw original not reopened here. Do not compare scaled and compact workloads as matched speedup. One physical sample is insufficient for distribution or variance. No power/energy measurement. First scaled physical parity accepted; next distinct three-image trace-off profile to verify retained session/frame-reset behavior, then full1024 matched population with final trace separately and separate exact native/package/cold guards. Retain 96 exchanges; Phase3 only after baseline; M08.6 then M08.7. No more evidence required for this scoped acceptance; preserve the archive and persistent tenth guard for next local gate. No physical operation or new functional work by assistant in this documentation-only review.
