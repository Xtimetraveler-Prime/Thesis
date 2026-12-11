# Development history and handoff

This directory separates development process from technical documentation. Start with the [current handoff](DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md#current-handoff) and [authoritative roadmap](../roadmap.md). For design rationale, numerical and interface contracts, actual results, or troubleshooting, use [docs](../docs/README.md).

## Organization and rules

- **Current handoff:** one maintained resumption entry, `DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md`. Update the current checkpoint when work changes; do not turn the roadmap into a lab notebook.
- **Historical handoffs and development runbooks:** preserve dated task queues, operator steps and prior work states. They are context, not instructions to rerun an accepted physical test. Any old “current/authoritative” headings are historical.
- **archive/**: superseded long roadmap chronologies, preserved with their original Git revisions. The November 20 archive inherited relative links from the former root-level roadmap; 120 such links were repaired to existing tracked targets during relocation.
- **Technical records:** keep mixed documents in `docs/` when they contain important decisions, evidence or unique troubleshooting even if a title includes “handoff”. Source code, firmware, manifests and evidence remain untouched.

The [pre-cleanup README snapshot](archive/README_CHRONICLE_THROUGH_2026_12_02.md) preserves the old project introduction and dated status banners; the current [README](../README.md) is a human-facing introduction rather than a second status authority.

## Migration review — 2026-12-02

Inventory at pre-migration revision `6445bffa973f8d9512a6caac65b54eedfad2abac`: 285 tracked docs files (282 Markdown, 3 JSON). 46 Markdown document bodies were relocated (including this area's current index, historical task queues, procedural runbooks and two archived roadmap snapshots). 239 technical/mixed or machine-readable originals remain in docs; all three JSON files retained at original paths. Reviewed the full filename inventory and examined candidate content/section purposes; the conservative keep decision for other technical records avoids a wholesale rewrite. No historical code, physical artifacts or accepted evidence modified.

The old paths now contain short Markdown pointers to their canonical destinations so old human links and chat references remain navigable. This is a compatibility tradeoff, not duplicate full content: older consumers must follow the link. Fragment-specific bookmarks at old paths may require opening the new file; exact original bytes remain at the pinned pre-migration revision. No symlinks, so no checkout/platform symlink dependency. Moved bodies retain prose and code blocks, with relative navigation links adjusted and a historical banner added. Original commit links allow exact-byte recovery. Active roadmap and README navigation links are updated (no README content cleanup). Retain compatibility pointers until a separate owner-approved cleanup after consumers are migrated.

Dependency review: original accepted Test4 input archive source paths were examined for documentation references; referenced numerical/physical acceptance docs stayed unchanged. Default-branch code search for handoff/docs references is limited and cannot certify every branch-only caller. The exact old tree and new tree are compared for non-document changes. GitHub Actions at the new commit and owner-local checks can detect tracked regression dependencies; no need to repeat native synthesis or hardware. Local scripts outside Git, external links and exact-byte consumers of a moved Markdown path cannot be fully audited here; for original bytes use `git show 6445bffa973f8d9512a6caac65b54eedfad2abac:Neuromorphic_Accelerator/v1/docs/<file>`. Do not substitute a forwarding pointer for a pinned document.

## Migration map

Paths are relative to `Neuromorphic_Accelerator/v1/`. Every original path has a pointer; every canonical document below has its pre-migration blob identity recorded for traceability.

| Original | Canonical destination | Original Git blob |
| --- | --- | --- |
| `docs/DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md` | [DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md](DEVELOPMENT_HISTORY_AND_HANDOFF_INDEX.md) | `5298014d00c1a9fb60adda217d2699f2eac82a32` |
| `docs/M01_NEXT_CHAT_HANDOFF.md` | [M01_NEXT_CHAT_HANDOFF.md](M01_NEXT_CHAT_HANDOFF.md) | `4af6394033ffe83d3c2d80e0261da9f347390dc4` |
| `docs/M01_PC_ONLY_REPRODUCIBILITY_RUNBOOK.md` | [M01_PC_ONLY_REPRODUCIBILITY_RUNBOOK.md](M01_PC_ONLY_REPRODUCIBILITY_RUNBOOK.md) | `00f0970443407613ddca6dec9bec96b871fedec6` |
| `docs/M02_NEXT_CHAT_HANDOFF.md` | [M02_NEXT_CHAT_HANDOFF.md](M02_NEXT_CHAT_HANDOFF.md) | `0bb6e2e906382177edfa29f4316fbcc43aa98b41` |
| `docs/M02_PC_ONLY_VERIFICATION.md` | [M02_PC_ONLY_VERIFICATION.md](M02_PC_ONLY_VERIFICATION.md) | `3355453652c8eed8232194949fd2156e2ee9da53` |
| `docs/M03_NEXT_CHAT_HANDOFF.md` | [M03_NEXT_CHAT_HANDOFF.md](M03_NEXT_CHAT_HANDOFF.md) | `7ca9a7cd888eea915eed381152e8cf77e1d4a96d` |
| `docs/M03_PC_ONLY_VERIFICATION.md` | [M03_PC_ONLY_VERIFICATION.md](M03_PC_ONLY_VERIFICATION.md) | `ede33edcbda536b07ccfa07910a0b2ea40db6e36` |
| `docs/M04_NEXT_CHAT_HANDOFF_SEED_2026_11_07.md` | [M04_NEXT_CHAT_HANDOFF_SEED_2026_11_07.md](M04_NEXT_CHAT_HANDOFF_SEED_2026_11_07.md) | `e57261e26c2aa386fa555c3939dab0bfb64072e9` |
| `docs/M04_PC_ONLY_VERIFICATION.md` | [M04_PC_ONLY_VERIFICATION.md](M04_PC_ONLY_VERIFICATION.md) | `e13bd2fe882d1d0da6c942f11b0c18770feb0cfb` |
| `docs/M05_11C_NEXT_CHAT_HANDOFF_SEED_2026_11_08.md` | [M05_11C_NEXT_CHAT_HANDOFF_SEED_2026_11_08.md](M05_11C_NEXT_CHAT_HANDOFF_SEED_2026_11_08.md) | `5e7aa25338ac754b5e100b0b98ea90dd39c03713` |
| `docs/M05_12D1_NEXT_CHAT_HANDOFF_2026_11_08.md` | [M05_12D1_NEXT_CHAT_HANDOFF_2026_11_08.md](M05_12D1_NEXT_CHAT_HANDOFF_2026_11_08.md) | `3e0fc429a02e6f17ab0e7ac2360d53fa91806099` |
| `docs/M05_12D2C_NEXT_CHAT_HANDOFF_2026_11_08.md` | [M05_12D2C_NEXT_CHAT_HANDOFF_2026_11_08.md](M05_12D2C_NEXT_CHAT_HANDOFF_2026_11_08.md) | `56808dcb1586ad9f93acc69548f787b9edf8d7e2` |
| `docs/M05_12D2D_NEXT_CHAT_HANDOFF_2026_11_08.md` | [M05_12D2D_NEXT_CHAT_HANDOFF_2026_11_08.md](M05_12D2D_NEXT_CHAT_HANDOFF_2026_11_08.md) | `41aabc9bb4e3361151e300a8360cdcdcce8fab85` |
| `docs/M05_12D2_NEXT_CHAT_HANDOFF_2026_11_08.md` | [M05_12D2_NEXT_CHAT_HANDOFF_2026_11_08.md](M05_12D2_NEXT_CHAT_HANDOFF_2026_11_08.md) | `f00765e2096f48a2a0f202fc7e1e1817b4c8dc03` |
| `docs/M05_12D3_NEXT_CHAT_HANDOFF_2026_11_08.md` | [M05_12D3_NEXT_CHAT_HANDOFF_2026_11_08.md](M05_12D3_NEXT_CHAT_HANDOFF_2026_11_08.md) | `490c4188ce94eea5a088509a66e89ca3a6bc3f82` |
| `docs/M05_12_NEXT_CHAT_HANDOFF_2026_11_08.md` | [M05_12_NEXT_CHAT_HANDOFF_2026_11_08.md](M05_12_NEXT_CHAT_HANDOFF_2026_11_08.md) | `f95292e9f7f359a4f303e3c48062c1ad37b8f062` |
| `docs/M05_HLS_OPERATOR_RUNBOOK.md` | [M05_HLS_OPERATOR_RUNBOOK.md](M05_HLS_OPERATOR_RUNBOOK.md) | `6d05edfe506babc40a25cb87ff7debd6e2794866` |
| `docs/M05_NEXT_CHAT_HANDOFF.md` | [M05_NEXT_CHAT_HANDOFF.md](M05_NEXT_CHAT_HANDOFF.md) | `16fe52490de31b8d0a062e13e1a5f65da3cd0210` |
| `docs/M05_PC_ONLY_VERIFICATION.md` | [M05_PC_ONLY_VERIFICATION.md](M05_PC_ONLY_VERIFICATION.md) | `186410ac48cc2c8e3075733fa513e77647340e9f` |
| `docs/M06_G3_3_ACTIVE_CONTROL_VERIFICATION_ONLY_HANDOFF_2026_11_10.md` | [M06_G3_3_ACTIVE_CONTROL_VERIFICATION_ONLY_HANDOFF_2026_11_10.md](M06_G3_3_ACTIVE_CONTROL_VERIFICATION_ONLY_HANDOFF_2026_11_10.md) | `9371b1537e150b0f9d160872cfb1b7c436361950` |
| `docs/M06_NEXT_CHAT_HANDOFF_2026_11_09.md` | [M06_NEXT_CHAT_HANDOFF_2026_11_09.md](M06_NEXT_CHAT_HANDOFF_2026_11_09.md) | `ed10c65ec89e2f9bd43c8f52491a250190f95778` |
| `docs/M07_NEXT_CHAT_HANDOFF_2026_11_10.md` | [M07_NEXT_CHAT_HANDOFF_2026_11_10.md](M07_NEXT_CHAT_HANDOFF_2026_11_10.md) | `5f17a841fb1b72bdaae07c0936d09efce1dd5073` |
| `docs/M07_PC_ONLY_VERIFICATION.md` | [M07_PC_ONLY_VERIFICATION.md](M07_PC_ONLY_VERIFICATION.md) | `8125bb310465e23e393224dd8879f0bbfe6b43eb` |
| `docs/M08_2B_FIRST_MANAGED_IMAGE_REPLACEMENT_OWNER_RUNBOOK_2026_11_11.md` | [M08_2B_FIRST_MANAGED_IMAGE_REPLACEMENT_OWNER_RUNBOOK_2026_11_11.md](M08_2B_FIRST_MANAGED_IMAGE_REPLACEMENT_OWNER_RUNBOOK_2026_11_11.md) | `4f410a214ed3198a40fd2671d6f9cf3384f7b244` |
| `docs/M08_5_NEXT_CHAT_HANDOFF_2026_11_20.md` | [M08_5_NEXT_CHAT_HANDOFF_2026_11_20.md](M08_5_NEXT_CHAT_HANDOFF_2026_11_20.md) | `8f1b468f9688146c295ca4c8f64107c4dc96324f` |
| `docs/M08_5_NEXT_CHAT_HANDOFF_2026_11_21.md` | [M08_5_NEXT_CHAT_HANDOFF_2026_11_21.md](M08_5_NEXT_CHAT_HANDOFF_2026_11_21.md) | `1dbb0a0f3b284288e807ef9fe6301414abbbcd7b` |
| `docs/M08_5_NEXT_CHAT_HANDOFF_2026_11_29.md` | [M08_5_NEXT_CHAT_HANDOFF_2026_11_29.md](M08_5_NEXT_CHAT_HANDOFF_2026_11_29.md) | `261149c1e2d0e315bc440600ccbc3bf1da5716ab` |
| `docs/M08_5_NEXT_CHAT_HANDOFF_2026_11_30.md` | [M08_5_NEXT_CHAT_HANDOFF_2026_11_30.md](M08_5_NEXT_CHAT_HANDOFF_2026_11_30.md) | `463b832f78a55495c7d5a5888a0016735240a617` |
| `docs/M08_5_NEXT_CHAT_HANDOFF_BOOT_INTEGRATION_2026_11_30.md` | [M08_5_NEXT_CHAT_HANDOFF_BOOT_INTEGRATION_2026_11_30.md](M08_5_NEXT_CHAT_HANDOFF_BOOT_INTEGRATION_2026_11_30.md) | `25fa683290b72b6cceecb3b6d172d1a59257795c` |
| `docs/M08_5_NEXT_CHAT_HANDOFF_PHYSICAL_CSR_2026_11_30.md` | [M08_5_NEXT_CHAT_HANDOFF_PHYSICAL_CSR_2026_11_30.md](M08_5_NEXT_CHAT_HANDOFF_PHYSICAL_CSR_2026_11_30.md) | `1e0f8cb5623b19fd0eec379ba10722b37c5d01bc` |
| `docs/M08_5_NEXT_CHAT_HANDOFF_QUALIFIED_COMMISSIONING_2026_12_01.md` | [M08_5_NEXT_CHAT_HANDOFF_QUALIFIED_COMMISSIONING_2026_12_01.md](M08_5_NEXT_CHAT_HANDOFF_QUALIFIED_COMMISSIONING_2026_12_01.md) | `9f1f8f20974537ef4be016d316fc97cfb7d12f23` |
| `docs/M08_5_NEXT_CHAT_HANDOFF_TEST3_FIRST_FAULT_2026_12_01.md` | [M08_5_NEXT_CHAT_HANDOFF_TEST3_FIRST_FAULT_2026_12_01.md](M08_5_NEXT_CHAT_HANDOFF_TEST3_FIRST_FAULT_2026_12_01.md) | `740b5e070390b0a538316b64a8c77288576b10c7` |
| `docs/M08_5_PROGRESS_FORWARD_PATH_2026_11_20.md` | [M08_5_PROGRESS_FORWARD_PATH_2026_11_20.md](M08_5_PROGRESS_FORWARD_PATH_2026_11_20.md) | `d4a6573e5ffbd85ba44743ad204d79535eb062bb` |
| `docs/M08_D3B_NEXT_CHAT_HANDOFF_2026_11_12.md` | [M08_D3B_NEXT_CHAT_HANDOFF_2026_11_12.md](M08_D3B_NEXT_CHAT_HANDOFF_2026_11_12.md) | `977867efb06f39af665cc68f84c63eabe06352aa` |
| `docs/M08_D3D2B_NEXT_CHAT_PHYSICAL_HANDOFF_2026_11_20.md` | [M08_D3D2B_NEXT_CHAT_PHYSICAL_HANDOFF_2026_11_20.md](M08_D3D2B_NEXT_CHAT_PHYSICAL_HANDOFF_2026_11_20.md) | `66aa247db49627f04ed03cef1af96d68182aaee6` |
| `docs/M08_D3D2D_TO_NEXT_PHYSICAL_HANDOFF_2026_11_20.md` | [M08_D3D2D_TO_NEXT_PHYSICAL_HANDOFF_2026_11_20.md](M08_D3D2D_TO_NEXT_PHYSICAL_HANDOFF_2026_11_20.md) | `1d659b485de478f4487fddeeb0ffcc2461aba81d` |
| `docs/M08_D3D_1_PHYSICAL_LIF_NEXT_CHAT_HANDOFF_2026_11_19.md` | [M08_D3D_1_PHYSICAL_LIF_NEXT_CHAT_HANDOFF_2026_11_19.md](M08_D3D_1_PHYSICAL_LIF_NEXT_CHAT_HANDOFF_2026_11_19.md) | `7a9ad5e36f80ee26bde4443e2b8f4cde98482483` |
| `docs/M08_D3_2_PASSIVE_ROUTE_PC_RUNBOOK_2026_11_18.md` | [M08_D3_2_PASSIVE_ROUTE_PC_RUNBOOK_2026_11_18.md](M08_D3_2_PASSIVE_ROUTE_PC_RUNBOOK_2026_11_18.md) | `99fcc170cfd8caf73733860b0c6917100d7c581d` |
| `docs/M08_D3_2_PASSIVE_SYNTHESIS_PC_RUNBOOK_2026_11_18.md` | [M08_D3_2_PASSIVE_SYNTHESIS_PC_RUNBOOK_2026_11_18.md](M08_D3_2_PASSIVE_SYNTHESIS_PC_RUNBOOK_2026_11_18.md) | `e64160e0c0404c17e2273ea2758c48be5a5915c0` |
| `docs/M08_D3_2_PASSIVE_UNRELEASED_BITSTREAM_PC_RUNBOOK_2026_11_19.md` | [M08_D3_2_PASSIVE_UNRELEASED_BITSTREAM_PC_RUNBOOK_2026_11_19.md](M08_D3_2_PASSIVE_UNRELEASED_BITSTREAM_PC_RUNBOOK_2026_11_19.md) | `065c150f8eef0edd244347bf3de47769fe85a2d2` |
| `docs/M08_FIRST_PC_KV260_RUNBOOK.md` | [M08_FIRST_PC_KV260_RUNBOOK.md](M08_FIRST_PC_KV260_RUNBOOK.md) | `7e2cbae6971bc6890b73b56c1c6f6d251cac4c41` |
| `docs/M08_NEXT_CHAT_HANDOFF_2026_11_11.md` | [M08_NEXT_CHAT_HANDOFF_2026_11_11.md](M08_NEXT_CHAT_HANDOFF_2026_11_11.md) | `116dc067f40c3621075338ce9fe1d558a6c615bb` |
| `docs/M08_NEXT_CHAT_HANDOFF_CONSOLIDATED_2026_11_20.md` | [M08_NEXT_CHAT_HANDOFF_CONSOLIDATED_2026_11_20.md](M08_NEXT_CHAT_HANDOFF_CONSOLIDATED_2026_11_20.md) | `3241f829a4582d2a83afbfda6b043772f7c72e3f` |
| `docs/REPOSITORY_DOCS_CLEANUP_2026_11_10.md` | [REPOSITORY_DOCS_CLEANUP_2026_11_10.md](REPOSITORY_DOCS_CLEANUP_2026_11_10.md) | `bf112e2199bf186f9be0623a1f2efd439b89a613` |
| `docs/archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_11_20.md` | [archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_11_20.md](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_11_20.md) | `907abc6f7461bd6b2ca218856466f124cc0b65aa` |
| `docs/archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_12_02.md` | [archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_12_02.md](archive/M08_ROADMAP_CHRONICLE_THROUGH_2026_12_02.md) | `1c30940759d52098639215355a04557b96939466` |
