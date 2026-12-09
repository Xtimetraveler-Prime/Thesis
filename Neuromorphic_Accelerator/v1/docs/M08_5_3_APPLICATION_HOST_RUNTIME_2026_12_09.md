# M08.5.3 — serialized Option A host runtime (source candidate)

Owner reported NPC1 targeted local replay PASS Dec 9, following prior
scheduler and bulk local passes. Raw owner logs not independently supplied.

## Runtime contract

New m08_application_host.py is the PS application algorithm, not a Linux
driver or firmware provider. Requires actual effective signed24 integer
matrices (784 -> H -> 10, H=1..1000) and actual per-neuron deployment
parameters. No implicit defaults. Admits only the exact full-decay profile
using the existing checked specialization, serializes fresh records. No
trained model selection, retraining or golden outputs. Dense host gather
retains true Option A boundary; previous hidden IDs come solely from
decoded, validated device result pages. Input encoder and first-argmax
readout match existing application contract. Fresh admission every frame,
monotonic 32-bit frame IDs, 25 injection ticks + drain.

Backend contract: freshly authorized exclusive session, bounded calls,
fixed reviewed CSR offsets and slot addresses, no other writer/issuer.
No ARM, lease mutation, reset, release or arbitrary address in runtime.
Before any frame, check NPC1 magic/version/geometry/window, fresh status,
zero token and counters. For each operation: check idle/previous token,
stage pages, publish_inputs (required platform cache sync + ordering),
recheck idle, stage frame, check staged bit, issue one launch, bounded poll,
require exact generation=1/frame/completed tick, acquire_results (required
platform sync), decode all pages, recheck stable token/status and expected
read/write/byte counter deltas (32-bit modulo hardware). Check fresh
admission, count/spike continuity and zero boundary-role results. No
recalculation of neuron outputs to generate routed spikes. Trace capture
optional; disabled trace is None, never fabricated voltage. One runtime
lock prevents concurrent invocations; backend must enforce actual exclusive
ownership across processes. Errors after IO starts poison the runtime and
notify backend quarantine once; no automatic STOP/MMIO retry/reset/free.
Uncertain failures retain physical allocation until independently safe
power-off. Bounded poll count alone is not a hardware timeout: backend
must bound each operation and enforce actual lifecycle. Invalid local
model/image input before IO does not itself issue a command.

## Test boundary

Test-only stdin/stdout RPC testbench derives HPM/DDR BFM from prior
verified test; actual HPM, secure authority, normal bridge, NAP1, resident
scheduler and AXI memory transfer execute. Python sends actual CSR reads
and writes, input pages and synchronization boundary requests. No HDL
weight or oracle computation. Test backend advances simulation while
polling, checks ordering and both observer cuts; memory is a simulated
array, not actual cache maintenance. Two Track A frames (nonzero then
blank) with trace and one synthetic Track B full-white frame without
trace, actual prior hidden spikes and independent frozen oracle after
every tick, exact transfer counters. Fault-injected software backend
separately tests terminal failures; never substitutes for positive RTL.
No original pinned checkpoint/pixels used. No performance inference.

Expected four tests, actual CI results to be recorded.
From v1:
```bash
export PYTHONDONTWRITEBYTECODE=1
command -v iverilog && command -v vvp
python3 -m unittest discover -s tests -p 'test_m08_application_host.py' -v
```
Next bind reviewed application-specific provider and actual native host
execution path; assess C/kernel implementation or bounded integration
of this algorithm with existing provider rather than unprivileged raw
MMIO. No new native/physical run, no Test4 replay or inherited authority.
