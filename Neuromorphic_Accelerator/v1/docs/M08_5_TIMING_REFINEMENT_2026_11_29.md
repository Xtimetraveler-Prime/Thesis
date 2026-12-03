# M08.5 — native timing audit and separate timing-refined candidate (2026-11-29)

Owner original enabled route `m08_m085_retained_route_20261129T202427Z_zCFPnhMn` (input native source `d0dee8923f8857c949ec668627da7e96e45e0042`). Uploaded archive: independently verified 25 of 35 original SHA ledger entries; omitted 10 original files include DCPs and logs, not independently checked. 22,064/22,064 routable nets, zero route errors. 100MHz WNS -0.884ns, TNS -2165.348ns, 3969 setup failing endpoints of 30727; WHS +0.055ns, zero failing hold. Critical path slot_q[2] to expected_save_reg[1493]/CE, 34 logic levels, 10.755ns data path (4.594 logic, 6.161 route), final enable fanout 2048. LUTLP-1 critical warning 26-LUT combinational cycle between CSR admit_work, lease fence, dispatch/bank idle. TIMING-23 confirms cycle; TIMING-18 (1000 missing I/O delays) expected OOC boundary limitation; RTSTAT-10 no routable loads warning. Original enabled routed utilization 14964 LUTs incl 80 LUTRAM, 15551 FFs, zero BRAM/URAM/DSP; bridge 12193 LUTs /13025 FFs inclusive; LIF 1569 LUTs/1556 FFs. Quarantined previous image DRC and methodology zero checks, 9123/9123 fully routed nets, zero routing errors; no physical release. No original sources/receipts modified.

## Changes
Separate timing managed top, neural shell, bridge and private page candidate retain same source ABI v1.2 and original LIF/bank/retained engine. Register CSR idle observations to break combinational feedback. One initial grant only; immediate orphan B/R and source fault veto still live; post-grant ACK permanently blocked. Current trust, work embargo and guard rechecks remain, not delayed. Stage page metadata/address/window before ADMIT validation; reject changes and invalid slot/tick/directory/window before any bank/AXI operation. Remove redundant expected_save 2048-bit copy; complete SAVE snapshot immutable until verified. No clear of payload on admission/reset; complete LOAD capture or 64 successful SAVE word reads precede use; no data exposed as valid on fault. Private read payload holds until next request, completion pulse still required to enter compare; compare all 64 words sequentially, including last, before clearing dirty bank. Adds one admission cycle and 64 verify cycles per SAVE; no numerical/event or AXI bytes change. Preserve STOP/reset/revoke quarantine; no fake seal. Test new full 75-command /512-oracle, all prior eight interruption/default scenarios and corrupted readback. Original native build/receipt reviewers still use original source files.

## Native next step
Fresh enabled OOC synth/place/route only, no bitstream, same part and 10ns clock; no timing exceptions/loop waiver. Compare internal WNS/WHS, total setup failure, DRC/methodology loop absence, resources, route completeness. No external boundary timing claim. New source tests do not substitute for native results. Run from owner PC:
```bash
cd ~/Git/Thesis
git fetch origin
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
git rev-parse HEAD
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests -p 'test_m08_m085_timing*.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -m unittest discover -s tests -v
source /home/dna/Vivado/2025.2/Vivado/settings64.sh
bash scripts/run_m08_m085_timing_ooc_pc.sh
```
Return reviewer JSON and original report archive (exclude DCPs). No rerun of earlier accepted designs. Negative slack/loop remains blocker even if receipt consistent. Physical memory ownership, independent PS completion and retained reset still blocked; no board writes or programming.
