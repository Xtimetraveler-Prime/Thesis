# M08.5.3 — distinct NPS1 application provider and secure identity

Owner reports previous host-runtime targeted local PASS on Dec 9.
Previous host functional revision 37b04403b25adece57f5348574ff78b2aed33a1f
and docs dc18b77ff13b5e100c541c534b244f4993ead14f both 18/18 CI PASS.
No independent raw owner log or original trained model supplied.

## Why a separate secure endpoint

The previous NPC1 source wrapper reused Test4's secure ARM word 1 and
status interface. A Test4-specific provider must not accidentally authorize
the application. New m08_application_secure_authority derives the retained
AXI semantics from the unchanged signed16 endpoint but accepts only ARM
0x4e504101. Legacy ARM 1 is DECERR with no side effect. Secure revoke 2
remains a denial/safety action; the application provider exports no revoke
or release. Startup qualifier and diagnostic/status encoding retained.
Seven immutable lane-zero secure reads, filtered by exact secure master,
PROT and AXI shape, available before ARM:

| Absolute address | Value |
| --- | --- |
| 0xa4001020 | 0x3153504e NPS1 |
| 0xa4001030 | 0x00010000 version |
| 0xa4001040 | hidden[31:16], lanes[15:8], trace[0] |
| 0xa4001050 | Exact NAP1 window bytes |
| 0xa4001060 | Static DMA base low |
| 0xa4001070 | Static DMA base high |
| 0xa4001080 | 0x00010100 NAP1 v1 / full-decay |

This descriptor is not cryptographic image attestation. Trusted boot must
verify actual native image, firmware, DT, owner and package identity
independently. Default-disabled top remains unchanged in that respect.
Existing HPM and Python host co-simulation testbenches now test legacy ARM
denial, descriptor content, unauthorized read and write denial, and new
ARM before running all previous application parity/fault cases.

## Proposed protected allocation and portable provider

HP0 XMPU3 uses 1 MiB granularity. Choose a new, whole-granule dedicated
no-map reservation at 0x7fe00000..0x7fefffff (exclusive end 0x7ff00000).
This is a design candidate, NOT a physical reservation or authority.
Do not reuse the historical Test4 64KiB pool. A native DT and Linux
owner must actually reserve and retain the whole granule, establish
exclusive access and verify actual coherent allocation and translated
bus address. NAP1 uses only the exact prefix (e.g. Track A 8 lanes 4608B;
Track B 16 lanes 65536B). No caller can select a base or expand the
window. Other masters and DP access, physical route and memory overlap
must be audited before native authorization. Existing locked HP0
policy checks are reused as continuity predicates, not lifecycle proof.

m08_application_provider.h is real portable C, unregistered candidate
SMC FID 0xc2002001; only CLAIM/LIVE/ARM. Private expected binding is copied
from the reviewed generated package configuration (32-byte manifest
digest, exact geometry, window, base, reservation). Nonzero digest alone
is NOT evidence: trusted platform acquire/live hooks must compare actual
reviewed boot/package/route/owner identity, cold state and permanent
lifecycle acquisition. Owner hook must independently check the actual
whole-granule allocation and exclusive singleton, not trust the caller's
ARM base/bytes. Platform hooks are mandatory, not implemented by this
increment. Every probe is bracketed by lifetime checks; PS/HP0 register
and lock/fault checks precede any PL access. Read errors, barrier errors,
descriptor mismatch, stale/uncertain state terminally retain resources.

ARM is attempted once only, after actual owner evidence, exact whole
allocation and healthy descriptor. Unlike Test4 the application consumes
generation automatically after initial ACK: 0x4b and 0x43 are bounded
transients; require 0x53 before first normal command. LIVE subsequently
accepts 0x53 or 0x73 with monotonic publication. No retry, release, reset
or rearm. No MMIO access after terminal state; not a proof of physical
drain. Counted poll bound requires platform accesses themselves bounded
and supervised. No changes to old firmware service, PMU, kernel,
original acceptance evidence or frozen twin. Native adapter, real C
host backend and actual integration still outstanding.

## Verification

Actual host-compiled C tests with injected platform/owner witnesses,
not real secure firmware. Exercise both workload sizes, three geometries,
descriptor/route/protection failures, missing owner, exact extent,
uncertain acquisition/ARM, wrong service/caller, terminal no retry and
publication monotonicity. Actual real Icarus HPM and host suites exercise
new descriptor and ARM word in composition with prior unchanged bulk
and scheduler. CI results below. No board or native build.

Local from v1:
```bash
export PYTHONDONTWRITEBYTECODE=1
command -v cc && command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_application_provider.py' -v
python3 -m unittest discover -s tests -p 'test_m08_application_hpm_control.py' -v
python3 -m unittest discover -s tests -p 'test_m08_application_host.py' -v
```
Repeat HPM and host only because their secure endpoint changed. Next:
implement actual reviewed platform binding (TF-A dispatch, boot identity,
PMU lifetime, dedicated DT and static kernel owner/backend), and native C
host execution parity before selecting a native geometry. No Test4 replay.

## Observed verification

Functional revision `02f6a11c5fa19e2fda15a0ed63ecfc12de95006e`: [push real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48468302426/job/148885844288), [PR real RTL job](https://github.com/Xtimetraveler-Prime/Thesis/actions/runs/48468312391/job/148885877628). Both actual logs inspected; 927 tests each (926 pass, one inherited cross-toolchain skip). 17/18 workflows completed successfully; 1 not yet confirmed successful. New provider two tests, changed HPM three tests and host four tests all passed in both jobs. No new skips.

```text
M08_APPLICATION_PROVIDER_PASS layouts=3 negatives=55
M08_APPLICATION_PROVIDER_ISOLATION_PASS
M08_APPLICATION_HPM_DISABLED_PASS
M08_APPLICATION_HPM_NEGATIVE_PASS cases=15
M08_APPLICATION_HOST_TERMINAL_PASS cases=17
```

Both HPM and host also emit Track A (2 frames, 52 ticks, 2184 updates, 251392 AXI bytes) and Track B (1 frame, 26 ticks, 26260 updates, 1359360 AXI bytes) parity markers. Host routed_hidden=800/25000. The changed tests exercise actual NPS1 descriptor and new ARM, old ARM rejection, unauthorized descriptor read/write denial. C provider callbacks are fixtures; no real trusted platform, registered service, native build, physical allocation or trained input result established. Owner-local new replay pending.
