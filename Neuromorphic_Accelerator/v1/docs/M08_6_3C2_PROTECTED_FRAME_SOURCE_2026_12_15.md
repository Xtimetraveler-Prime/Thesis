# M08.6.3C.2 — protected HPM source integration

2026-12-15 | parent `7a1a4cccebecc46d787df7f758be931fcad725b8`. M08.6.3B.2/C.1 owner frozen replay PASS, exact [CI M08 job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/49604577998/job/152756848620) unit/paired/AXI frame markers, 1325/1328 M08 and 2211/2214 full, three skips each; 17/17 workflows. Owner summary only, no independent raw JSON inspection.

| Track/frame | Logical beats | Burst/AXI transactions | Serial cycles | Abstract burst cycles | AXI cycles |
|---|---:|---:|---:|---:|---:|
| A trace on |2625|1413|38216|35739|38127|
| A trace off |2625|1413|38168|35723|38066|
| A empty |0|0|21376|21376|21376|
| B trace on |77845|6559|839016|405678|473376|
| B trace off |77845|6559|838207|404863|472531|
| B empty |0|0|48191|48191|48191|

Select bounded burst AXI candidate for both tracks (B 91.57% fewer transactions, 1.774x modeled trace-off cycles; A 46.17%, 1.003x). No DDR latency or physical speedup claim. Retain cache/serial baselines. Defer further optional tuning and sparse-update skipping; no claim of skipped LIF updates.

## Source integration and isolation

The existing NPS1/NPC1 provider/CSR, fixed-16-beat observer and Option A native artifacts cannot be transparently reused. New [NBO1 secure authority](../rtl/m08/m08_option_b_secure_authority.v) derives from existing secure authority, keeps startup qualification, exact master/shape, one-shot ARM/revoke, zero-cut/retained-generation and fail-closed semantics, but changes magic to 0x314f424e, profile 0x00020100, ARM word 0x4e424f01. Old NPS1 provider must refuse; no alias, no deployed firmware changes. New [NBC1 normal CSR](../rtl/m08/m08_option_b_frame_control.v) behind unchanged [reviewed normal bridge](../rtl/m08/m08_m085_normal_control_bridge.v), new [read-only variable observer](../rtl/m08/m08_option_b_read_observer.v) at both cuts, [HPM composition](../rtl/m08/m08_option_b_hpm_control.v) binds engine permit to actual secure RTL authority and generation1, fixed whole-reservation descriptor base0x7fe00000 size1MiB, default disabled. Source-only; synthetic secure/normal AXUSER in bench is not platform evidence. No write AXI traffic, only bounded immutable weight payload reads. Observer validates row/page/ID/count/LAST, holds stalled witnesses, rejects writes, sticky faults and poison; zero-cut not physical release. No new normal command can ARM or reset. On loss, retain offered/accepted reads; faults invalidate frame. Existing fixed-beat monitor not modified. Existing kernel/EL3/PMU runtime still not wired to this new ABI; distinct package/provider and actual HP0 route require review.

## Functional first transport (candidate)

For first native integration choose HPM MMIO rather than add another DDR writer/reader to the trusted boundary. No claim of high throughput. 25×28 aligned words (2800B) stage only externally encoded input; no hidden spikes or expected result. Frame header then 700 data writes, no host tick commands. Trace reads 64 words per group and metadata, provisional until final result and owner lifetime checks. Trace disabled consumes internally. Result counts/argmax/dropped bitmap via CSR, explicit retirement; no DDR trace capacity reuse. No entire-frame DMA or optimized bulk transport claimed; MMIO cost must be included in full service, separate PL interval. Normal offsets: 000 magic,004 version,008 geometry,00c reservation,010 status (bit0 header-ready,1 result,2 fault,3 stop,4 trace,5 row-ready),014 generation,018 result frame,01c tick25,020 stage increasing frame ID,024 start trace0/1,028 STOP,030 sequential data,034 trace metadata {mask16,dest10,layer1,tick5},040 AR count,044 writes=0,048 read bytes,050..074 counts,078 prediction,07c retire matching frame,080 next trace word,100..17c dropped bitmap. Every word padded zero per canonical bitmap row; no access beyond this set. Trace cursor advances on accepted read response. Normal requests/trace/results denied on fault/authority loss; already offered responses retained by bridge.

[Actual full HPM bench](../rtl/m08/tb_m08_option_b_hpm_control.sv) reuses real secure/normal protocol tasks, synthetic memory and master identities, directed signed8 weights33/9 and one external spike, independently expected counts and trace. Default deny, old ARM refusal, pre-arm normal refusal, all trace records Track A, trace-off Track B, partial input/padding fault and operational loss with offered AR. Both cut observations see same simulated bus, not independent physical interconnect. [Test](../tests/test_m08_option_b_protected_frame.py) pending; no actual native, no hardware. Sources: existing secure authority/normal bridge/retained observer/AXI read design and architecture contract; no external code, no new literature beyond existing AXI specification. Preserve frozen twin, TEST sealed, all96 exchanges and thirteen guards.

## Owner verification

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-phase3-lifetime
git log -1 --oneline
source ~/Git/Thesis/.venv-p08/bin/activate
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_option_b_protected_frame.py' -v
```

Expected one method OK (three real RTL configurations), markers M08_OPTION_B_HPM_DEFAULT_DENY_PASS, M08_OPTION_B_PROTECTED_FRAME_PASS hidden=32 trace=1 records=1092 cases=3, hidden=1000 trace=0 records=0 cases=3. No regeneration, native or board. Next: C portable host NBC1 runtime and exact image package, new provider/PMU binding preserving every existing lifetime predicate, native route/constraints and boot/package audit. Physical release remains blocked.

## Parallel source preparation

See [C.3 host/provider](M08_6_3C3_HOST_PROVIDER_SOURCE_2026_12_15.md) for combined verification and portable runtime/health checks. Neither gate is yet accepted.
