# M08.5 — native direct topology and FSBL accepted; explicit PMU application

Owner original_native_boot_review.tar.gz: 3746857 bytes SHA256 e1f95a5e837e210a02f0602b52131e363ffb8d6761810d2207e2d14767336070. Safe unique member paths, 600/600 SHA256 entries, 24/24 committed inputs match 153e91694b6c2fcec59a96b6bc62c8073a40c202, no extra files. Prior head exact CI18/18. Owner receipt INCOMPLETE only at "no exact pinned PMU source"; native_bd=true, Vitis exited 0. The old vitis_baseline=true criterion was too broad and included QEMU resources; explicitly correct the record below.

## Accepted native evidence (fixed deny, no deployment)

- Vivado 2025.2 validation_rc=0, exact clock 99999001, actual direct two-pin HPM0/HP0 links, HPM 128/40/16 ID/16 USER, HP 128/49/6 ID/1 USER. Control supports 256-beat denied bursts, engine 16 beats; no interconnect converter. Clock associated_busif S_AXI:M_AXI and associated_reset retention_resetn. Operational_ok type undef, independent reset observer. XSA 1056322 bytes SHA256 3a89e0a490042b7413d7628b6aa681c94050416c7c208b3524af105bb5ae49bd, no programming artifact. XSA plus actual generated SDT includes psu_pmu_0 (pmu-microblaze). Native fixed-deny topology/XSA accepted; no inference, physical ARM or timing closure. Vivado generated messages that PS interface reset port not found/default connection, no actual hardware reset proof.
- Vitis 2025.2 A53 standalone BSP and FSBL build successful, native build log compiles 27 FSBL steps; FSBL 418376-byte AArch64 ELF SHA256 b89d227b8d5b3610b95d31e87c10421fd5c0080e9d21d7b4b031eedf659f363f, export and build identical. text75960 data3520 bss83464. One macro redefinition warning from generated psu_init and serial LTO note; build0. FSBL accepted BUILD ONLY, not approved boot image.
- No generated PMU application or pm_core.c. Four pmufw.elf copies exclusively under qemu/ directories, all identical SHA256 e80c0387ce24d1586b61f734c83dbafd3ea46c73851f37db3e5d3bedafd64872, 149700 bytes EM_MICROBLAZE. Bundled simulation artifact is not native build evidence even though correct machine. New PMU-specific runner is required; don't rerun accepted XSA/FSBL.
- Actual generated PM object pm_cfg_obj.c SHA256 9c5da4c0d63217b4c69ff6797d178deec701988a9420e95db91a5a923c19067f: APU IPI mask1, RPU0 0x100, RPU1 0x200; zero base and overlay reload permissions after initial object, but master suspend/wake and shutdown permissions remain broad. GPO MIO35 map. The patched PMU dispatcher still needs real initial trusted boot input, internal PMU paths and protection audit; do not infer global lock from reload permissions.
- Generated psu_ps_pl_reset_config_data now writes GPIO bank5 bit31, high/low/high with mask_delay(1). This is generated initialization, not live readback. Boot programming order and PS reset observer must be checked; don't equate startup POR with cold recovery or PS reset high with authorization. psu_protection_lock_data contains comments and return1 only, no lock writes. FPD/DDR protection and actual AFI/MMIO paths still unresolved. Keep master filters disabled.

## Implemented follow-up

New scripts/m08_m085_pmu_review.py and m08_m085_vitis_pmu_app.py. AMD's exact 2025.2 Vitis-Tutorials Embedded_Software/Feature_Tutorials/04-vitis_scripting_flows/README.md blob f9e1a4eb74949e862b9f3ef41fd0b25482f3442d confirms no_boot_bsp=True, get_templates(type="EMBD_APP"), zynqmp_pmufw, create_app_component with platform/domain/template, list_domains. Pinned embeddedsw 145cea8fcf98268c8b163f732c181f008e887e53 data/zynqmp_pmufw.yaml title ZynqMP PMU Firmware, processor psu_pmu, standalone, dependencies xiltimer/xilfpga/xilsecure/xilskey; actual PMU template CMakeLists builds zynqmp_pmufw.elf. Build new PMU-only standalone domain from exact accepted XSA (verify SHA256), no auto boot BSP, explicit app, require native log compile pm_core and link, unique compile_commands.json mapping into app, ELF32 EM_MICROBLAZE executable inside same build, no qemu or export-only substitute. Save original source/baseline ELF/full original app source snapshots before edits; exact pinned pm_core Git blob 381e9f9e199e1f95f1eb908d64679a93cd950dde only. Use previous exact CMake mapping helper for patch rebuild, require changed ELF, source bytes, native log; preserve both binaries and build configuration. If native API/domain/compile mismatch or source differs, stop and preserve evidence, no blind repin. No native compile claimed by agent. Updated earlier generic runner to distinguish FSBL build from QEMU PMU copies. Four new host tests check ELF machine/type, QEMU rejection, unique mapping and build-only scope. No RTL changes.

Owner PC:
```bash
source "$HOME/Vivado/2025.2/Vivado/settings64.sh"
if [[ -f "$HOME/Vivado/2025.2/Vitis/settings64.sh" ]]; then
  source "$HOME/Vivado/2025.2/Vitis/settings64.sh"
fi
cd "$HOME/Git/Thesis/Neuromorphic_Accelerator/v1"
XSA="$HOME/Thesis_Evidence/M08/m08_m085_native_boot_review_Tuyl699X/native_review.xsa"
OUT=$(mktemp -d "$HOME/Thesis_Evidence/M08/m08_m085_pmu_review_XXXXXXXX")
python3 scripts/m08_m085_pmu_review.py --xsa "$XSA" --out "$OUT"
ls -lh "$OUT/original_pmu_review.tar.gz"
```
Upload original_pmu_review.tar.gz even on failure. No board commands, no Vitis/FSBL/XSA repeat, no BOOT.BIN or bitstream. Next review actual PMU code/configuration, native patch ELF, internal lifecycle and cold/boot protection, real platform provider, static kernel owner and enabled direct timing closure. Actual lifecycle not closed; no physical release. M08.5 ACTIVE, PR95 draft unmerged.
