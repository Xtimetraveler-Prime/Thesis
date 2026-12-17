"""Phase 3B: exact retained PMU source replay and lexical writer/IRQ audit.

Read only: no native workspace, build, board, guard, or firmware changes.
A lexical hit is a review lead, never a proven writer or a closed obligation.
"""
import argparse
import json
from pathlib import Path
import re

import m08_application_control_phase3 as phase3
import m08_application_control_phase2c_irq as irq
import m08_application_control_phase2c_irq_pack as pack

BASE_SHA = "8e8f877fe8b1fd452c53b51c7542ac3e4f4ed130e65cc7ea08caad08aeb5123f"
BASE_ORIGINAL = "7e55ff7cf536f42c5fc261ddf3ea48ebbeb94e32a7cec6941fb13dfb41c5fdec"
PM = "src/xpfw_mod_pm.c"
SOURCE_COUNT = 155
PINS = {
    "scripts/m08_application_control_phase3.py": "1eef0c6ba1fa11d36b91ec4aad6b44b04f4289c4",
    "scripts/m08_application_control_phase2c_irq.py": "237aae26911348505c04a3c7256a97fd210f32f3",
    "scripts/m08_application_control_phase2c_irq_pack.py": "a8b41fea183279a746be49a1f59a5ef2bb991163",
    "scripts/m08_application_control_phase2_pmu_pack.py": "2fc494429fd5ee3da5992dd55186ca9b5380bd7d",
    "scripts/m08_application_control_phase2_pmu_native.py": "a65aa45fbbd8d072182ef0c64e94b9f510c92218",
}
PATTERNS = {
    "config": r"PmConfigObjectIsLoaded|PmConfigLoadObject|pmConfig|PM_CONFIG",
    "em_common": r"M085EmReady|M085Test3CommonReady|M085Test3CommonFailed|CheckFsblCompletion|EmEventHandler",
    "ams_overtemp": r"M085OvertempReady|OverTempHandler|OVERTEMP|OVER_TEMP|AMS_",
    "handoff": r"GLOBAL_GEN_STORAGE[56]|GGS[56]|m085_t3_final_record|M085_T3_FINAL|FSBL_COMPLETION|PMUFW_COMPLETION|0[xX][fF]{3}[eE]",
    "irq_event": r"M085Test3ObserveEvent|M085Test3ObserveIpi|IRQ_PENDING|IRQ_ACK|XPfw_InterruptHandler|XPfw_Ipi0Handler|XPfw_PulseErrorInt|XPfw_IpiRead|XPfw_IpiWriteResponse",
    "reset_clock": r"(?i)\b\w*(?:reset|clock|restart|reboot|powerdown)\w*\b",
    "register_write_candidates": r"\b(?:XPfw_Write32|XPfw_RMW32|Xil_Out32|Xil_Out16|Xil_Out8|PmWrite32|PmRmw32|Xil_SecureOut32)\b",
}


def verify_manifest(files, manifest, label):
    if (len(files)!=SOURCE_COUNT or len(manifest)!=SOURCE_COUNT
        or {name:irq.sha(data) for name,data in files.items()}!=manifest):
        raise ValueError(label+" full source manifest")
    return files


def reconstruct(capture, base_pm, irq_candidate, base_manifest, optimized_manifest, irq_manifest):
    """Authenticate all three inventories; only two reviewed source deltas."""
    optimized=verify_manifest({n:v for n,v in capture.items() if n.startswith("src/")},
                              optimized_manifest,"exact-read")
    if PM not in optimized or irq.SOURCE not in optimized:
        raise ValueError("missing reviewed source")
    base=verify_manifest(dict(optimized,**{PM:base_pm}),base_manifest,"Track B baseline")
    fast=verify_manifest(dict(optimized,**{irq.SOURCE:irq_candidate}),irq_manifest,"Track A IRQ")
    if ({n for n in base if base[n]!=optimized[n]}!={PM}
        or {n for n in fast if fast[n]!=optimized[n]}!={irq.SOURCE}):
        raise ValueError("source delta extent")
    return base,optimized,fast


