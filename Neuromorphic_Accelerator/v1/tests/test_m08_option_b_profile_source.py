"""Verify source-only projection and synthetic private record checks."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_profile_source as p

class ProfileSourceTests(unittest.TestCase):
    def test_owner_projection(self):
        for hidden in (32,1000):
            new=p.owner_projection(hidden).decode()
            self.assertIn("APP_HIDDEN=="+str(hidden)+" && APP_TRACE==0",new)
            self.assertIn("nbp_timed_frame(&session",new)
            self.assertIn("APP_FRAME_BYTES NBP_FRAME_BYTES",new)
            self.assertIn("PROFILE_TIMING LINUX_KTIME_GET_RAW_NS frame_bytes=200",new)
            name,_,timed=p.OWNERS[hidden]
            back=new.replace('m08_option_b_profile.h',timed).replace(
                'nbp_timed_frame(','nb_timed_frame(').replace(
                'APP_FRAME_BYTES NBP_FRAME_BYTES','APP_FRAME_BYTES NB_TIMED_BYTES').replace(
                'M08_OPTION_B_PROFILE_TIMING LINUX_KTIME_GET_RAW_NS frame_bytes=200',
                'M08_OPTION_B_TIMING LINUX_KTIME_GET_RAW_NS frame_bytes=84')
            self.assertEqual(back,(p.ROOT/"kernel"/name).read_text())

    def test_capture(self):
        plain=[];profile=[]
        for i in range(1024):
            prefix=struct.pack("<17IQQ",i+1,0,*([1]*10),1,3,0,80,0,
                               100+20*i,109+20*i)
            plain.append(prefix)
            profile.append(prefix+struct.pack("<9Q9IQ",*([1]*9),*p.CALLS,2+2*sum(p.CALLS)))
        raw=b"".join(profile);baseline=b"".join(plain)
        result=p.review(raw,baseline)
        self.assertEqual(result["median_service_ns"],9)
        self.assertFalse(result["physical_acceptance"])
        self.assertEqual(len(result["frames"]),1024)
        for offset,value in ((0,3),(84,2),(156,1),(192,0),(200+68,1)):
            bad=bytearray(raw);bad[offset]=value
            with self.assertRaises(ValueError):
                p.review(bad,baseline)

if __name__=="__main__":
    unittest.main()
