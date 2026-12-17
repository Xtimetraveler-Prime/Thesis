"""Source projection, counter accounting, and actual Icarus parity."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_pl_profile as p

class PLSourceTests(unittest.TestCase):
    def test_projection(self):
        for n in p.PINS:
            s=p.project(n)
            for old,new in reversed(p.edits(n)):
                s=s.replace(new,old)
            self.assertEqual(s,p.original(n))
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"candidate"
            m=p.stage(out)
            self.assertFalse(m["physical_authorized"])
            with self.assertRaises(FileExistsError):p.stage(out)
            (out/"m08_option_b_accumulator.v").write_text("drift")
            with self.assertRaises(ValueError):p.original("m08_option_b_accumulator.v",out)

    def test_accounting(self):
        # Both geometries: frame-scoped neuron clear vs tick-scoped sums.
        def encoded(w):return f"{sum(x<<(32*i) for i,x in enumerate(w)):0248x}"
        for hidden,frame_groups in ((32,3),(1000,64)):
            with self.subTest(hidden=hidden):
                groups=26*frame_groups
                phases=[0]*18;events=[0]*12
                phases[1]=25;phases[2]=1;phases[3]=frame_groups
                for i in (5,13,14,15):phases[i]=groups
                phases[6]=groups*26
                events[11]=26
                if hidden==1000:events[6]=events[7]=groups
                words=[sum(phases),*phases,*events]
                metric=dict(cycles=sum(phases)-25,logical=0,backing=0,beats=0)
                self.assertEqual(p.decode(encoded(words),hidden,3,metric,0,0)["total_cycles"],sum(phases))
                # Preserve elapsed conservation in the phase mutations so
                # the semantic checks (not just total mismatch) reject them.
                for i in (0,2,4,6,14,15,16,19,20,23,25,26,27,30):
                    bad=words.copy();bad[i]+=1
                    if 1<=i<=18:bad[7]-=1
                    with self.subTest(i=i),self.assertRaises(ValueError):
                        p.decode(encoded(bad),hidden,3,metric,0,0)
                # Reproduce old incorrect expectation without changing total.
                bad=words.copy();delta=groups-frame_groups
                bad[4]+=delta;bad[7]-=delta
                with self.assertRaisesRegex(ValueError,"frame/tick/group conservation"):
                    p.decode(encoded(bad),hidden,3,metric,0,0)
        with self.assertRaises(ValueError):p.decode("x"*248,32,3,metric,0,0)

@unittest.skipUnless(shutil.which("iverilog") and shutil.which("vvp"),"actual Icarus required")
class PLRTLTests(unittest.TestCase):
    def test_counter(self):
        print(p.unit(),end="")
    def test_frames(self):
        for h in (32,1000):
            with self.subTest(hidden=h):
                result=p.compare(h)
                self.assertTrue(result["baseline_candidate_metrics_equal"])
                self.assertEqual(len(result["frames"]),3)
                print("M08_OPTION_B_PL_FRAME_PARITY_PASS",h)

if __name__=="__main__":unittest.main()
