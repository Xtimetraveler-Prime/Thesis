"""Native interface wrapper actual RTL simulation, not Vivado/board evidence."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import sys
from test_m08_application_host import RTLBackend,network,compare,fmt,host,ROOT,RTL

sys.path.insert(0,str(ROOT/"scripts"))
import m08_application_native_route as route

def fixture():
    s=(RTL/"tb_m08_application_host_rpc.sv").read_text()
    s=s.replace("tb_m08_application_host_rpc","tb_nps1_native_route")
    s=s.replace("64'h10000","64'h7fe00000").replace("SECURE_USER=16'h0040","SECURE_USER=16'h0080")
    for name in ("awid","arid","bid","rid"):
        s=s.replace("wire [0:0] m_axi_"+name,"wire [5:0] m_axi_"+name)
    s=s.replace("reg retention_resetn=0,resetn=0,startup_ready=1;",
        "reg retention_resetn=0,ps_resetn=0; wire resetn,startup_ready;\n"
        "    m08_m085_ps_reset_observe #(.EXPLICIT_STARTUP_QUALIFY(1)) reset_observer("
        ".clk(clk),.retention_resetn(retention_resetn),.ps_resetn(ps_resetn),"
        ".startup_qualify(startup_qualify),.startup_ready(startup_ready),.operational_resetn(resetn),.seen(),.fault());")
    a=s.index("    m08_application_hpm_control #(");b=s.index("    reg [2047:0] mem",a)
    s=s[:a]+"""    wire m_axi_awuser,m_axi_aruser;
    wire [3:0] s_axi_awcache=0,s_axi_arcache=0,s_axi_awqos=0,s_axi_arqos=0;
    m08_application_native_pspl_top #(.ENABLE_APPLICATION(ENABLE)) dut(.operational_ok(resetn),.*);
    reg bad_id=0;
"""+s[b:]
    s=s.replace("assign m_axi_rid=0;","assign m_axi_rid=bad_id?6'h20:6'd0;")
    s=s.replace("retention_resetn=0;resetn=0;startup_ready=1;","retention_resetn=0;ps_resetn=0;")
    s=s.replace("cycle;retention_resetn=1;cycle;","cycle;retention_resetn=1;ps_resetn=1;repeat(4)cycle;")
    s=s.replace("resetn=1;cycle;end","repeat(4)cycle;end")
    s=s.replace("@(negedge clk);reset;grant;","""@(negedge clk);reset;
        if(!ENABLE)begin
            qualify;
            write_word(SECURE,32'h4e504101,SECURE_USER,3'b001,16'hf,3);
            if(authority_live || active_generation || m_axi_arvalid || m_axi_awvalid)
                $fatal(1,"native default deny");
            $display("M08_APPLICATION_NATIVE_ROUTE_DENY_PASS");$finish;
        end
        // Incorrect APU origin and nonsecure qualification must be denied.
        write_word(SECURE+40'he0,32'h4d085101,16'h0040,3'b001,16'hf,3);
        write_word(SECURE+40'he0,32'h4d085101,SECURE_USER,3'b011,16'hf,3);
        grant;""")
    s=s.replace('                "Q":begin','''                "X":begin bad_id=1;$display("RPC OK");$fflush();end
                "Q":begin''')
    s=s.replace("if(m_axi_araddr<BASE","if(m_axi_aruser || m_axi_arprot!=0 || m_axi_araddr<BASE")
    s=s.replace("if(m_axi_awaddr<BASE","if(m_axi_awuser || m_axi_awprot!=0 || m_axi_awaddr<BASE")
    return s

class NativeRouteTests(unittest.TestCase):
    def compile(self,tmp,enable):
        self.assertTrue(shutil.which("iverilog") and shutil.which("vvp"))
        tb=Path(tmp)/"tb.sv";tb.write_text(fixture())
        exe=Path(tmp)/"sim"
        cmd=["iverilog","-g2012","-s","tb_nps1_native_route","-P",f"tb_nps1_native_route.ENABLE={enable}",
             "-o",str(exe),*[str(ROOT/n) for n in route.SOURCES],str(tb)]
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        return exe
    def test_full_native_interface_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            io=RTLBackend(self.compile(tmp,1))
            try:
                net=network(32);pixels=bytes((i*29)%256 for i in range(784))
                result=host.Runtime(io,net,fmt.Layout(32,8,True)).run(pixels,capture=True)
                compare(result,net,pixels,True)
                self.assertEqual(result.completed_commands,27)
                self.assertEqual(result.axi_bytes,125696)
                io.finish()
            finally:io.close()
        print("M08_APPLICATION_NATIVE_ROUTE_RTL_PASS updates=1092 commands=27 bytes=125696")
    def test_upper_response_id_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            io=RTLBackend(self.compile(tmp,1))
            try:
                runtime=host.Runtime(io,network(32),fmt.Layout(32,8,True))
                io.ok("X")
                with self.assertRaises((host.SessionError,RuntimeError)):
                    runtime.run(bytes(784))
                self.assertTrue(runtime.failed and io.terminal)
                self.assertEqual(io.launches,1)
            finally:io.close()
        print("M08_APPLICATION_NATIVE_ROUTE_UPPER_ID_PASS")
    def test_default_deny(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=subprocess.run(["vvp",str(self.compile(tmp,0))],capture_output=True,text=True,timeout=20)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            self.assertIn("M08_APPLICATION_NATIVE_ROUTE_DENY_PASS",r.stdout)
        print("M08_APPLICATION_NATIVE_ROUTE_DENY_PASS")
    def test_route_only_contract(self):
        t=(ROOT/route.SCRIPT).read_text()
        self.assertIn("CONFIG.ENABLE_APPLICATION 1",t)
        self.assertIn("route_design -jobs 1",t)
        self.assertNotIn("write_bitstream",t)
        self.assertNotIn("write_hw_platform",t)
        self.assertNotIn("open_hw_manager",t)
        self.assertIn("m08_application_resident_scheduler",t)
        with self.assertRaises(ValueError):route.verify_linux(b"not the reviewed archive")
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"result.txt";f.write_text("status=OFFLINE_NPS1_APPLICATION_ROUTE_ONLY\n")
            with self.assertRaises(ValueError):route.parse_route(f)
