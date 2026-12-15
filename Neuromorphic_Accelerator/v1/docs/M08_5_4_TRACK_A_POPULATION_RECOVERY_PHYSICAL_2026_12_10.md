# M08.5.4 — scheduled full1024 recovery package accepted; physical gate

> **Historical, consumed experiment.** The scheduled recovery run has now been [independently accepted](M08_5_4_TRACK_A_FULL1024_PHYSICAL_ACCEPTANCE_2026_12_10.md). Preserve the successful attempt guard and all earlier evidence; the commands below are provenance only, not a new launch procedure.

Actual owner original `m08_application_track_a_population_recovery_native_EhuKoLVm/original_application_track_a_population_recovery_native.tar.gz`, 93,027,862 bytes SHA256 `11a540e784def3ee5b63a5b457a8d8109455bbf590aeab4bf4edb1b06140bf25`, revision `349e9c1c8add0f03953946c136b802d0dc9923cc`. Independently reviewed 205 unique safe regular file/directory tar members, 173/173 exact ledger entries (ledger SHA 0fb6a9bdbd3d18971c4749a8dc8573678210eb99c3a4c696a96b001d2658c077). Nested prior native, recovery Linux and consumed timeout originals byte-identical to separately uploaded originals, ledgers 167/167, 81/81, 123/123 respectively. 93 first-party source inputs: 87 identical to previous native, four previously verified physical and recovery Linux sources, two new native runner/test Git blob IDs c53bd32e49057be9d0ec988c7ace9fa9d0fd3f21 and 6591db27e08c9a7732fb4b5268efe28b5553e5b6 independently compared at owner revision. Vendor bytes unchanged; only generated binding header changes in effective TF-A. Actual compile/link/bin exit 0; status NPS1_TRACK_A_FULL1024_RECOVERY_NATIVE_PACKAGE_REVIEW_ONLY; physical authority flags false.

Actual BL31 ELF 655240 B SHA c7a5047431f8f6c1da826471f4fa43069db4a18202ce8559e5fcef348a3a5756, entry 0x1000. Independent ELF PT_LOAD extraction and zero fill matches both actual staged segments exactly: RX 0x1000+57344 SHA 2e2e13279ac8de8c48b7f52c795554abf0ac99dc75de2f2a1230e6d770301aca; RW 0xf000+126976 SHA d261b31f44669fb061fe735dd97197c6af9155875a0911601671ebc4cb82098c, identical to prior. All 10584 instruction words match both ELF and prior disassembly. 68 changed RX bytes, 64 in binding/boot measurement objects and four in timestamp region. Actual 192B app_boot at 0xc230 and 64B app_binding at 0xc320 match canonical independently calculated binding SHA 4b057c90f329ac1013c8f64a79fd0394cd5ffb3f178d6a3b8df77d7ba7b3e337. Exact workload/header identity, corrected padded Image identical to accepted recovery Linux. All eight transport payloads hash/length checked, only Image and BL31 RX differ. Bit, PMU, FSBL, RW, BL33, DT and initrd unchanged. Six DDR staging ranges 6394500 bytes. Manifest SHA 712868f0e4e760e4436d816495720bb74829df2fd3c9b118aee6329014a82217, inventory SHA 355fb909d68a666a39cd6e4c48d1af79a4083233b86c75308fa9ad4e657a58b0. Actual loader SHA 8f353c7cadc4c09477f700c912ecfbec5995768a6df6f3691ef826d664258b4b. Independently diffed against prior actual loader: only title, two payload hash rows and 300000->480000 ms deadline. Exact definitions-only Tcl independently rerun exit 0, sole expected marker, stderr empty. Native XSDB terminal smoke exact 104B prior smoke, no connect. ACCEPTED offline, no new physical inference.

[Dedicated launcher](../scripts/m08_application_track_a_population_recovery_physical.py) pins exact reviewed package, rechecks sources, binding, retained payloads and loader derivation. Board-off verification checks prior consumed guard against nested failed original, syntax and package identity, no UART/XSDB. Preserve all earlier guards, separate fsynced one-use guard after verified exclusive UART quiet check. Uses existing boot/serial capture workflow, 480s observation, 840s host backstop and unchanged UART cap. Reuses strict previous capture, clocksource and updated-DT readback checks. Records complete numerical review independently of scheduling warnings, rejects timing acceptance if RCU stall/starvation or lockup warnings present. Power off on host completion/failure before offline review. Functional revision 3814ac18cadff611f1e6fafc7cd57371655a1312, eight focused tests. Actual new launcher full positive owner-local path remains required before board run. No physical operation by assistant.


