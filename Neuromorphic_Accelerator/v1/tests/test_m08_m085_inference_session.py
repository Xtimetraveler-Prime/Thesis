"""Real C orchestration and independent Icarus write-trace/saved-page replay.
No production MMIO adapter; synthetic callback state is not physical proof.
"""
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
import m08_m085_inference_capture as capture
import m08_paged_m06_lif_fixture as fixture
from test_m08_m085_fixed_managed_neural import SOURCES

C=r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "m08_m085_inference_session.h"
struct sim {
    unsigned mode, trace, writes, prepares, ticks, captures, grant, count, op;
    unsigned slot, tick, busy, stopped, paused;
    struct m085_session *session;
};
static int rd(void *p,unsigned a,m085_u32 *v) {
    struct sim *s=p;
    switch(a) {
    case 0: *v=M085_CAP; break;
    case 4: *v=s->mode==1?0x10001:M085_ABI; break;
    case 8: *v=s->grant==2?0x82:s->grant==1?0x41:0x40;
            if(s->mode==6 && s->count==3) *v=0x247;
            break;
    case 12: *v=s->mode==2?0x0c:0x0e; break;
    case 0x30: *v=s->op?(s->op<<6)|(s->busy?1U:2U):0; break;
    case 0x34: *v=s->mode==5 && s->count==1?3:s->count; break;
    default: return -1;
    }
    return 0;
}
static int wr(void *p,unsigned a,m085_u32 v) {
    struct sim *s=p;
    assert(s->session->ever_shared);
    s->writes++;
    if(s->trace) printf("%03x%08x\n",a,v);
    if(s->mode==3 && s->writes==1) return -1;
    assert(!s->stopped);
    switch(a) {
    case 0x10: assert(v==0x7fef0000); break;
    case 0x14: assert(v==0); break;
    case 0x18: assert(v==65536); break;
    case 0x1c: assert(v==1); break;
    case 0x20: if(v==1) { assert(!s->grant); s->grant=1; }
               else { assert(v==2 && s->count==75); s->stopped=1;
                      if(s->mode==8) return -1; }
               break;
    case 0x24: s->slot=v; break;
    case 0x28: s->tick=v; break;
    case 0x2c: assert(s->grant==2 && !s->busy && v==s->count%3+1);
               assert(s->slot==(s->count<3?6:(s->count/3-1)%6));
               assert(s->tick==(v==2||s->count<3?0:(s->count/3-1)/6));
               s->op=v;s->busy=1;
               break;
    default: return -1;
    }
    return 0;
}
static int prep(void *p) {
    struct sim *s=p;assert(!s->session->ever_shared);s->prepares++;return s->mode==9?-1:0;
}
static int tick(void *p,unsigned slot,unsigned t) {
    struct sim *s=p;
    assert(s->session->ever_shared && !s->busy);
    assert(slot==(s->ticks==0?6:(s->ticks-1)%6));
    assert(t==(s->ticks==0?0:(s->ticks-1)/6));
    s->ticks++;return 0;
}
static int snap(void *p,unsigned index,unsigned slot,unsigned t) {
    struct sim *s=p;
    assert(!s->busy && s->count==3*(index+1) && s->op==3);
    assert(index==s->captures && slot==s->slot && t==s->tick);
    if(s->mode==7) return -1;
    s->captures++;return 0;
}
static int pause_sim(void *p) {
    struct sim *s=p;s->paused++;
    if(s->grant==1) s->grant=2;
    if(s->busy && s->mode!=4) {s->busy=0;s->count++;}
    return 0;
}
static const struct m085_session_ops ops={rd,wr,prep,tick,snap,pause_sim};
static void one(unsigned mode) {
    struct m085_session session={0};
    struct sim s={.mode=mode,.trace=mode==0,.session=&session};
    int rc=m085_inference_once(&session,&ops,&s,mode==10?0x7fee0000:M085_OBSERVED_BUS,65536,1);
    unsigned writes=s.writes;
    if(!mode) {
        assert(!rc && session.state==M085_RETAIN_SUCCESS && session.ever_shared);
        assert(s.writes==231 && s.prepares==1 && s.ticks==25 && s.captures==25 && s.stopped);
        assert(session.commands==75 && session.captures==25);
    } else {
        assert(rc);
        if(mode==1||mode==2||mode==9||mode==10)
            assert(!session.ever_shared && !s.writes && session.state==M085_PREEXPOSURE_FAULT);
        else
            assert(session.ever_shared && session.state==M085_RETAIN_FAULT);
        if(mode==4) assert(s.paused==M085_POLL_LIMIT+1 && s.writes==8);
        if(mode==3) assert(s.writes==1);
    }
    assert(m085_inference_once(&session,&ops,&s,M085_OBSERVED_BUS,65536,1));
    assert(s.writes==writes); /* no regrant, including pre-exposure failure */
}
int main(void) {
    unsigned i;
    for(i=0;i<=10;i++) one(i);
    return 0;
}
'''

def c_trace(directory):
    src=directory/"session.c"
    exe=directory/"session"
    src.write_text(C)
    subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-I",str(ROOT/"kernel"),
                    str(src),"-o",str(exe)],check=True)
    result=subprocess.run([str(exe)],capture_output=True,text=True,check=True,timeout=20)
    trace=result.stdout.splitlines()
    if len(trace)!=231:
        raise AssertionError("wrong real C write count")
    path=directory/"trace.hex"
    path.write_text(result.stdout)
    return path

class InferenceSessionTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("cc"),"real host C required")
    def test_c_session_and_failure_lifetime(self):
        with tempfile.TemporaryDirectory() as tmp:
            c_trace(Path(tmp))

    def test_input_only_pack(self):
        image=capture.input_image()
        self.assertEqual(len(image),65536)
        for n in range(6):
            w=struct.unpack_from("<64I",image,n*256)
            self.assertTrue(fixture.audit_page(w,n,0))
        self.assertEqual(struct.unpack_from("<64I",image,1536),fixture.edge_words())
        self.assertEqual(image[1792:],bytes(65536-1792))
        for bad in (b"",image,bytes(25*256)):
            with self.assertRaises(ValueError):capture.review(bad)

    @unittest.skipUnless(shutil.which("cc") and shutil.which("iverilog") and shutil.which("vvp"),
                         "real C and Icarus required")
    def test_c_write_trace_and_actual_rtl_saved_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            trace=c_trace(d)
            tb=d/"tb_trace.sv"
            original=(RTL/"tb_m08_m085_fixed_managed_neural.sv").read_text()
            # Instrument only the temporary testbench; no oracle loaded into DDR.
            original=original.replace("    task write_axil;",r'''
    reg [43:0] c_trace[0:230];
    integer c_index=0, snap_fd, snap_word;
    reg [2047:0] trace_path, snap_path;
    task write_axil;''')
            original=original.replace("            s_axi_awaddr=addr;s_axi_awvalid=1;",
                r'''            if(c_index>=231 || c_trace[c_index]!=={addr,data})
                $fatal(1,"real C sequence differs from RTL accepted write index=%0d",c_index);
            c_index=c_index+1;
            s_axi_awaddr=addr;s_axi_awvalid=1;''')
            original=original.replace("        load_page_sources();",r'''
        if(!$value$plusargs("ctrace=%s",trace_path) || !$value$plusargs("snap=%s",snap_path))
            $fatal(1,"missing trace/capture path");
        $readmemh(trace_path,c_trace);
        snap_fd=$fopen(snap_path,"w");
        if(!snap_fd)$fatal(1,"capture open failed");
        load_page_sources();''')
            original=original.replace('            $display("M08_5_M6EG_SEVENTH_SLOT_FIVE_EDGE_BOOTSTRAP_PASS");',
                r'''            for(snap_word=0;snap_word<64;snap_word=snap_word+1)
                $fwrite(snap_fd,"%08x\n",synthetic_ddr[6][snap_word*32+:32]);
            $display("M08_5_M6EG_SEVENTH_SLOT_FIVE_EDGE_BOOTSTRAP_PASS");''')
            original=original.replace('            $display("M08_5_AXIDDR_REAL_SIGNED16_PAGE_PASS tick=%0d slot=%0d",tick,slot);',
                r'''            for(snap_word=0;snap_word<64;snap_word=snap_word+1)
                $fwrite(snap_fd,"%08x\n",synthetic_ddr[slot][snap_word*32+:32]);
            $display("M08_5_AXIDDR_REAL_SIGNED16_PAGE_PASS tick=%0d slot=%0d",tick,slot);''')
            original=original.replace('              $display("M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS");',
                r'''              if(c_index!=231)$fatal(1,"C trace not exhausted");
              $fclose(snap_fd);
              $display("M085_C_TRACE_231_WRITES_25_SAVED_PAGES_PASS");
              $display("M085_RETAINED_MANAGED_75_COMMANDS_512_ORACLE_PASS");''')
            tb.write_text(original)
            exe=d/"run.vvp"
            build=subprocess.run(["iverilog","-g2012","-s","tb_m08_m085_fixed_managed_neural",
                                  "-o",str(exe),*[str(p) for p in SOURCES[:-1]],str(tb)],
                                  capture_output=True,text=True,timeout=90)
            self.assertEqual(build.returncode,0,build.stdout+build.stderr)
            self.assertEqual(build.stderr.strip(),"")
            plus=[]
            for name,words in [("golden",fixture.golden_words()),("edge",fixture.edge_words())]+[
                    (f"page{i}",fixture.neural_words(i)) for i in range(6)]:
                path=d/(name+".hex")
                fixture.write_hex(path,words)
                plus.append(f"+{name}={path}")
            snap=d/"snapshot.hex"
            run=subprocess.run(["vvp",str(exe),"+CASE=0",f"+ctrace={trace}",f"+snap={snap}",*plus],
                               capture_output=True,text=True,timeout=120)
            self.assertEqual(run.returncode,0,run.stdout+run.stderr)
            self.assertIn("M085_C_TRACE_231_WRITES_25_SAVED_PAGES_PASS",run.stdout)
            words=[int(x,16) for x in snap.read_text().splitlines()]
            self.assertEqual(len(words),25*64)
            data=struct.pack("<1600I",*words)
            result=capture.review(data)
            self.assertEqual(result["comparisons"],512)
            self.assertFalse(result["physical_ddr_verified"])
            for offset in (0,256,256+8*4,256+9*4,256+63*4,24*256+4):
                bad=bytearray(data);bad[offset]^=1
                with self.subTest(offset=offset),self.assertRaises(ValueError):
                    capture.review(bytes(bad))
