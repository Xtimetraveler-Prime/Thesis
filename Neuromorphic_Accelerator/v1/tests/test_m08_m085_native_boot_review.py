"""Native review source guards; real RTL and host-C tests, no vendor tool emulation."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_native_boot_review as review
import m08_m085_pmu_patch as pmu

def run(cmd):
    r=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,timeout=60)
    if r.returncode or r.stderr.strip():
        raise AssertionError(r.stdout+"\n"+r.stderr)
    return r.stdout

class NativeBootReviewTests(unittest.TestCase):
    def test_scope_and_fixed_authority(self):
        t=(ROOT/"scripts/m08_m085_native_pspl_review.tcl").read_text()
        for term in ("connect_bd_intf_net $hpm $ctrl","connect_bd_intf_net $ddr $hp",
                     "ps/pl_resetn0","reset_observer/ps_resetn","fabric_por/aresetn",
                     "assign_bd_address -offset 0xA4000000 -range 0x2000",
                     "CONFIG.AWUSER_WIDTH CONFIG.ARUSER_WIDTH","write_hw_platform -fixed"):
            self.assertIn(term,t)
        for term in ("write_bitstream","launch_runs","program_hw_devices","SmartConnect","-include_bit"):
            self.assertNotIn(term,t)
        top=(ROOT/"rtl/m08/m08_m085_native_pspl_review_top.v").read_text()
        self.assertIn(".ENABLE_REVIEWED_MASTER(0),.ENABLE_NORMAL_MASTER(0)",top)
        self.assertNotIn("parameter integer",top)
        self.assertIn("MAX_BURST_LENGTH 256",top)
        self.assertIn("S_AXI AWCACHE",top)
        self.assertIn("S_AXI ARQOS",top)
        self.assertIn("FREQ_HZ 99999001",top)
        self.assertNotIn("FREQ_HZ 100000000",top)
        self.assertIn('X_INTERFACE_IGNORE = "TRUE"',top)
        self.assertIn(".resetn(operational_ok)",top)
        self.assertIn("AWUSER_WIDTH 1, ARUSER_WIDTH 1",top)
        self.assertIn("assign m_axi_awuser=1'b0",top)
        self.assertIn("assign m_axi_aruser=1'b0",top)
        self.assertIn("CONFIG.ASSOCIATED_RESET",t)
        self.assertIn("CONFIG.ASSOCIATED_BUSIF",t)
        self.assertIn("prevalidation_bd.tcl",t)
        self.assertIn("VALIDATION_RC=$validation_rc",t)
        self.assertIn("CMAKE_COMMAND:INTERNAL=", (ROOT/"scripts/m08_m085_native_boot_review.py").read_text())
        self.assertIn('"physical_release":False,"arm_enabled":False',
                      (ROOT/"scripts/m08_m085_native_boot_review.py").read_text())

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real RTL required")
    def test_native_fixed_top_elaborates(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe=Path(tmp)/"top"
            run(["iverilog","-g2012","-s","m08_m085_native_pspl_review_top","-o",exe,
                 *[ROOT/"rtl/m08"/s for s in review.RTL]])

    @unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real RTL required")
    def test_reset_observation_retains_fault(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            tb=d/"tb.sv"
            tb.write_text("""`timescale 1ns/1ps
module tb;
    reg clk=0, retention_resetn=0, ps_resetn=0;
    wire operational_resetn,seen,fault,startup_ready;
    wire startup_qualify=1'b0;
    always #5 clk=~clk;
    m08_m085_ps_reset_observe dut(.*);
    initial begin
        repeat(3)@(negedge clk);retention_resetn=1;
        repeat(4)@(negedge clk);
        if(operational_resetn||seen||fault)$fatal(1,"initial hold");
        ps_resetn=1;repeat(4)@(negedge clk);
        if(!operational_resetn||!seen||fault)$fatal(1,"initial release");
        // A pulse entirely between rising edges is captured by async assertion.
        #1;ps_resetn=0;#2;ps_resetn=1;
        repeat(5)@(negedge clk);
        if(operational_resetn||!seen||!fault)$fatal(1,"pulse not retained");
        repeat(20)@(negedge clk);
        if(operational_resetn||!fault)$fatal(1,"reopened");
        retention_resetn=0;ps_resetn=0;repeat(3)@(negedge clk);
        if(operational_resetn||seen||fault)$fatal(1,"reset initialization");
        retention_resetn=1;ps_resetn=1;repeat(4)@(negedge clk);
        if(!operational_resetn||!seen||fault)$fatal(1,"new synthetic cold");
        $display("M085_PS_RESET_OBSERVE_PASS");$finish;
    end
endmodule
""")
            exe=d/"sim"
            run(["iverilog","-g2012","-s","tb","-o",exe,
                 ROOT/"rtl/m08/m08_m085_ps_reset_observe.v",tb])
            self.assertIn("M085_PS_RESET_OBSERVE_PASS",run(["vvp",exe]))

    @unittest.skipUnless(shutil.which("cc"),"host C compiler required")
    def test_pmu_dispatch_patch_host_rejection(self):
        # Exact pinned-file hash is enforced in production; this small
        # synthetic dispatcher exercises the inserted real C guard.
        src=b"""#include <stdbool.h>
#include <stdint.h>
#include <assert.h>
#include <stdio.h>
typedef uint32_t u32;
typedef struct {u32 ipiMask;} PmMaster;
#define PM_API(x) (x)
#define PM_SET_CONFIGURATION 2U
#define PM_GET_API_VERSION 1U
#define PM_GET_CHIPID 24U
#define PM_SELF_SUSPEND 7U
#define IPI_PMU_0_IER_APU_MASK 1U
#define XST_PM_NO_ACCESS 2002U
static unsigned forwarded,denied;
static bool loaded;
static bool PmConfigObjectIsLoaded(void){return loaded;}
#define IPI_RESPONSE1(mask,status) do{assert((mask)!=0);assert((status)==2002U);denied++;}while(0)
void PmProcessRequest(PmMaster *const master, const u32 *pload)
{
    const uint32_t apiId = pload[0] & 0xffU;
	switch (apiId) {
	case PM_API(PM_SELF_SUSPEND):
        forwarded++;break;
    default:forwarded++;break;
    }
done:return;
}
int main(void){
    PmMaster apu={1},rpu={2};
    u32 a[6]={2};
    PmProcessRequest(&rpu,a);assert(denied==1 && !forwarded);
    a[0]=0x1000002;PmProcessRequest(&apu,a);assert(denied==2 && !forwarded);
    a[0]=2;PmProcessRequest(&apu,a);assert(forwarded==1);
    PmProcessRequest(&apu,a);assert(denied==3 && forwarded==1);
    loaded=true;
    for(unsigned i=0;i<256;i++){
        a[0]=i;PmProcessRequest(&apu,a);
    }
    assert(forwarded==3 && denied==257);
    a[0]=0x1000001;PmProcessRequest(&apu,a);assert(forwarded==4);
    a[0]=0x2000001;PmProcessRequest(&apu,a);assert(denied==258);
    puts("M085_PMU_PATCH_HOST_PASS");
}
"""
        # Do not patch a changed vendor file.
        with self.assertRaises(ValueError):
            pmu.patch_pm_core(src)
        digest=hashlib.sha1(b"blob "+str(len(src)).encode()+b"\0"+src).hexdigest()
        with patch.object(pmu,"PM_CORE_BLOB",digest):
            transformed=pmu.patch_pm_core(src)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);c=d/"test.c";c.write_bytes(transformed)
            exe=d/"test"
            run(["cc","-std=c11","-Wall","-Wextra","-Werror",c,"-o",exe])
            self.assertIn("M085_PMU_PATCH_HOST_PASS",run([exe]))
