# M08.5 — offline AXI drain and DMA lifetime reference contract (2026-11-29)

**Source-only model; not a physical release gate.** Same draft PR #95; M08.4 accepted/closed, M08.5 active. No changes to the 13 owner-native RTL snapshots, builder, kernel preflight, or independent M02/M03 numerical sources. No hardware, kernel build, DT deployment or DMA authorized.

## Audit and proposed safety architecture

The existing page engine has a single fixed 16 x 128-bit burst, AW before W, AR before R, ID zero. Its FAULT state deasserts busy and all channel handshakes; an accepted AW, partial W, delayed B or outstanding R can survive that local state transition. A stalled VALID may also be withdrawn on fault/reset. The trusted CSR uses a synthetic Boolean low/high ACK and local transport/bank idle; this is not a proof of physical completion. The current shared POR reset for accelerator and SmartConnect is not an independently demonstrated PS drain. Do not patch the accepted quarantine topology to force trust high.

Proposed future boundary: separately clocked/retained observer at master ingress and PS HP0-facing egress, plus independently controlled request admission, isolation and a PS/interconnect completion witness. Maintain obligations across operational STOP, faults and local reset. The isolation controller must preserve already-presented VALID/payload until acceptance and drain or retain every accepted transaction; never simply gate off W, BREADY or RREADY. For the existing master, early STOP/revocation can strand transactions; the source model does NOT repair this. Graceful STOP must embargo new work while allowing the already admitted operation to complete, or quarantine on inability to finish. A future separately reviewed master/isolator must implement this distinction.

| Channel | Obligation |
| --- | --- |
| AW | Address accepted; remains until all associated W beats and B accepted |
| W | Each accepted data beat counts, including W before AW; WLAST at beat 16 |
| B | Only a matching response after AW and final W, including delayed/backpressured B; error still a transaction response but lifetime policy quarantines |
| AR | Address accepted, 16 R beats owed |
| R | Every accepted beat decrements obligation; correct ID and exact RLAST required |

Also retain stalled VALID/payload obligations on all five channels. Source STOP forbids fresh addresses/data, not completion of already-presented or W-before-AW work. Downstream forwarding can legitimately continue after source STOP. Reset/revoke/timeout must not clear the ledger; uncertain ownership is sticky and no recovery bypass is modeled.

## Executable independent model

`src/neuromorphic_accelerator_v1/m08_m085_drain_model.py` is a pure Python clock-edge reference, independent of RTL FSM state. Two cuts track accepted channel counts, write address/data and read obligations, response order, ID/last, stalled payloads, and faults. The scope is deliberately one fixed-shape burst per direction at each cut, not a generic AXI checker, address equivalence checker, CDC implementation, or proof that SmartConnect preserves burst shape. Equal counts are necessary, not sufficient. The positive hypothetical drain requires fresh low then generation-tagged ACK, closed admission, local idle, both cuts empty, equal counts, isolation and independently supplied hidden-queue-empty assertion. A stale high alone cannot pass. Any subsequent loss of proof or traffic while isolated invalidates it. The model is not wired into RTL or Linux and cannot authenticate its own external assumptions. The existing CSR has no generation-tagged drain response; future design must add a reviewed equivalent.

`tests/test_m08_m085_drain_model.py` executes positive and adversarial traces: delayed B/R across both cuts, W before AW, stalled VALID, STOP continuation, false/stale ACK, missing isolation/hidden queue witness, mismatched counts, reset/revoke/timeout, malformed response and late traffic. These are genuine executable Python model tests, not Icarus integration or physical traces. Existing Icarus 75-command/512-oracle regression must remain independent and unchanged.

## Nondeployed Linux device and allocation lifetime proposal

Keep `kernel/m08_m085_dma_preflight.c` unchanged, unbuilt and never bound. Proposed immutable identity for future review: compatible `thesis,m08-m085-preflight-quarantined`, translated MMIO resource exactly `[0xA4000000,0xA4001000)`, CAP M085/v1.1; one resource, no userspace mapping, no enabled DTS node. This is a documentation proposal, not an applied DT binding. Review exact XSA, boot AFI and applied parent address/size cells, ranges/dma-ranges, DMA/IOMMU stream identity, actual bound device and coherent/noncoherent semantics; no inferred identity mapping, no invented IOMMU or dma-coherent property. Candidate HP0-low whole allocation range [0,0x80000000) remains distinct from strict 49-bit RTL aperture; check actual same-device DMA API handle, not CPU physical address. Future binding review must verify exact translated resource start as well as length before any MMIO. Current preflight checks length, not start.

Before first descriptor exposure (even failed GRANT), irrevocably mark allocation ever-shared. Never use devres automatic free for such allocations. Retain device reference, CPU pointer, DMA handle, size, generation, mapping/domain and exclusive control lifecycle; block unbind/overlay removal/reconfiguration until independent drain or reviewed recovery. A normal driver remove callback alone is not a reliable way to veto teardown; need platform-level lifecycle coordination. No timeout, owner disconnect, driver loss, PL reset, SEALED, fake ACK or local busy=0 authorizes freeing or reuse. If isolation/drain cannot be established, quarantine memory and prevent mapping/device teardown until reviewed platform recovery; leaking a pointer without retaining mapping/domain is insufficient. CPU/device ordering barriers remain independently required. The Python eligibility result is hypothetical only; no actual free/reuse interface exists.

## Verification (PC only)

From project root:
```sh
python3 -m unittest discover -s tests -p 'test_m08_m085_drain_model.py' -v
python3 -m unittest discover -s tests -p 'test_m08_m085_axil_managed_neural.py' -v
python3 -m unittest discover -s tests -p 'test_m08_m085_kernel_dma_preflight_source.py' -v
python3 scripts/m08_m085_pspl_quarantine_source_check.py --source-only
python3 -m unittest discover -s tests -p 'test_m08*.py' -v
python3 -m unittest discover -s tests -v
```

Next, after owner replay: design the retained hardware monitor/isolator and graceful STOP interface against this model, establish how the PS-side independent completion witness actually works, and review real platform teardown/mapping guarantees. No physical release until separate owner authorization and native/physical evidence.
