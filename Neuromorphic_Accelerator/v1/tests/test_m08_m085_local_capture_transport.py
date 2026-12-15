"""Real Icarus exercises immutable seven-slot request containment."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RTL=ROOT/"rtl/m08"
@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"real Icarus required")
class LocalCaptureTransportTests(unittest.TestCase):
    def run_cases(self,cases,params=()):
        top="tb_m08_m085_axi_bounded_page"
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/"sim"
            tb=Path(d)/(top+".sv")
            original=(RTL/(top+".sv")).read_text()
            new=original.replace("m08_m085_axi128_bounded_page_engine #(","m08_m085_axi128_local_capture_engine #(")
            new=new.replace("            default:$fatal", r"""            27: begin
                start(0); take_ar;
                for(i=0;i<16;i=i+1)read_beat(i,i==15);
                #1;check(done && read_complete && read_page===original,"first page valid");
                tick; start(0);
                check(read_page===2048'd0,"old read cleared on new accepted request");
                take_ar;
                for(i=0;i<16;i=i+1)begin
                    m_axi_rvalid=1; m_axi_rdata=~word(i); m_axi_rlast=(i==15);
                    tick; m_axi_rvalid=0;
                    if(i!=15)check(read_page===2048'd0 && !read_complete,"partial data never published");
                end
                #1;check(done && read_complete && read_page===~original,"all sixteen new beats overwrite stale data");
                tick;owner_lease_active=0;tick;
                check(poisoned && read_page===2048'd0 && !read_complete,"fault clears validity after useful read");
                no_rearm;
            end
            28: begin
                start(1); req_write_page=~original; tick;take_aw;
                for(i=0;i<16;i=i+1)begin
                    req_write_page={2048{1'b0}} ^ (original << i);
                    tick; write_beat(i);
                end
                req_write_page=0;tick;write_response;
                check(done && !poisoned && completed_axi_bytes==256,"write survives mutable private inputs");
            end
            default:$fatal""")
            self.assertIn("28: begin",new)
            tb.write_text(new)
            r=subprocess.run(["iverilog","-g2012","-s",top,*params,"-o",str(exe),
                str(RTL/"m08_m085_axi128_local_capture_engine.v"),
                str(RTL/"m08_m085_axi_retained_observer.v"),str(tb)],
                capture_output=True,text=True,timeout=45)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            for case in cases:
                with self.subTest(case=case,params=params):
                    r=subprocess.run(["vvp",str(exe),f"+CASE={case}"],capture_output=True,text=True,timeout=15)
                    self.assertEqual(r.returncode,0,r.stdout+r.stderr)
                    self.assertIn(f"M085_BOUNDED_PAGE_RTL_PASS case={case}",r.stdout)
    def test_legal_and_interrupted_bursts(self):
        self.run_cases([i for i in range(18) if i!=15]+[26,27,28])
    def test_outside_seven_slots(self):
        self.run_cases([18,19,20,21,22,23,25])
    def test_invalid_base_and_disabled(self):
        for base in ("0","32'h12340100","32'h80000000","64'h100000000"):
            self.run_cases([24],[f"-Ptb_m08_m085_axi_bounded_page.BASE={base}"])
        self.run_cases([15],["-Ptb_m08_m085_axi_bounded_page.ENABLE=0"])
