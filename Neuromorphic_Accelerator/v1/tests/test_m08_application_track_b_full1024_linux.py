"""Full population source/boot admission tests, no vendor compile or board."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_full1024_linux as f


class Full1024Tests(unittest.TestCase):
    def test_population_header_exact_delta(self):
        pixels=bytes((i%251 for i in range(802816)))
        original=("#define APP_HIDDEN 1000U\n#define APP_LANES 8U\n#define APP_TRACE 0U\n"
            "#define APP_FRAMES 3U\n"+f.prep.array("app_input_weights","na_s32",[1,-2,3])+
            f.prep.array("app_pixels","na_u8",pixels[:2352])+"#endif\n").encode()
        with patch.multiple(f.n,HEADER_SHA=f.q.sha(original),SELECTED_SHA=f.q.sha(pixels[:2352])),patch.object(f.b,"POOL_SHA",f.q.sha(pixels)):
            changed=f.population_header(original,pixels)
            expected=original.replace(b"APP_FRAMES 3U",b"APP_FRAMES 1024U").replace(
                f.prep.array("app_pixels","na_u8",pixels[:2352]).encode(),f.prep.array("app_pixels","na_u8",pixels).encode())
            self.assertEqual(changed,expected)
            for a,b in ((original+b"x",pixels),(original,pixels[:-1]),(original,b"x"+pixels[1:])):
                with self.assertRaises(ValueError):f.population_header(a,b)

    def test_population_record(self):
        old=dict(header_sha256=f.n.HEADER_SHA,first=0,frames=3,hidden=1000,lanes=8,
                 trace=False,window=97536,pool_sha256=f.b.POOL_SHA,
                 effective_weights_sha256=f.b.WEIGHT_SHA,physical_authorized=False)
        result=f.population_record(old,b"header",b"pixels")
        self.assertEqual(result["frames"],1024)
        self.assertFalse(result["physical_authorized"])
        for k,v in (("frames",1),("trace",True),("first",1),("physical_authorized",True),("header_sha256","0"*64)):
            with self.assertRaises(ValueError):f.population_record(dict(old,**{k:v}),b"header",b"pixels")

    def test_population_extents(self):
        p=f.plan_population()
        self.assertEqual(p["memory"]["capture_bytes"],86016)
        self.assertEqual(p["memory"]["pixel_bytes"],802816)
        self.assertEqual((p["commands"],p["ticks"],p["neuron_updates"]),(27648,26624,26890240))
        self.assertEqual(p["counters"]["axi_bytes"],2729705472)
        self.assertLess(p["counters"]["axi_bytes"],2**32)
        self.assertTrue(p["final_trace_separate_session"])
        self.assertFalse(p["physical_authorized"])

    def test_exact_original_before_archive_parse(self):
        with patch.object(f.q,"records") as records:
            with self.assertRaisesRegex(ValueError,"^not accepted accepted three-image physical original$"):
                f.accepted(b"bad",b"bad","rev")
            records.assert_not_called()


if __name__=="__main__":unittest.main()
