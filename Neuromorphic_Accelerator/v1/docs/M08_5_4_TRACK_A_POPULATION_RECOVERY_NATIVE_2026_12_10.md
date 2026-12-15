# M08.5.4 — scheduled recovery Linux accepted; new native package gate (2026-12-10)

Actual original `m08_application_track_a_population_recovery_linux_hPtcI5Pf/original_application_track_a_population_recovery_linux.tar.gz`, 6,891,821 B, SHA256 a8843710099056c983ef60996e5ca13f65ad0e55a145f9cf2e4ffffde60eb53a, owner revision 0a658051326ee4e2f9ff0288f957d46032bf1145. All 105 safe unique tar members, complete 81/81 file ledger (SHA 2a9d2fce7ed11122dccb09c29666de4c302b787f86fb94661c971bb94f0f680f). Status M08_APPLICATION_POPULATION_RECOVERY_LINUX_BUILD_ONLY_PASS; physical/board flags false. Twenty-one source files (two new recovery Git blobs be726720c7c07d83e8c2de7725959f86af5ae922 and 254785a8e0b45c080b193c84479cb53fc811128d checked against owner revision). Actual native kernel link and objcopy exit 0, no warnings in kernel build log; closed config unchanged. Only effective driver changes relative to prior population Linux: linux/sched.h and cond_resched after end timestamp serialization. Workload header/metadata, other effective files, initramfs, init.elf, disabled DT and BL33 unchanged. Exact original pool, 802816 B SHA 739006f0..., and all three other arrays directly extracted from both owner.o and linked vmlinux: input weights 100352 B SHA 95ef0800241a23c71609e520aca933413c6ed57a4a127f114d8e0170a04e0560; output weights 1280 B SHA 3644b9a5c001b479592efdbef6e4b772182fc89cd74038019e571b15fb3700be; neuron records 1344 B SHA 183d26f0252e1f9285ee2cec598cf24d6d5b120fc9c412abe4dfa98bba2f9a51.

Actual owner.o CALL26 relocations 0x2408 and 0x27e8 ktime_get_raw, 0x2878 __cond_resched. Independently decoded linked AArch64 BL instructions in app_probe: ffff800080229358 and ffff800080229738 to ktime_get_raw at ffff800080094bbc; ffff8000802297c8 to __cond_resched at ffff800080267b40. Thus correction compiled and linked; absence of RCU stalls still requires physical demonstration. Reconstructed ELF allocated file-backed sections independently, excluding .note/.note.gnu.build-id/.comment as in actual objcopy, exact Image 5500936 B SHA 1b3417e4e809f1e9e0cfbe16ce9accdc0b3373a9818381f7b5ac6fc74af8c7cf, padded 6160384 B SHA 2d0d2296670f167094b9bcae308b3f4d3a64f65a5fe4154e28d04ec8489bae44. vmlinux SHA 1153b543547e3962a0a9d2b2f96a165a3970396287ccd5e260ff2ee3d8d2825c. Same footprint and exact 3332 B initramfs, so retain previously corrected bound DT (SHA ace39c90...) and 2-byte transport pad, BL33, bit, PMU, FSBL. Only Image hash changes in binding; independently computed canonical digest 4b057c90f329ac1013c8f64a79fd0394cd5ffb3f178d6a3b8df77d7ba7b3e337. Expected six DDR staging bytes 6394500. No new physical evidence.

[Recovery native builder](../scripts/m08_application_track_a_population_recovery_native.py) admits exact new Linux and preserved failed archive/guard, validates exact scheduling overlay and linked call relocations, retains all hardware payloads, rebuilds only BL31 with new binding. Requires actual linked boot objects, identical 10584 instruction words and RW LOAD, derives prior loader with only title, Image and BL31 RX identities and 480s observation budget changed. The actual prior Tcl with Image hash and timeout substitutions (old BL31 fixture only) independently passed definitions-only syntax check. Same single release and UART-only tail; unchanged 262144 B UART cap, planned 840s host backstop. No physical launch. Functional revision 15676a9de82106d1a5006ceea728b5666bb30e6c, three focused tests. Actual native build required; no automatic retry of failed physical experiment.

## Owner verification — board off

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git log -1 --oneline
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_population_recovery_native.py' -v
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb
command -v aarch64-linux-gnu-gcc
command -v tclsh
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_population_recovery_native_XXXXXXXX")"
python3 scripts/m08_application_track_a_population_recovery_native.py --out "$OUT"
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_track_a_population_recovery_native.tar.gz"
cat "$OUT/receipt/result.json"
echo "$OUT"
```

Expected three focused tests OK and NPS1_TRACK_A_FULL1024_RECOVERY_NATIVE_PACKAGE_REVIEW_ONLY. Upload original even if failed; preserve workspace and all consumed guards. Next inspect new native package and bind distinct cold launcher with 480s observation and 840s host cap, requiring complete 1024 readouts and no RCU stalls for timing acceptance. No rerun of Linux, bitstream or old physical package. M08.5.4 remains active.
