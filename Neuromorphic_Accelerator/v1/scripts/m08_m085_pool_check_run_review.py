#!/usr/bin/env python3
"""Interpret CPU-only physical test logs, not PL DMA evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from m08_m085_override_diff import need
from m08_m085_static_pool_review import reservation_iomem
BOOT="46865bd2-87e5-4bee-b228-2bc961225d2e"
def new_lines(before,after):
    a=before.splitlines();b=after.splitlines()
    need(len(b)>=len(a) and b[:len(a)]==a,"kernel log changed or wrapped; cannot prove fresh result")
    return "\n".join(b[len(a):])
def parse(before,after):
    log=new_lines(before,after)
    handles=re.findall(r"m08-m085-pool-check a4000000\.m085: M085_POOL_CHECK observed_dma_handle=(?:0x)?([0-9a-fA-F]+) physical_base=0x7fef0000 bytes=65536",log)
    passed=re.findall(r"m08-m085-pool-check a4000000\.m085: M085_POOL_CHECK_PASS_CPU_ONLY_NEVER_EXPOSED_TO_PL",log)
    need(len(handles)==len(passed)==1,"missing or ambiguous fresh exact-device allocation evidence")
    need(int(handles[0],16)==0x7fef0000,"DMA handle mismatch")
    need(not re.search(r"BUG:|Oops:|WARNING:|Kernel panic",log),"kernel fault during allocation test")
    return int(handles[0],16)
def review(d):
    def t(n):return (d/n).read_text()
    cr=json.loads(t("01_compile_review.json"))
    need(cr["status"]=="CPU_ONLY_POOL_CHECK_NATIVE_BUILD_RECEIPT_CONSISTENT_NOT_LOADED","build receipt not accepted")
    need(hashlib.sha256((d/"m08_m085_pool_check.ko").read_bytes()).hexdigest()==cr["module_sha256"],"actual tested module hash mismatch")
    need(t("02_preflight.txt").splitlines()[-1]=="M085_STATIC_POOL_BOOT_VERIFIED_NOT_DMA_READY","static boot observation incomplete")
    need(t("07_load_exit.txt").strip()=="insmod_exit_status=0","module load failed")
    need(t("12_unload_exit.txt").strip()=="rmmod_exit_status=0","module unload failed")
    need(t("09_bound_driver.txt").strip()=="/sys/bus/platform/drivers/m08-m085-pool-check","wrong bound driver")
    need(t("15_final_state.txt").splitlines()==["module_present=0","driver_bound=0","boot_id="+BOOT],"unexpected final state")
    need("boot_id="+BOOT in t("00_context.txt").splitlines(),"wrong starting boot")
    reservation_iomem(t("04_iomem_before.txt"))
    reservation_iomem(t("14_iomem_after.txt"))
    handle=parse(t("03_dmesg_before.txt"),t("08_dmesg_after_load.txt"))
    tail=new_lines(t("08_dmesg_after_load.txt"),t("13_dmesg_after_unload.txt"))
    need(not re.search(r"BUG:|Oops:|WARNING:|Kernel panic",tail),"kernel fault during unload")
    return {"status":"EXACT_DEVICE_CPU_ONLY_DMA_HANDLE_OBSERVED_NOT_PL_DMA_READY",
            "boot_id":BOOT,"physical_base":0x7fef0000,"dma_handle":handle,"pool_bytes":65536,
            "cpu_words_verified":16384,"module_sha256":cr["module_sha256"],"module_unloaded":True,
            "physical_dma_allowed":False,"ps_route_verified":False}
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("run_dir",type=Path);p=a.parse_args()
    try:print(json.dumps(review(p.run_dir),indent=2,sort_keys=True))
    except (ValueError,OSError,KeyError,IndexError) as e:
        print("CPU_ONLY_POOL_RUN_REJECTED: "+str(e),file=sys.stderr);sys.exit(2)
