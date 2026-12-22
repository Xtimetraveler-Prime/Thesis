# M08.7.2C — combined guarded owner/capture source integration (2026-12-17)

**Status:** implemented at functional revision `1aeb580c827f8047677eb517432f44564b74e2aa`; connector source identity/projection checks PASS; actual portable C/reviewer test execution and owner-local verification pending. No new RTL, vendor build, board operation, target timing, acceptance or release. See [prior owner guarded RTL acceptance](M08_7_2C_GUARDED_PL_READOUT_2026_12_17.md); do not repeat it merely to resume.

## Design and compatibility

[Projection and independent reviewer](../scripts/m08_option_b_guarded_owner.py), [portable snapshot helper](../kernel/m08_option_b_snapshot.h), [C callbacks](../tests/m08_option_b_guarded_owner_test.c) and [test driver](../tests/test_m08_option_b_guarded_owner.py) are new files only. Preserve exact old owners, profile/runtime, original 84/200 B formats, read/write authority, full96 LIVE and accepted RTL. Source staging checks nine original Git blob identities; the owner projection is reversible to each accepted compact/scaled owner, with only version, bounded read allowlist, trace-off capture extent/name and profiling changes. The existing write whitelist, static pool, allocation ownership, deadlines, terminal quarantine, tail sentinel and all-or-nothing population publication remain unchanged. Stage a new external directory only. The projected Linux owner and header names are for alternate source staging, not native build integration.

New ABI 0x00020000 only. Read matching nonzero epoch at 0x180, exactly 31 aligned words at 0x184..0x1fc, recheck epoch, validate before existing final status/frame/LIVE checks and ACK. Each read has original guard pre/post; a failed read, inconsistent snapshot, clock rollback detected before ACK, stale epoch, expired guard or denied final LIVE is terminal, no ACK/retry/private frame publication. Existing full LIVE exchange sequence unchanged; no new SMC. A failure after an already accepted ACK still prevents publication and quarantines, not an undo of a physical ACK. No claim of atomic protection against asynchronous physical failure. The owner publishes only after all 1024 frames, pool integrity and final LIVE; failure clears private capture. Distinct sysfs name `option_b_profile_capture_v2`, mode unchanged.

## Wire format and accounting

Little-endian fixed 344 B record; 1024 records = 352256 B (344 KiB). Preserve first 68 B of numerical/traffic prefix. Raw PS ns start/end at 68/76; ten exclusive u64 timing buckets at 84 (original nine followed by guarded snapshot read/validation), ten u32 call counts at 164, u64 clock sample count at 204. ABI u32 at 212, frame/snapshot epoch u32 at 216, 31 u32 observer words at 220 in [existing observer order](../scripts/m08_option_b_pl_profile.py). The new bucket includes epoch/word reads and validation including independent pixel quota count, not isolated MMIO latency. Private serialization of words is in existing private commit bucket. Exact calls (0,1,25,32,700,3,27,55,1,1), samples = 2 + 2 * sum(calls). Exclusive buckets sum to raw service interval, not to PL cycles. Last timestamp excludes final guard/profile bookkeeping as in preceding source profile. Instrumentation perturbation and overhead unmeasured; do not subtract x86 calibration or use simulated PL frequency.

Total positive and equals 18 phase sum; 12 nested event counts individually bounded by total (not summed into exclusive time). Load=25, launch=1, neuron clear=ceil(H/16)+1, group clears/captures/calculations/commits=26*(ceil(H/16)+1), accepted ticks=26, trace backpressure=0. External event count independently calculated as sum floor(25*pixel/255); prior hidden count bounded by 25*H (not independently reconstructed without trace). Logical reads=ceil(H/16)*external+prior, equal consumed weight beats and accepted AXI R beats; existing completed read-burst/byte registers at 0x40/0x48 supply per-frame deltas, exact AR count and 16 bytes per logical beat with 1..16 beats per burst. Scaled bank read/write=logical+groups, scaled RMW commit=logical; compact zeros. Readout checks do not establish independent hidden event count, off-chip measured energy/traffic or target clock. Nested wait counts may overlap.

Independent Python reviewer requires authenticated-by-caller 1024x84 B baseline, 1024x784 raw ordered TRAIN-derived pixels, 1024x344 B capture, explicit hidden geometry. It checks extent, order, exact 68 B prefix equality, counts/first argmax, monotonic timestamps, calls/samples/partition, ABI/epoch and work/traffic/bank invariants and returns hashes plus separate wall and PL data. It is a source reviewer, not an original-evidence authentication or physical acceptance gate; actual exact-package integration and raw capture acquisition/authentication still need future work. No TEST access, no retraining.

## Verification

Connector at exact functional SHA: nine original pins verified; actual edit lists parsed independently and reversibly applied to source: runtime 1 anchor, profile 11 anchors, compact/scaled 8 each (28 anchors total including repeated owner projections). All reversed byte-for-byte. Actual Git diff four additions, no changes to baseline files. No actual checkout available in assistant container; direct git DNS resolution failed, no Icarus installed. No execution of new committed C/ Python unittest by assistant. The new test driver compiles with cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 and runs both geometries in a portable model; intended 4 positive frames / 20 negative cases, exact numeric/traffic prefix and normal callback order after filtering 33 added reads, no extra LIVE, no ACK on failure, no retry, short capture rejection. Python synthetic full populations exercise both geometries, mutation and extent cases. These are test intentions, not observed pass counts.

At exact functional HEAD, GitHub Actions 12/17 completed success, 5 in progress, no observed failure. Relevant M08 [PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50077096439), [real RTL PR](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50077096742), [real RTL push](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/50077078284) reached M08 test discovery, running; M08 source compile step successful. In-progress job log download returned 404 BlobNotFound. Previous functional revision still had five running as observed on resume; no old result transferred to changed source. Check final actual relevant jobs/logs at the new exact functional SHA; owner run pending.

Owner PC commands (clean checkout, Python 3, C compiler; no Vivado, no board):
```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git switch agent/neuromorphic-accelerator-v1-phase3-lifetime
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
git merge-base --is-ancestor 1aeb580c827f8047677eb517432f44564b74e2aa HEAD
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
command -v cc
python3 -m unittest discover -s tests -p 'test_m08_option_b_guarded_owner.py' -v
```
Expected (not observed): `M08_OPTION_B_GUARDED_OWNER_C_PASS geometries=2 frames=4 negatives=20`, two unittest methods OK. If failure, preserve output and stop at source boundary, fix only that boundary. Do not launch or rebuild hardware.

After source tests/CI pass: exact owner review; prepare separate native route/DRC/resource and kernel/DT/TF-A/package binding of projected RTL and owner, independent capture provenance and exact gate. Target overhead/attribution/clock calibration only afterward. No inherited package or physical authority. Preserve all 18 consumed guards and original failed/accepted evidence; no warm rearm/free/merge.