## Actual prelaunch refusal and bounded two-NUL correction

Owner original `original_application_track_a_population_recovery_physical.tar.gz`, 96,124,231 B SHA256 `ca7375c26440fb0e42756f477546185f8ad8a3a3fbe876a063a81734f07f8bc0`, owner revision `f484f6e8df10bd2fb5d2b7c42d21b2963643ff3f`. Independently inspected 131 unique safe tar entries and all 119/119 ledger entries (ledger SHA 99907f8514c5d604632aa88fb8ab81caa539f3918848e7950e4f22c27a911f0c). Nested recovery native pack SHA 11a540e7... exact; all 93 common archived inputs and eight verified-bundle payloads match the nested native pack byte-for-byte; actual loader identical, syntax PASS. The two additional archived launcher/test Git blobs match the owner revision (c0330d6b87dbeedbeb6134e7eb395f05a9b0cb4a, 2df40245f116ae6449fa2e9117fe8153ed72965b). Original consumed full1024 timeout guard SHA 15520d40... remains exactly preserved in the receipt. Actual host exclusive /dev/ttyUSB1, capture PID 501718, error "Unexpected prelaunch UART data; no XSDB launch", prelaunch_uart.bin exactly 00 00 (2 B), uart.log and xsdb.log empty, xsdb_started=false, xsdb_exit_code=null, no DDR/staging evidence, no new attempt.json, application attempt_reserved=false. Previous helper exited initial quiet observation on >1 byte, so capture does not prove subsequent silence or electrical origin. No boot-mode reads, target writes, inference, or evidence of J20 state. Preserve this original in its existing session directory; not a consumed scheduled recovery attempt.

Functional correction `950708d087b853883f5a37961aec0ef675446975`: recovery launcher only, no change to pinned common/native code or package. New bounded capture accepts only 0–2 NUL bytes in the first complete 2s window, requires full second 2s of silence, preserves all captured bytes in separate prelaunch file; third NUL, any non-NUL, any second-window activity or UART disconnect refuses before reservation/XSDB. Chosen upper bound based on the observed two-byte transient, not a claim that it was harmless or a proof of board boot mode. Existing exclusive lock, JTAG mode verification, prior consumed guard, new package-specific atomic reservation, single release, 480s observation/840s host caps and numerical/timing gates unchanged. New receipt field prelaunch_initial_nul_bytes accurately records initial count. Two focused methods added (ten total); full CI not yet observed at implementation. No new native build, no new recovery guard, no bypass/deletion of guards. Reuse exact accepted recovery package for a fresh explicitly approved cold attempt only after local tests and verify-only succeed; if any guard already exists, stop and preserve it. Do not repeat automatically.

## Owner commands

Board off for tests and offline verification. Check J20/JTAG while unpowered; close competing UART/debug sessions. Stop on any failed verification.

```bash
cd ~/Git/Thesis
git status --short
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_application_track_a_population_recovery_physical.py' -v
python3 scripts/m08_application_track_a_population_recovery_physical.py --verify-only
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
command -v xsdb
ls -l /dev/ttyUSB1
```

Expected ten focused tests OK and NPS1_TRACK_A_FULL1024_RECOVERY_EXACT_PACKAGE_OFFLINE_PASS. Preserve the previous failed archive in its original session directory (do not overwrite it). Cold power on, confirm working cooling, stay present, execute once in a fresh session:

```bash
BASE="$HOME/Thesis_Evidence/M08"
OUT="$(mktemp -d "$BASE/m08_application_track_a_population_recovery_physical_XXXXXXXX")"
python3 scripts/m08_application_track_a_population_recovery_physical.py --run-recovery-full1024 --approve-cold-nps1 --out "$OUT" --uart /dev/ttyUSB1
```

Power off promptly at host completion/failure, immediately if cooling fails. Do not retry automatically. Expected NPS1_TRACK_A_FULL1024_RECOVERY_NUMERIC_TIMING_REVIEW_COMPLETE_INDEPENDENT_ACCEPTANCE_REQUIRED. Collect and upload original even on failure, or terminal refusal if no archive:

```bash
(cd "$OUT/receipt" && sha256sum -c SHA256SUMS)
sha256sum "$OUT/original_application_track_a_population_recovery_physical.tar.gz"
cat "$OUT/receipt/application_session_result.json"
echo "$OUT"
```

Next independently review actual complete 1024 records, 10240 counts, reported traffic, clock and scheduling warnings; preserve timing scope (trace-enabled PL, compact readout). No repeat consumed experiments, no speedup claim without matched twin scope, no merge/retrain/TEST. M08.5.4 active.
