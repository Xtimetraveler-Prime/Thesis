# M08.7.2C — verified passive observer and guarded readout candidate

Owner actual Icarus 12.0 replay at `e88e6072b1d095a8e138bf200aacf4c621291e01` PASS, six frames, 32 fault cases. Uploaded exact 19569-byte report `m08_option_b_pl_profile_rtl_20261217T135734Z.json` SHA256 `7d31c8fd71de5c704b1e6cf418a1b32f4dbbff8bf793036929ee61d8cda53601`. Independently recomputed six partitions, fractions, frame/tick/group counts, logical/AXI/bank conservation and baseline cycle identity. No original failure discarded. Report pins 12 candidate source SHA256s (identical across geometries); new projection checks all against those exact bytes before staging. Owner actual simulation evidence is accepted for passive observer only.

| Geometry | Trace on | Trace off | Empty |
| --- | ---: | ---: | ---: |
| 32 | 54092 | 54078 | 21565 |
| 1000 | 708620 | 708609 | 51578 |

Trace-off row wait 57.2451/67.0636%, residual scanning 35.9055/3.1165%, weight consume plus scaled RMW 6.0598/28.8520%. Empty residual scanning 98.0199/86.7036%. Synthetic model only, no target conversion, no isolated DDR service claim. Preserve all original evidence and full96.

## Candidate interface

[Readout projection/replay](../scripts/m08_option_b_pl_readout.py) adds only projected CSR/HPM and testbench changes, original files untouched. Distinct NBC1 version 0x00020000, existing ID unchanged. 0x180 epoch, 0x184..0x1fc 31 aligned little-endian u32 words in existing observer order. All new addresses read-only; original write decode remains unchanged (illegal write is terminal). No new control or privilege, no readout feedback into work or result commit. Existing owner must not be used unchanged: new version requires explicit owner contract, collect epoch and 31 words before ACK, recheck epoch, preserve normal result and full96 checks, reject bad read without commit, separately time readout. No new owner or capture format implemented in this increment.

Admission requires live, matching nonzero result epoch, observer valid/no error, not ACK, correct PROT, no pending or presented writes. Capture one word at AR and recheck live/epoch/valid before RVALID. Denied capture never becomes authorized; zero DECERR. Once offered AXI response is held stable; reviewed normal bridge rechecks its authority at downstream response capture. Existing bridge serializes read/write, verifies address, master, PROT, shape. No promise of revoking already offered data. Native wrapper unchanged, same clock input; annotation not a measured clock. Candidate tests exercise existing status and HPM authority/traffic/trace cases, 12 extra CSR cases per geometry (including loss, epoch mismatch, concurrent ACK, incorrect PROT), read all 31 actual words through HPM, wrong master/PROT/address and after ACK denial; default deny. Native wrapper elaboration only. No native build or board.

Assistant verified source insertion anchors and reversibility against actual pinned files; no real simulator available locally. Corrected prior owner report accepted, new RTL/CI pending. Run:
```bash
cd ~/Git/Thesis
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_pl_readout.py' -k GuardedSourceTests -v
OUT="$HOME/Thesis_Evidence/M08/m08_option_b_pl_readout_rtl_$(date -u +%Y%m%dT%H%M%SZ).json"
python3 scripts/m08_option_b_pl_readout.py --out "$OUT" && sha256sum "$OUT" && echo "$OUT"
```
Expected M08_7_2C_GUARDED_PL_READOUT_PASS csr_geometries=2 hpm_executions=3. Stop on any failure. Next owner integration and capture/reviewer, exact native route, overhead calibration and clock evidence. Preserve all 18 guards, original TRAIN/weights/order, TEST seal, no warm rearm or allocation release; no native/physical authority.

## Owner guarded readout acceptance (2026-12-17)

Actual uploaded owner report `m08_option_b_pl_readout_rtl_20261217T141248Z.json`, 6834 bytes, SHA256 `f0369396d7779cc292a884fbf3cef544da0f0b1e8fd3698dd3c53fd8fa22d5cd`. Owner functional revision associated with the preceding instructions and live PR HEAD `3c52a396ac5827e0068ce10b4a3c75e1b67c35d8`; report has no embedded Git revision or simulator version, so association is supported by exact source identities, not an embedded revision signature. Independently inspected JSON bytes and all five execution entries. All 18 original Git blob IDs verified against exact live revision; 12 prior passive projection SHA256 entries match the previously pinned owner-verified projection and corresponding current candidate entries. For the eight additional readout sources, independently reapplied all 15 insertion/replacement anchors to actual connector source, reversed to byte-identical originals and computed all eight projected SHA256s; all match report. No claim of rerunning Icarus in assistant environment or of rehashing the previous passive report in this increment. The prior passive result remains accepted per the historical record above.