def accepted(raw):
    # Reuse accepted exact native receipt, ELF, source and config validation.
    native,elf=pack.irq_original(raw)
    capture=irq.read_capture(native["accepted_source_capture.tar.gz"])
    old=pack.q.records(pack.q.exact(native["accepted_optimized_pmu_original.tar.gz"],
        irq.NATIVE_SHA,"accepted exact-read PMU original"))
    baseline=pack.q.records(pack.q.exact(old["accepted_pmu_original.tar.gz"],
        BASE_ORIGINAL,"accepted Track B Test3 PMU original",3700952))
    pack.q.exact(baseline["test3_pmufw.elf"],BASE_SHA,"Track B PMU")
    if old["accepted_test3_pmufw.elf"]!=baseline["test3_pmufw.elf"]:
        raise ValueError("baseline PMU identity")
    if pack.q.sha(elf)!=pack.PMU_SHA:
        raise ValueError("Track A PMU identity")
    return reconstruct(capture,old["original_source/xpfw_mod_pm.c"],
        native["candidate_source/xpfw_interrupts.c"],
        json.loads(baseline["expected_app_hashes.json"]),
        json.loads(old["candidate_app_hashes.json"]),
        json.loads(native["candidate_app_hashes.json"]))


def lexical_index(files):
    compiled={name:re.compile(pattern) for name,pattern in PATTERNS.items()}
    rows=[]
    for path,raw in sorted(files.items()):
        if Path(path).suffix not in (".c",".h",".S"):
            continue
        for number,line in enumerate(raw.decode("utf-8",errors="replace").splitlines(),1):
            hits=[name for name,pattern in compiled.items() if pattern.search(line)]
            if hits:
                rows.append(dict(path=path,line=number,groups=hits,text=line.strip()))
    return rows


def irq_order(entries,definitions):
    """Pair other pending bits with IPI0; relevance and timing remain unproved."""
    masks=[int(definitions[name][:-1],16) for name,_ in entries]
    if (len(entries)!=22 or len(set(masks))!=22
        or any(v<=0 or v&(v-1) for v in masks)
        or entries[1]!=("PMU_IOMODULE_IRQ_PENDING_IPI0_MASK","XPfw_Ipi0Handler")):
        raise ValueError("IRQ table geometry")
    cases=[]
    for i,(name,handler) in enumerate(entries):
        if i==1:continue
        cases.append(dict(mask=name,handler=handler,table_index=i,
            mixed_pending_mask="0x%08x"%(masks[i]|masks[1]),
            callback_before_ipi0=i<1,hypothetical_invalidation_after_ipi0=i>1))
    return dict(pairs=cases,earlier_callbacks=sum(c["callback_before_ipi0"] for c in cases),
        later_callbacks=sum(c["hypothetical_invalidation_after_ipi0"] for c in cases),
        new_event_after_snapshot_order_proved=False,
        payload_read_failure_before_observer_covered=False,
        actual_event_relevance_proved=False)


def report(raw,root=phase3.ROOT):
    phase3.audit_sources(root)
    for path,digest in PINS.items():
        if phase3.prior.git_blob((root/path).read_bytes())!=digest:
            raise ValueError("Phase 3B source drift "+path)
    base,optimized,fast=accepted(raw)
    orders=[]
    for sources in (base,optimized,fast):
        _,entries,defs=irq.table_and_masks(sources[irq.SOURCE].decode("ascii"),
                                          sources["src/pmu_iomodule.h"].decode("ascii"))
        orders.append(irq_order(entries,defs))
    if not orders[0]==orders[1]==orders[2]:
        raise ValueError("mixed IRQ table drift")
    return dict(status="M08_PHASE3B_PMU_SOURCE_AUDIT_ONLY_KEEP_96",
        native_original_sha256=pack.NATIVE_SHA,source_capture_sha256=irq.CAPTURE_SHA,
        track_b_pmu_sha256=BASE_SHA,track_a_irq_pmu_sha256=pack.PMU_SHA,
        source_files_each=SOURCE_COUNT,source_delta_exact_read=[PM],source_delta_irq=[irq.SOURCE],
        irq_order=orders[0],
        common_index=lexical_index({n:v for n,v in base.items() if n not in (PM,irq.SOURCE)}),
        variant_index={name:lexical_index({n:files[n] for n in (PM,irq.SOURCE)})
                       for name,files in (("track_b",base),("exact_read",optimized),("track_a_irq",fast))},
        source_index_is_lexical=True,external_writers_excluded=False,
        producer_coverage_proved=False,atomic_cut_proved=False,
        accepted_exchanges_per_live=96,removed_observations_authorized=0,
        native_or_physical_authorized=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",type=Path,required=True)
    a=p.parse_args()
    if a.native.is_symlink() or not a.native.is_file():
        p.error("existing exact IRQ native original required")
    print(json.dumps(report(a.native.read_bytes()),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
