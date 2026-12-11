"""Real host adapter code and v6 RTL commissioning trace. No physical proof."""
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_commission_capture as capture
import m08_paged_m06_lif_fixture as fixture
from test_m08_m085_staged_admission_route_top import SOURCES

C=r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "m08_m085_commission_adapter.h"
struct sim {
    struct m085_commission_adapter *a;
    unsigned mode,writes,reads,publishes,consumes,grant,count,op,slot,busy,stopped;
    unsigned expired;
};
static unsigned char input[M085_COMMISSION_POOL],pool[M085_COMMISSION_POOL],output[M085_COMMISSION_OUTPUT];
static int rd(void *p,unsigned off,m085_u32 *v) {
    struct sim *s=p;s->reads++;
    switch(off) {
    case 0:*v=M085_CAP;break;
    case 4:*v=s->mode==1?0:M085_ABI;break;
    case 8:*v=s->grant==2?0x82:s->grant==1?0x41:0x40;break;
    case 12:*v=0x0e;break;
    case 0x30:*v=s->op?(s->op<<6)|(s->busy?1:2):0;break;
    case 0x34:*v=s->count;break;
    default:return -1;
    }
    return 0;
}
static int wr(void *p,unsigned off,m085_u32 v) {
    struct sim *s=p;
    assert(s->a->session.ever_shared && s->a->prepared);
    assert(s->publishes==s->writes+2);
    s->writes++;
    if(!s->mode)printf("%03x%08x\n",off,v);
    if(s->mode==2 && s->writes==1)return -1;
    assert(!s->stopped);
    switch(off){
    case 0x10:assert(v==0x7fef0000);assert(!memcmp(pool,input,sizeof pool));break;
    case 0x14:assert(!v);break;
    case 0x18:assert(v==65536);break;
    case 0x1c:assert(v==1);break;
    case 0x20:if(v==1){assert(!s->grant);s->grant=1;}
              else{assert(v==2 && s->count==6);s->stopped=1;if(s->mode==5)return -1;}break;
    case 0x24:s->slot=v;break;
    case 0x28:assert(!v);break;
    case 0x2c:assert(s->grant==2 && !s->busy && v==s->count%3+1);
              assert(s->slot==(s->count<3?6U:0U));s->op=v;s->busy=1;break;
    default:return -1;
    }
    return 0;
}
static void publish(void *p){((struct sim *)p)->publishes++;}
static void consume(void *p){
    struct sim *s=p;assert(!s->busy && (s->count==3||s->count==6));
    s->consumes++;
    if(s->mode==4 && s->consumes==1)s->expired=1;
    if(s->mode==8 && s->consumes==3)s->expired=1;
}
static int expired(void *p){return ((struct sim *)p)->expired;}
static int pause_sim(void *p){
    struct sim *s=p;
    if(s->grant==1)s->grant=2;
    if(s->busy){
        if(s->mode==3){s->expired=1;return -1;}
        s->busy=0;s->count++;
        if(s->count==6)pool[0]^=0x55; /* synthetic write, NOT oracle */
    }
    return 0;
}
static const struct m085_commission_io io={rd,wr,publish,consume,expired,pause_sim};
static void one(unsigned mode){
    struct m085_commission_adapter a={.io=&io,.pool=pool,.input=input,.output=output,
        .pool_bytes=sizeof pool,.input_bytes=sizeof input,.output_bytes=sizeof output};
    struct sim s={.a=&a,.mode=mode};
    unsigned w;
    memset(pool,0,sizeof pool);memset(output,0,sizeof output);a.backend=&s;
    if(mode==6)a.output_bytes--;
    if(mode==7)a.input=pool+1;
    if(mode==9)s.expired=1;
    int rc=m085_commission_adapter_once(&a,mode==10?0:0xa4000000,4096,
        mode==11?0x7fee0000:M085_OBSERVED_BUS);
    if(!mode){
        assert(!rc && a.output_valid && a.session.state==M085_RETAIN_SUCCESS);
        assert(s.writes==24 && s.publishes==25 && s.consumes==3);
        assert(a.captured==2 && a.session.commands==6 && s.stopped);
        assert(!memcmp(output,input+1536,256));
        assert(!memcmp(output+256,pool,256));
        assert(!memcmp(output+512,pool,sizeof pool));
        assert(pool[0]!=(unsigned char)input[0]);
        assert(!memcmp(pool+256,input+256,sizeof pool-256));
    }else{
        assert(rc && !a.output_valid);
        if(mode==1||mode==6||mode==7||mode==9||mode==10||mode==11){
            assert(!s.writes && !a.session.ever_shared && a.session.state==M085_PREEXPOSURE_FAULT);
            assert(!a.prepared);
        }else assert(a.session.ever_shared && a.session.state==M085_RETAIN_FAULT);
        if(mode==2)assert(s.writes==1);
        if(mode==3)assert(s.writes==8);
        if(mode==4)assert(s.writes==14);
        if(mode==5||mode==8)assert(s.writes==24);
    }
    w=s.writes;
    assert(m085_commission_adapter_once(&a,0xa4000000,4096,M085_OBSERVED_BUS));
    assert(s.writes==w);
}
int main(void){
    unsigned i;for(i=0;i<sizeof input;i++)input[i]=(unsigned char)(i^0xA5U);
    for(i=0;i<=11;i++)one(i);
    return 0;
}
'''
def trace(d):
    c=d/"adapter.c";exe=d/"adapter";c.write_text(C)
    subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-I",str(ROOT/"kernel"),str(c),"-o",str(exe)],check=True)
    result=subprocess.run([str(exe)],check=True,capture_output=True,text=True,timeout=20)
    if len(result.stdout.splitlines())!=24:raise AssertionError(result.stdout)
    path=d/"trace.hex";path.write_text(result.stdout);return path

class CommissionTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"host C required")
    def test_adapter_real_c_and_negative_lifetime(self):
        with tempfile.TemporaryDirectory() as d:trace(Path(d))

    def test_build_only_scope_and_original_input(self):
        c=(ROOT/"kernel/m08_m085_commission_build_only.c").read_text()
        for term in ("readl(","writel(","dma_wmb()","dma_rmb()","ktime_compare(","return -EPERM;","static int __used"):
            self.assertIn(term,c)
        for term in ("module_platform_driver","platform_driver_register","dma_free_coherent","dma_alloc_coherent","EXPORT_SYMBOL","remap_pfn_range"):
            self.assertNotIn(term,c)
        image=capture.commissioning_input()
        self.assertEqual(len(image),65536)
        self.assertEqual(image[:1792],capture.input_image()[:1792])
        self.assertNotEqual(image[1792:],bytes(65536-1792))
        for bad in (b"",image,bytes(capture.OUTPUT)):
            with self.assertRaises(ValueError):capture.review(bad)

    @unittest.skipUnless(shutil.which("cc") and shutil.which("iverilog") and shutil.which("vvp"),"real C and RTL required")
    def test_commission_v6_trace_and_saved_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);ctrace=trace(d)
            tb=(RTL/"tb_m08_m085_fixed_managed_neural.sv").read_text()
            tb=tb.replace("m08_m085_fixed_managed_neural_candidate #(\n        .GUARD_WAIT_CYCLES(4096),.AXI_STALL_CYCLES(48),\n        .HOST_WAIT_CYCLES(16),.ENABLE_RETAINED_SOURCE(ENABLE),.POOL_BUS_BASE(64'h7fef0000)\n    ) dut(","m08_m085_staged_admission_pspl_route_top dut(")
            tb=tb.replace("dut.lease_active","dut.accel.lease_active").replace("dut.neural.","dut.accel.neural.")
            tb=tb.replace("    task write_axil;",r"""
    reg [43:0] c_trace[0:23];
    integer c_index=0, snap_fd, snap_word, snap_slot;
    reg [2047:0] trace_path,snap_path;
    task write_axil;""")
            tb=tb.replace("            s_axi_awaddr=addr;s_axi_awvalid=1;",r"""
            if(c_index>=24 || c_trace[c_index]!=={addr,data})
                $fatal(1,"commission C/RTL command divergence %0d",c_index);
            c_index=c_index+1;
            s_axi_awaddr=addr;s_axi_awvalid=1;""")
            tb=tb.replace("        load_page_sources();",r"""
        if(!$value$plusargs("ctrace=%s",trace_path) || !$value$plusargs("snap=%s",snap_path))
            $fatal(1,"missing commission paths");
        $readmemh(trace_path,c_trace);
        snap_fd=$fopen(snap_path,"w");
        if(!snap_fd)$fatal(1,"capture open failed");
        load_page_sources();""")
            start=tb.index("              setup_edges();",tb.index('if(case_id!=0)$fatal'))
            end=tb.index("\n          end",start)
            tb=tb[:start]+r"""              setup_edges();
              for(snap_word=0;snap_word<64;snap_word=snap_word+1)
                  $fwrite(snap_fd,"%08x\n",synthetic_ddr[6][snap_word*32+:32]);
              run_neural_page(0,0);
              for(snap_word=0;snap_word<64;snap_word=snap_word+1)
                  $fwrite(snap_fd,"%08x\n",synthetic_ddr[0][snap_word*32+:32]);
              if(checked_current!=6 || checked_v!=6 || checked_spike!=6 || checked_syn!=6 ||
                 neural_completed_neurons!=6 || neural_completed_pages!=1 ||
                 work_completed_commands!=6 || work_busy || work_fault ||
                 axi_bytes_completed_in_simulation!=1536 ||
                 ar_seen!=4 || aw_seen!=2 || r_seen!=64 || w_seen!=32 || b_seen!=2)
                  $fatal(1,"commission transport or oracle count");
              if(source_observer_counts!=={32'd2,32'd32,32'd2,32'd4,32'd64} ||
                 source_observer_fault || !source_observer_quiet || retained_fault)
                  $fatal(1,"commission observer drift");
              write_axil(12'h020,32'd2);
              repeat(160)begin @(posedge clk);#1;end
              if(lease_sealed || lease_granted || !retained_closed || retained_busy ||
                 !source_observer_quiet || work_completed_commands!=6 || c_index!=24)
                  $fatal(1,"commission STOP or trace invalid");
              for(snap_slot=0;snap_slot<7;snap_slot=snap_slot+1)
                  for(snap_word=0;snap_word<64;snap_word=snap_word+1)
                      $fwrite(snap_fd,"%08x\n",synthetic_ddr[snap_slot][snap_word*32+:32]);
              $fclose(snap_fd);
              $display("M085_COMMISSION_V6_24_WRITES_24_ORACLE_PASS");"""+tb[end:]
            self.assertIn("m08_m085_staged_admission_pspl_route_top dut(",tb)
            tbpath=d/"tb.sv";tbpath.write_text(tb);exe=d/"sim"
            comp=subprocess.run(["iverilog","-g2012","-s","tb_m08_m085_fixed_managed_neural","-o",str(exe),*[str(p) for p in SOURCES],str(tbpath)],capture_output=True,text=True,timeout=90)
            self.assertEqual(comp.returncode,0,comp.stdout+comp.stderr)
            self.assertEqual(comp.stderr.strip(),"")
            plus=[]
            for name,words in [("golden",fixture.golden_words()),("edge",fixture.edge_words())]+[(f"page{i}",fixture.neural_words(i)) for i in range(6)]:
                path=d/(name+".hex");fixture.write_hex(path,words);plus.append(f"+{name}={path}")
            snap=d/"snapshot.hex"
            run=subprocess.run(["vvp",str(exe),"+CASE=0",f"+ctrace={ctrace}",f"+snap={snap}",*plus],capture_output=True,text=True,timeout=120)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn("M085_COMMISSION_V6_24_WRITES_24_ORACLE_PASS",run.stdout)
            words=[int(v,16) for v in snap.read_text().splitlines()]
            self.assertEqual(len(words),9*64)
            # Existing RTL testbench models only seven slots. Sentinel tail
            # is supplied unchanged here to exercise the offline reviewer;
            # physical tail integrity is NOT established by this simulation.
            data=struct.pack("<576I",*words)+capture.commissioning_input()[1792:]
            result=capture.review(data)
            self.assertEqual(result["comparisons"],24)
            self.assertFalse(result["physical_ddr_verified"])
            for offset in (0,256,512+256,512+1792, len(data)-1):
                bad=bytearray(data);bad[offset]^=1
                with self.subTest(offset=offset),self.assertRaises(ValueError):capture.review(bytes(bad))
