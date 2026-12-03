"""Actual Tcl structural gate and independent numeric oracle; no hardware."""
from pathlib import Path
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_m085_test3_pack as pack
import m08_m085_test3_uart_review as review
import m08_m085_qualified_uart_review as qualified
import m08_m085_deny_uart_review as boot
import m08_m085_commission_capture as capture
import m08_paged_m06_lif_fixture as fixture

def transcript(transient=True):
    # Synthetic numerical fixture only; never submitted as owner evidence.
    init=capture.commissioning_input()
    w=list(struct.unpack("<64I",init[:256]))
    gold=fixture.golden_words()
    for n in range(6):
        b=n*10
        w[b+4],w[b],w[b+8],w[b+9]=gold[4*n],gold[4*n+1],gold[4*n+2]&1,gold[4*n+3]
    neural=struct.pack("<64I",*w)
    data=init[1536:1792]+neural+neural+init[256:]
    lines=[boot.STAGE,boot.FINAL]
    lines+=["M085_PS %08x %08x mask=%08x expected=%08x"%(a,v,m,v) for a,m,v in boot.ps_expected()]
    lines += [boot.HANDOFF,"M085 HP0 XMPU3 ctrl=00000008 poison=00100000 lock=00000001 isr=00000000",boot.LOCKED,boot.NS]
    for prefix,mask,value in qualified.expected_events()[:-3]:
        line=prefix if mask is None else prefix+"%08x"%value
        lines.append(line)
        if prefix=="M085_CSR_PROBE EL3_BOOT PASS status=00000040; ARM disabled":lines.append(review.READY)
    lines += ["M085_TEST3 PMU_SEAL seq=1 state=1","M085_TEST3 STATUS 00000040 seq=3",
              "M085_TEST3 OP 1 rc=0 state=1 seq=5","M085_TEST3 ARM_WRITE a4001000 00000001 seq=15",
              "M085_TEST3 STATUS 0000004b seq=19","M085_TEST3 OP 3 rc=0 state=2 seq=25"]
    if transient:lines.append("M085_TEST3 STATUS 0000006b seq=27")
    lines += ["M085_TEST3 STATUS 00000073 seq=29",review.OWNER,boot.INIT,review.BEGIN]
    lines += [data[i:i+64].hex() for i in range(0,len(data),64)]
    lines += [review.END,boot.IDLE]
    return ("\r\n".join(lines)+"\r\n").encode(),data

class Test3PackTests(unittest.TestCase):
    def test_real_oracle_and_transient_optional(self):
        for transient in (True,False):
            raw,data=transcript(transient)
            result,actual=review.review(raw)
            self.assertEqual(actual,data)
            self.assertEqual(result["numerical_review"]["comparisons"],24)
            self.assertEqual(result["expected_axi_read_bytes"],1024)
            self.assertIs(result["physical_ddr_verified"],False)

    def test_reject_capture_and_provider_mutations(self):
        raw,data=transcript()
        bad=bytearray(data);bad[-1]^=1
        old_row=data[-64:].hex().encode();new_row=bytes(bad[-64:]).hex().encode()
        mutations=[raw.replace(b"seq=1 state=1",b"seq=2 state=1"),
                   raw.replace(b"seq=19",b"seq=15"),raw.replace(b"00000073 seq=29",b"00000046 seq=29"),
                   raw.replace(b"rc=0 state=5",b"rc=-1 state=6"),
                   raw.replace(b"M085_CAPTURE_END",b"M085_CAPTURE_UNAVAILABLE"),
                   raw.replace(old_row,new_row),raw+b"M085_TEST3 LIVE_FAILED state=5 seq=30\n",
                   raw.replace(b"M085_CSR_READ_VALUE a40010f0 4d08c000",b"M085_CSR_READ_VALUE a40010f0 4d086408",1)]
        for i,value in enumerate(mutations):
            with self.subTest(i=i),self.assertRaises(ValueError):review.review(value)

    @unittest.skipUnless(shutil.which("tclsh"),"actual Tcl required")
    def test_real_tcl_gate(self):
        old=(ROOT/pack.OLD_GATE).read_bytes()
        gate=pack.boot_gate(old)+(ROOT/pack.GATE).read_text()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);script=root/"gate.tcl";uart=root/"uart"
            script.write_text(gate+'\nset f [open [lindex $argv 0] rb];set text [read $f];close $f\nm085_test3_accept $text\nputs PASS\n')
            raw,_=transcript()
            for i,value in enumerate((raw,transcript(False)[0],raw.replace(b"seq=19",b"seq=15"),
                                      raw.replace(b"M085_CAPTURE_END",b"M085_CAPTURE_UNAVAILABLE"),
                                      raw.replace(b"rc=0 state=5",b"rc=-1 state=6"))):
                uart.write_bytes(value)
                p=subprocess.run(["tclsh",str(script),str(uart)],capture_output=True,timeout=10)
                self.assertEqual(p.returncode==0,i<2,p.stderr)
                if i<2:self.assertEqual(p.stdout,b"PASS\n")

    def test_exact_native_false_negative_not_general_recovery(self):
        with self.assertRaises(ValueError):pack.native_records(b"not exact",pack.NATIVE_REV)
        self.assertEqual(pack.DDR_BYTES,5423868+4096)
        self.assertEqual(pack.LOADS[1][0],0xf000)
        self.assertFalse(hasattr(pack,"physical"))

    def test_changed_payloads_only_and_runner_anchors(self):
        old_gate=(ROOT/pack.OLD_GATE).read_bytes()
        new_gate=(ROOT/pack.GATE).read_bytes()
        old_rows={n:{"name":n,"bytes":10,"sha256":str(i)*64} for i,n in enumerate(
            ("pmufw.elf","bl31_load0.bin","bl31_load1.bin"),1)}
        old_rows["bl31_load0.bin"]["address"]=0x1000
        old_rows["bl31_load1.bin"]["address"]=0xe000
        new_rows={n:dict(v,bytes=20,sha256=str(i)*64) for i,(n,v) in enumerate(old_rows.items(),4)}
        new_rows["bl31_load1.bin"]["address"]=0xf000
        raw=("# M08.5 first volatile deny-only diagnostic, XSDB 2025.2.\n"
             "# No stock flash writes, no PL CSR access, no inference authorization.\n"+
             old_gate.decode().rstrip()+"\nproc m085_run {} {\n"+
             "\n".join("%s %d %s"%(n,v["bytes"],v["sha256"]) for n,v in old_rows.items())+
             '\nbl31_load1.bin 0x0000e000\nmwr -bypass-cache-sync 0xfffe9e80 0x4d303835\n'
             '    set end [expr {[clock milliseconds]+90000}]\n'
             '    error "Linux idle markers not observed before host timeout"\n}\n').encode()
        with patch.object(pack.q,"derive",return_value=raw):
            new=pack.derive_runner(b"",b"",old_gate,new_gate,old_rows,new_rows)
        self.assertIn(b"bl31_load1.bin 0x0000f000",new)
        self.assertIn(b"m085_test3_accept $text",new)
        self.assertEqual(new.count(b"mwr -bypass-cache-sync 0xfffe9e80 0x4d303835"),1)
        self.assertNotIn(b"Linux idle markers not observed before host timeout",new)
        for row in old_rows.values():self.assertNotIn(row["sha256"].encode(),new)
