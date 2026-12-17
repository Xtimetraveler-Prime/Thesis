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
