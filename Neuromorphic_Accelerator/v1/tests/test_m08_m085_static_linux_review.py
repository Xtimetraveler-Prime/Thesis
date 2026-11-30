"""Static kernel/SMC source and offline DT/config review checks."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_static_linux_review as review

class StaticLinuxReviewTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"C compiler required")
    def test_exact_smc_wire_contract(self):
        code=r'''#include <assert.h>
#include <limits.h>
#include "m08_m085_static_smc.h"
int main(void){
    assert(M085_SMC_FID==0xc2002000UL);
    for(unsigned op=0;op<128;op++){
        assert(m085_smc_payload(op,0,0)==(op==1||op==2||op==4||op==5));
        assert(m085_smc_payload(op,0x7fef0000UL,65536UL)==(op==3));
    }
    assert(m085_smc_payload(2,1,0));
    assert(!m085_smc_payload(2,2,0));
    assert(!m085_smc_payload(3,0x7fef0001UL,65536UL));
    assert(!m085_smc_payload(3,0x7fef0000UL,65535UL));
    for(unsigned op=1;op<=5;op++){
        assert(m085_smc_result(op,0)==0);
        assert(m085_smc_result(op,1)==((op<=3)?1:-1));
        assert(m085_smc_result(op,ULONG_MAX)==(op==2?0:-1));
        assert(m085_smc_result(op,0xffffffffUL)==(op==2?0:-1));
#if ULONG_MAX > 0xffffffffUL
        assert(m085_smc_result(op,0x100000001UL)==(op==2?0:-1));
        assert(m085_smc_result(op,0x100000000UL)==(op==2?0:-1));
#endif
    }
    assert(m085_smc_result(6,0)==-1);
    return 0;
}'''
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/"test.c").write_text(code)
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-I",str(ROOT/"kernel"),
                str(p/"test.c"),"-o",str(p/"test")],check=True)
            subprocess.run([str(p/"test")],check=True)

    def test_resolved_config_refuses_mutation_paths(self):
        config="\n".join("CONFIG_"+k+"=y" for k in review.REQUIRED)
        review.verify_config(config)
        for k in review.DENIED:
            for v in ("y","m"):
                with self.assertRaisesRegex(RuntimeError,k):
                    review.verify_config(config+"\nCONFIG_"+k+"="+v)
        for k in review.REQUIRED:
            with self.assertRaisesRegex(RuntimeError,k):
                review.verify_config(config.replace("CONFIG_"+k+"=y","CONFIG_"+k+"=n"))

    def test_actual_static_owner_scope(self):
        s=(ROOT/"kernel/m08_m085_static_owner.c").read_text()
        for token in ("arm_smccc_smc(M085_SMC_FID,op,a,b,0,0,0,0,&res)",
                      "m085_k_device_valid(&m085_static_backend,&identity)",
                      "m085_static_attempted=true","m085_powered_commission_once",
                      ".suppress_bind_attrs=true","builtin_platform_driver"):
            self.assertIn(token,s)
        for token in ("module_init","EXPORT_SYMBOL","devm_","misc_register",".remove=",".shutdown="):
            self.assertNotIn(token,s)
        self.assertLess(s.index("m085_k_device_valid"),s.index("m085_powered_commission_once"))
        self.assertIn('status = "disabled";',(ROOT/"kernel/m085_static_review.dtso").read_text())

    @unittest.skipUnless(all(shutil.which(t) for t in ("dtc","fdtoverlay","fdtget")),"DTC tools required")
    def test_offline_dtb_validation(self):
        base='''/dts-v1/;
/ {
 compatible = "xlnx,zynqmp-sk-kv260-rev2";
 #address-cells = <2>; #size-cells = <2>;
 reserved-memory { #address-cells = <2>; #size-cells = <2>; ranges; };
 axi { #address-cells = <2>; #size-cells = <2>; ranges; };
 cpus { #address-cells = <1>; #size-cells = <0>;
 cpu@1 { reg = <1>; }; cpu@2 { reg = <2>; }; cpu@3 { reg = <3>; }; };
 firmware { zynqmp-firmware {}; };
};'''
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/"base.dts").write_text(base)
            def run(*args):subprocess.run([str(x) for x in args],check=True,capture_output=True)
            run("dtc","-@","-I","dts","-O","dtb","-o",p/"base.dtb",p/"base.dts")
            run("dtc","-@","-I","dts","-O","dtb","-o",p/"review.dtbo",ROOT/"kernel/m085_static_review.dtso")
            run("fdtoverlay","-i",p/"base.dtb","-o",p/"final.dtb",p/"review.dtbo")
            review.validate_dtb(p/"final.dtb",p)
            if shutil.which("fdtput"):
                run("fdtput","-t","s",p/"final.dtb","/axi/m085@a4000000","status","okay")
                with self.assertRaisesRegex(RuntimeError,"not disabled"):
                    review.validate_dtb(p/"final.dtb",p)