| Actual reported execution | Compact | Scaled |
| --- | ---: | ---: |
| CSR status cases | 8 | 8 |
| Additional guarded CSR cases | 12 | 12 |
| Enabled HPM profile words | 31 | 31 |
| Protected-frame cases | 6 | 6 |
| Trace records | 1092 (trace on) | 0 (trace off) |
| Profile total cycles | 51775 | 64509 |

Fifth combined execution set includes the compact disabled HPM default-deny PASS (five bench invocations total: two status, three HPM). Native pin-wrapper elaboration true; actual Icarus RTL true, native_routed/physical_authorized/physical_measured false. The projected HPM bench reads epoch before/after all words, verifies stability and phase partition, selected count/traffic conservation against actual model handshakes, wrong master/PROT/misaligned/out-of-range denial, no result perturbation while held and denial after ACK. The compact and scaled fixture uses synthetic one external event and HIDDEN prior-hidden events (not the earlier populated replay); derived logical beats 34/1063. These cycle totals are NOT the earlier 54092/708620 etc. or an overhead delta, nor a matched compact/scaled performance comparison. No cycle-to-target conversion. The JSON does not contain the 31 raw vectors, separate HPM wall-time/overhead or per-phase percentages for these executions, so conservation is supported by actual bench assertions/markers, not independently recalculated from missing vectors. Full CLI terminal transcript and focused source unittest transcript not separately supplied. Source hashes and bench outputs support acceptance at actual owner RTL readout scope only.

Prior passive experiment suggests reader/row waits, residual scan cost and scaled RMW commits are useful .3/.4 hypotheses. Row wait includes reader/buffer/handshake behavior, not pure DDR. Empty scan share is large but from synthetic stimulus. The new readout verifies how to retrieve such measurements, not physical performance or zero software readout cost. The old observer's total excludes first-result offer, hold and ACK, so reads before ACK may increase PS wall service without changing observer total; measure separately and do not add nested PL cycles to exclusive software buckets. Prior x86 median overhead 33.370/34.704 us is not target overhead.

Exact functional CI observed 12/17 successful, five in progress, no observed failure (M08 PR [50072432163](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50072432163), real RTL push [50072411408](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50072411408), real RTL PR [50072432345](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50072432345), M07 push/PR 50072412096/50072432538). Final counts pending; inspect exact jobs/logs before subsequent acceptance. No new native build or board access. **Guarded PL readout owner RTL ACCEPTED; M08.7.2 remains ACTIVE.**

### Next development boundary: combined owner/capture source integration

Existing `nb_init` in [runtime](../kernel/m08_option_b_runtime.h) requires 0x00010000, so old owner cannot use the new 0x00020000 candidate unchanged. Existing [software profile](../kernel/m08_option_b_profile.h) and [source/reviewer](../scripts/m08_option_b_profile_source.py) have 200 B trace-off record with original 84 B prefix and exclusive 9-bucket timing/call counts; `nbp_run` ACKs the result before returning, when the PL snapshot becomes invalid. Design a distinct reversible version-pinned owner/runtime projection for both geometries (do not change accepted old sources), read epoch and 31 words through guarded existing MMIO while matching result is held, recheck epoch/result/authority before ACK; preserve original checks and full96 LIVE exchanges and fail closed on stale, invalid, inconsistent, truncated or faulted snapshot. Retain original numerical/traffic prefix and private whole-population publication; define a distinct capture schema/extent, observer word order, explicit readout wall-time bucket or separately labeled span, update deterministic counts/clock samples, deadline and memory/capture range checks, validate exclusive conservation, epoch, bounds, logical/AXI/bank relations against matched workload where observable. Distinguish nested PL counters from exclusive PS wall time and actual measured clock; no arbitrary subtraction. Test actual portable C model callbacks and reviewer on both geometries, ABI refusal, read/epoch/authority/deadline/fault negatives, original numeric/traffic and callback-order parity (explicit new reads allowed), no commit or retry on failure, and existing real RTL as relevant. Stop after source/PC verification and evidence; native synthesis/route/DRC/resource and exact payload/binding/cold gate later, then separately measured A53/PL clock and target calibration on reviewed instrumented candidate. Preserve all 18 consumed guards, frozen twin, original TRAIN order/weights and sealed TEST, no allocation release/warm rearm/merge. No reason to repeat successful owner RTL reports just to resume.
