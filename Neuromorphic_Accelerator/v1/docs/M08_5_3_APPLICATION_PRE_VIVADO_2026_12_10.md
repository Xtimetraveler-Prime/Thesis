# M08.5.3 — native host and pre-Vivado platform source candidate

Owner reports all NPS1/provider/HPM/Python host local tests passed on Dec 10.
Previous functional 02f6a11c5fa19e2fda15a0ed63ecfc12de95006e and docs
07817678262ee402d957441a94fe0f2ee991507d both 18/18 CI PASS.
Owner requested consolidate work up to (not including) Vivado integration.

## Native C host execution

kernel/m08_application_native.h is portable C11 and kernel-compatible,
used unchanged by the actual static owner. Same Option A algorithm as
the independently verified Python reference: 784 byte quota/phase encoding,
signed64 exact accumulation of signed24 weights, fresh records, 25 injection
ticks plus one drain, actual returned hidden spikes drive the following
readout tick. Every input page and completed result header/length/padding,
token, counts, boundary and counter is checked. No future or golden spikes,
no arithmetic output generation on PS. Trace optional, first argmax.
One serial session, bounded polls plus absolute deadline callback,
terminal quarantine without hardware IO/reset/retry/free. Workspace is
static in kernel, not stack allocated. Results/capture private until
entire frame succeeds; complete population publication separately gated.

## Static owner and application firmware

Dedicated built-in kernel/m08_application_static_owner.c uses exact
device/board/DT/CSR/pool checks, single consumer, no-map full 1 MiB region,
actual coherent allocation and bus address, fixed 32-bit DMA mask and
private SMC ABI. No user command or generic MMIO/mmap, no module/unbind,
no release even after failure, no rearm. Coherent DMA API ordering uses
dma_wmb/dma_rmb, secure lifetime check at command and ownership boundaries,
local state/deadline during polling; no claim that an asynchronous failure
is atomic with these checks. Actual allocation and mapping still require
native verification. Tail sentinel checked after whole workload, not global
drain evidence. Immutable population size 1..1024, trace <=16 frames in
generator. Capture is a private read-only binary: per frame 17 LE32
words (frame, prediction, ten counts, commands, reads, writes, bytes,
trace), followed when trace enabled by 26*(H+10) rows of three LE32
words count/spike/signed voltage. PID1 reads only that capture and emits
hex over UART, no shell or device commands. Dedicated disabled offline
DT overlay, whole 0x7fe00000..0x7fefffff, not old Test4 allocation.

Distinct TF-A custom service, exact FID 0xc2002001 (old vendor dispatch
only handles 0xc2002000, patched switch required). Fixed NS payload SHA256
measurements before NS entry: loaded Image, DTB, initrd, BL33 bytes at
0x02000000, 0x06000000, 0x06200000, 0x08000000 with bounded nonoverlapping
file extents; exact runtime extent/map/cache/loader checks still mandatory.
Generated package binding does NOT self-hash BL31 or attest actual PL
configuration. Outer native evidence gate must bind bitstream, FSBL,
PMU, BL31, loader and all other actual bytes. The controlled supervised
JTAG loader and immutable measured static kernel are TCB, not secure boot.
EL3 cannot independently read Linux allocator internals: actual allocation
checks run in trusted kernel; EL3 private owner witness accepts only that
measured kernel's one-shot ARM report after CLAIM. This is not hardware
authentication of a process, protection against malicious kernel or
independent EL3 measurement of a DMA object. No arbitrary normal caller
address, owner release or runtime firmware update.

Reuse existing PMU private SEAL/LIVE transport with full unmasked response,
fixed boot handoff and closed PM/PSCI dispatch. Physical continuity is
not globally atomic. Startup qualifier runs only after actual boot hashes.
Critical correction: prior portable NPS1 provider expected old XMPU address
word 0x7fe, whereas accepted Test4 used UG1087 ADDR[27:8] = PA[39:20]
word 0x7fe00. Correct NPS1 provider to >>12 field encoding and test legacy
word denial; stage accepted corrected XMPU header, not old one. Original
Test4 files and accepted evidence unchanged.

## Native source staging / original input boundary

scripts/m08_application_prepare_inputs.py track-a requires exact original
frozen checkpoint, effective integer weights and matched 1024 TRAIN-derived
pixel pool. Generates selected contiguous interval header, no golden outputs,
no retrain or TEST access. Default one image, 8 lanes (candidate only).
Track B native input admission not yet implemented; C/RTL supports geometry.
The package subcommand hashes actual loaded payload files and outer artifact
bytes and emits deterministic expected config header and manifest. Neither
command grants authority. scripts/m08_application_stage_native.py creates
fresh isolated source overlays against exact pinned clean vendor checkouts
(Linux 31626ef..., TF-A 894ecd...), copies corrected XMPU, actual new
owner/runtime/service, existing restricted boot and PMU helper, explicit
new FID switch, expanded mapping table capacities, static config, disabled
DT and output-only PID1. It does not edit vendor checkout or build/release.
Final native review must regenerate and verify headers against exact
original artifacts; receipt alone is not a signature or authorization.
No actual original model/pixels available to this agent, no synthetic
physical input substitution. No native Linux, TF-A, Vivado or board run.

## Verification / remaining boundary

Actual compiled C runtime tested via existing live HPM RTL RPC, independent
frozen oracle and byte-for-byte NAP1 input pages. Fault injection against
actual C state machine; boot SHA256 against hashlib; generated package
binding and actual dtc compilation of disabled overlay; source integration
checks. Initial 9467271 RTL push and PR workflows passed; inspected push log 149265839237 reports 934 tests (933 pass, one inherited skip). Later b1c49ac push RTL job 149270562089 reports 936 tests (935 pass, one inherited skip), including the new merged-DT and dispatch checks. C live RTL: 3 frames/78 ticks/28,444 updates, 18 terminal faults, 56 provider negatives, 13 boot hash vectors/6 mutations. Initial four broad M07/M08 workflow failures were missing dtc; dependencies corrected in b1c49ac and 7f89902. Intermediate M06 job failed with exit 100 after passing tests. Final 7f89902 CI pending at checkpoint. The platform source and actual vendor
source transformations are not native build evidence. Need real pinned
Linux/TF-A build/link/map validation, exact complete merged DT and memory
overlap audit, original trained input preparation, new Vivado block design
and route/clock/master/HP0 observer/DRC/timing review, and final new
package/one-shot physical gate. No old Test4 replay. User requested stop
before Vivado. No generic physical authorization or M08.5.3 closure.

## Offline native Linux build

`m08_application_build_linux.py` clones the pinned local vendor source from the accepted archive workspace, checks exact accepted console config and source blobs, builds Image/static owner/PID1/BL33, replays objcopy, validates the disabled merged DT and memory ranges, archives receipt with checksums even on failure. Native build has NOT been run here. Final board DT, console/clock/route and TF-A payload binding depend on Vivado results. No live DT overlay or board access. Owner-local commands in current handoff.
