# M08.5 — owner native kernel build and actual FIT boot inventory

Owner reports successful normal-user native build at source 600374ab3bedd4502b8cca45ed6dfe0ce2877718 on KV260 kernel 6.8.0-1036-xilinx, GCC 13.3.0 and GNU Make 4.3: original /home/ubuntu/m085_kernel_compile_FW4HWyJQ, marker M085_EXACT_KERNEL_BUILD_ONLY_COMPLETE_NO_LOAD. Archive transfer failed solely because shell variable B included newline plus marker; original remains. Retrieve without recompiling; independent SHA/source/ELF/symbol/modinfo review pending.

Owner boot output: /dev/mmcblk1p2 ext4 root, /dev/mmcblk1p1 1GiB vfat mounted /boot/firmware. Current boot.scr.uimg 8000 bytes and image.fit 67640504 bytes; .bak files 8000 and 67610700 bytes from prior kernel update (not proven rollback). /sys/firmware/fdt root-readable 45184 bytes; no standalone DTB found by given find. Kernel symlinks 1036; command line cma=800M. AMD Kria Ubuntu documentation describes FIT packaging of multiple board DTBs, kernel and initrd, boot script selecting configuration (https://xilinx.github.io/kria-apps-docs/bootfw/build/html/docs/bootfw_qspi_pxetftp_boot.html). Do not select default or live FDT as original by assumption. FIT signatures may cover config and hashes (https://docs.u-boot.org/en/stable/usage/fit/signature.html); do not bypass signatures.

New owner read-only capture copies exact image.fit and boot.scr.uimg to fresh PC evidence directory, SHA before/after and local equality, offline inventory enumerates image positions/config references/default, extracts uncompressed DTBs with real dumpimage and verifies supported payload hashes, records signature nodes but does NOT verify signatures or decide active configuration. Boot script handles legacy CRC-checked single script or FIT script extraction. Unknown formats/compression/hash mismatch fail closed. No boot repack, selection, remote writes, module load, firmware/SD modification, or reboot. Script output is evidence, not authorization. Before actual boot candidate review need configuration selection from script and board revision/serial boot log if ambiguous, exact embedded DTB geometry (U-Boot may fix up memory), signing policy and stock boot recovery; only then offline reservation merge or different reviewed boot path. Keep original backups and do not use .bak automatically.

Owner commands:
```bash
cd ~/Git/Thesis
git fetch origin
git switch agent/neuromorphic-accelerator-v1-m08-matched-experiments
git pull --ff-only origin agent/neuromorphic-accelerator-v1-m08-matched-experiments
cd Neuromorphic_Accelerator/v1
export PYTHONDONTWRITEBYTECODE=1
# PC only if missing: sudo apt install u-boot-tools device-tree-compiler
python3 -m unittest discover -s tests -p 'test_m08_m085_fit_inventory.py' -v
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -m unittest discover -s tests -v
bash scripts/run_m08_m085_fit_inventory_pc.sh ubuntu@10.42.0.135
```
Return new receipt archive excluding large image.fit but including boot.scr.uimg, extracted DTBs/scripts, metadata/ledger/logs. Keep original FIT on PC. Retrieve earlier kernel compile receipt via B=/home/ubuntu/m085_kernel_compile_FW4HWyJQ (path ONLY). No Vivado replay or physical programming. Next after actual configuration and compile receipt review: prepare boot-reservation-only candidate with verified rollback (separate approval), independent PL address containment and refined integrated PS/PL implementation.
