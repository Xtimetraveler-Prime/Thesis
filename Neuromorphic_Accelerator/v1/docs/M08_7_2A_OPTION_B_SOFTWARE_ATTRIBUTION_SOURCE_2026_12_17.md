# M08.7.1 reconciliation tooling and M08.7.2A Option B attribution source

2026-12-17 America/Denver. Owner supplied the existing four accepted accelerator archive paths, three compact pair report paths and scaled authenticate-once report/capture directory, and requested progress to the next increment. Interpret this as authorization for parallel offline evidence reconciliation and source-only attribution development, not acceptance of unread original bytes or a new hardware release. Parent `9047ac5e6703e9fa50e462917e7b217e4201d5f3`, [draft PR #96](https://github.com/Xtimetraveler-Prime/Thesis/pull/96). No changes to accepted runtime, timed helpers, static owners, RTL, protection firmware, frozen twin, model, or originals.

## M08.7.1 — owner-local reconciliation

[Reconciler](../scripts/m08_matched_ordinal_reconcile.py) uses the exact located owner-relative paths and existing committed archive/capture pins from [the audit](M08_7_1_MATCHED_EVIDENCE_AND_TIMING_BOUNDARY_AUDIT_2026_12_17.md). Rehash all four outer archives, read unique regular capture members without extracting to disk, reject unsafe/duplicate names, verify pinned capture SHA and extent, parse ordered numeric and timing fields; verify A/B counts and prediction equality for each track. Outer exact archive SHA binds previously reviewed ledger; this is not a fresh nested native ledger or numerical oracle replay. First1023 and all1024 distributions, nearest rank, actual first-start to last-end span, and descriptive ordinal differences/ratios (not ratio of medians mislabeled) emitted separately. Full1024 twin span includes selected trace and is not directly comparable to trace-off accelerator span.

Compact twin: use three actual A2.1 sidecars via existing pair report paths, check firmware identity/terminal, original pool hash as attested by pair report, journal/trace/timing hashes from each report, strict frozen decoder, run-specific frequency, trace ordinal, report's raw service array and committed median. Pair reports themselves were not independently hash-pinned in the historical record; this is reopened report-linked evidence, not a new independent neural oracle or physical acceptance. Scaled twin: exact original independent report SHA, original scalar oracle identity, timing/reset raw hashes, frozen timing decoder CRC, per-frame clock, phase conservation and monotonic intervals, committed summary crosscheck. No changes to twin tools. Eight sessions (4 accelerator, 3 compact twin, 1 scaled twin); ten within-track descriptive comparisons. No pooling three repeated sessions as independent images. Owner must run on the existing originals and return new report. Until then all newly computed quantities are pending, including compact A ordinary1023 and scaled A all1024. Exact native utilization report joins remain for final tables.

## M08.7.2A — exclusive software wall-time candidate

Actual [baseline runtime](../kernel/m08_option_b_runtime.h) and [compact timed helper](../kernel/m08_option_b_timed.h)/[scaled timed helper](../kernel/m08_option_b_scaled_timed.h) remain unchanged. Separate [profile header](../kernel/m08_option_b_profile.h) derives nb_run with only timing wrappers around existing calls; projection test reverses precisely those replacements. No ownership proxy, no extra MMIO/SMC, no omitted status/guard check, no changed neural recurrence. Trace-off only through nbp_timed_frame, both admitted geometries, existing final LIVE before private result copy and guard after service end retained. Deadline starts after service begin as before. Source-only owner projection uses exact accepted owner Git blob identities; four local textual anchors only: include, frame extent, timed function, marker. No native package, DT activation, new firmware or board authorization.

| Exclusive wall-time bucket | Successful trace-off calls/image | Scope |
| --- | ---: | --- |
| Residual | 0 | Session reset/bookkeeping, comparisons, wrapper gaps, untimed-by-name operations |
| Deadline | 1 | Existing deadline callback |
| Encode | 25 | Existing PS pixel bitmap encoder |
| LIVE inclusive | 32 | Complete original nb_live including guards and secure callback; not pure IPI or SMC |
| Input writes | 700 | Existing 25×28 bitmap writes including local guards |
| Control writes | 3 | Frame/mode/ack, including guards |
| Poll mixed | 27 | Existing bounded wait loops, local status reads, possible PL progress and waits; not isolated PL execution |
| Read/check | 55 | Existing direct reads/expect comparisons including guards |
| Private commit | 1 | Existing result/traffic words written to private capture |

Counts derived from actual successful trace-off path, to be verified by portable C and actual owner integration before deployment. 32 LIVE/image × full96 exchanges = 3072 source-derived lifetime exchanges/image (excludes init/tail); not new measured PMU time. 844 instrumented spans/image, 1690 raw clock samples (including entry/end). Every span and residual partition uses same raw clock and no overlapping/nested additive spans. Clock rollback/invalid end, scope count mismatch, deadline or original numerical/lifetime failure invalidates capture and quarantines; never publish partial result. Extra clock reads can perturb actual deadlines and interleavings; no subtraction from service time or assumption of identical wall latency. Clock failures recorded until original guarded path completes or fails, then quarantine; no new operations outside original guard/order. Existing owner fail-closed whole-population publication remains, candidate not native admitted. Original 84B prefix unchanged in meaning; distinct 200B little-endian record with 9 u64 exclusive ns at offset84, 9 u32 scope counts at156, u64 sample count at192. 204800B full population. [Source projection and private reviewer](../scripts/m08_option_b_profile_source.py) validates size, per-frame numeric/traffic prefix against supplied accepted 84B capture, order, additive timing and exact count/samples; source-only review not physical provenance. CLI writes only a new external source directory, no workload or build/board command.

## Verification and limitations

[Projection/C tests](../tests/test_m08_option_b_profile.py) compile actual portable C with existing model callbacks and independent bitmap check (two geometries, eight sequential frames each, compare numeric and traffic, MMIO/LIVE counts and conservation; rollback, lost lifetime, wrong prediction and wrong index plus terminal no retry). [Owner/reviewer tests](../tests/test_m08_option_b_profile_source.py) reverse exact four-anchor transforms and check synthetic capture rejection. [Ordinal tests](../tests/test_m08_matched_ordinal_reconcile.py) exercise safe archive selection/digest/duplicate/path refusal, raw frame identity/trace/order/extent and descriptive statistics. No actual owner bytes available here, no local repository checkout in assistant environment; new C/Python tests not yet executed locally, exact new CI pending. Parent CI last checked 12/17 successful and 5 in progress (8 push/9 PR total), no failures observed; prior exact functional CI remains recorded separately. No simulated or native/physical attribution measurement claimed.

Next after actual focused and CI results: inspect existing raw reconciliation JSON; complete .1 or record exact refusal/missing source. Refine source attribution with bounded clock-read perturbation study (disabled vs enabled under identical model/RTL callbacks), then consider passive PL cycle/work counters and independently verified clock-domain conversion. Existing mixed poll time cannot isolate PL/DDR. No changes to 96 LIVE protocol, no native build until source/actual RTL review and exact new image gate; no physical launch until justified. All 18 guards and original failures retained, no TEST, no retraining, no warm rearm/allocation release, no merge.

## Owner-local PC verification (no board)

```bash
cd ~/Git/Thesis
git status --short
git fetch origin
git branch --show-current
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_profile*.py' -v
python3 -m unittest discover -s tests -p 'test_m08_matched_ordinal_reconcile.py' -v
BASE="$HOME/Thesis_Evidence"
OUT="$BASE/M08/m08_matched_ordinal_$(date -u +%Y%m%dT%H%M%SZ).json"
python3 scripts/m08_matched_ordinal_reconcile.py --base "$BASE" --out "$OUT"
sha256sum "$OUT"
```

Use existing .venv-p08 with dependencies and host cc; expected (not observed) four profile tests plus two reconciler tests OK, C marker `M08_OPTION_B_PROFILE_RUNTIME_PASS geometries=2 frames=16 negatives=8`; existing original evidence CLI marker `M08_7_1_EXISTING_ORDINAL_RECONCILIATION_PASS sessions=8 comparisons=10`. Stop on any mismatch; keep originals; provide refusal or new report, not a rerun. The source-only owner projection CLI is optional for inspection, not native staging. No board access.
