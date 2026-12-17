"""Source projection, actual portable C callbacks, independent capture reviewer."""
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import m08_option_b_guarded_owner as p

def fixture(hidden):
    groups = 26*((hidden+15)//16+1)
    logical = 25*((hidden+15)//16)+hidden
    w = [0]*31
    for i,v in {1:20,2:25,3:1,4:groups//26,6:groups,10:logical,14:groups,
                15:groups,16:groups,19:logical,21:logical,23:logical,27:logical,
                28:25,29:hidden,30:26}.items():
        w[i] = v
    if hidden == 1000:
        w[11] = logical
        w[25] = w[26] = logical+groups
    w[0] = sum(w[1:19])
    pixels = (bytes([255])+bytes(783))*1024
    records, base = [], []
    for i in range(1024):
        prefix = struct.pack("<17IQQ",i+1,0,*([1]*10),1,logical,0,16*logical,0,
                             100+20*i,110+20*i)
        base.append(prefix)
        records.append(prefix+struct.pack("<10Q10IQ33I",*([1]*10),*p.CALLS,
                                          2+2*sum(p.CALLS),p.ABI,i+1,*w))
    return b"".join(records),b"".join(base),pixels

class GuardedOwnerTests(unittest.TestCase):
    def test_projection_and_actual_c(self):
        for hidden in (32,1000):
            d = p.sources(hidden)
            owner = d["m08_option_b_guarded_owner.c"].decode()
            self.assertIn("APP_HIDDEN=="+str(hidden)+" && APP_TRACE==0",owner)
            self.assertIn('name="option_b_profile_capture_v2"',owner)
            self.assertIn("off<0x200",owner)
            self.assertIn("capture+i*APP_FRAME_BYTES,APP_FRAME_BYTES,&meter,NULL",owner)
            self.assertIn("if(off!=0x20&&off!=0x24&&off!=0x30&&off!=0x7c)",owner)
            self.assertIn("if(rc){app_quarantine(NULL);memset(capture,0,sizeof(capture));}",owner)
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp)/"candidate"
            p.stage(32,candidate)
            exe = Path(tmp)/"test"
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic","-O2",
                            "-I",str(candidate),"-I",str(ROOT/"tests"),
                            str(ROOT/"tests/m08_option_b_guarded_owner_test.c"),"-o",str(exe)],
                           check=True,timeout=30)
            r = subprocess.run([str(exe)],check=True,capture_output=True,text=True,timeout=30)
            self.assertIn("M08_OPTION_B_GUARDED_OWNER_C_PASS geometries=2 frames=4 negatives=20",r.stdout)
            print(r.stdout,end="")

    def test_population_reviewer(self):
        for hidden in (32,1000):
            raw,base,pixels = fixture(hidden)
            r = p.review(raw,base,pixels,hidden)
            self.assertEqual(len(r["frames"]),1024)
            self.assertEqual(r["median_service_ns"],10)
            self.assertFalse(r["physical_acceptance"])
            # ABI, epoch, cycle total, external event, AXI, bank, trace,
            # numeric prefix, timestamp, call count, sample count.
            for off in (212,216,220,220+4*28,220+4*21,220+4*25,220+4*17,
                        0,68,164,204,344+216):
                bad = bytearray(raw)
                bad[off] ^= 1
                with self.assertRaises(ValueError):
                    p.review(bad,base,pixels,hidden)
            for a,b,c in ((raw[:-1],base,pixels),(raw,base[:-1],pixels),(raw,base,pixels[:-1])):
                with self.assertRaises(ValueError):
                    p.review(a,b,c,hidden)
            with self.assertRaises(ValueError):
                p.review(raw,base,bytes(len(pixels)),hidden)

if __name__ == "__main__":
    unittest.main()
