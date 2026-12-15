"""Selected final trace source-only tests; synthetic fixtures are not owner evidence."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import struct

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_selected_trace_linux as s


class SelectedTraceTests(unittest.TestCase):
    def test_header_two_independent_derivations_and_faults(self):
        pixels=bytes(i%251 for i in range(802816))
        chosen=pixels[-784:]
        prefix="#define APP_HIDDEN 1000U\n#define APP_LANES 8U\n"
        common=s.prep.array("app_input_weights","na_s32",[1,-2,3])
        def header(trace,frames,p):
            return (prefix+f"#define APP_TRACE {trace}U\n#define APP_FRAMES {frames}U\n"+common+
                s.prep.array("app_pixels","na_u8",p)+"#endif\n").encode()
        pilot=header(1,1,pixels[:784]);full=header(0,1024,pixels)
        with patch.multiple(s.review,HEADER_SHA=s.q.sha(pilot),PIXELS_SHA=s.q.sha(pixels[:784])), \
             patch.object(s,"PIXEL_SHA",s.q.sha(chosen)), \
             patch.multiple(s.full_review,HEADER_SHA=s.q.sha(full),PIXELS_SHA=s.q.sha(pixels)):
            h,p=s.selected_header(pilot,full)
            self.assertEqual(h,header(1,1,chosen))
            self.assertEqual(p,pixels)
            for a,b in ((pilot+b"x",full),(pilot,full+b"x")):
                with self.assertRaises(ValueError):s.selected_header(a,b)
            changed=full.replace(b"1,-2,3",b"1,-3,3")
            with patch.object(s.full_review,"HEADER_SHA",s.q.sha(changed)):
                with self.assertRaisesRegex(ValueError,"frozen weights"):
                    s.selected_header(pilot,changed)
            with patch.object(s,"PIXEL_SHA","0"*64):
                with self.assertRaises(ValueError):s.selected_header(pilot,full)

    def test_selected_record_fail_closed(self):
        old=dict(header_sha256=s.review.HEADER_SHA,selected_pixels_sha256=s.review.PIXELS_SHA,
            first=0,frames=1,hidden=1000,lanes=8,window=97536,trace=True,
            pool_sha256=s.b.POOL_SHA,effective_weights_sha256=s.b.WEIGHT_SHA,
            comparison_only_oracle_sha256=s.b.ORACLE_SHA,physical_authorized=False)
        r=s.selected_record(old,b"new")
        self.assertEqual((r["first"],r["frames"],r["trace"]),(1023,1,True))
        self.assertFalse(r["physical_authorized"])
        for k,v in (("first",1023),("frames",3),("trace",False),("window",65536),("physical_authorized",True),
                    ("pool_sha256","0"*64),("comparison_only_oracle_sha256","0"*64)):
            with self.assertRaises(ValueError):s.selected_record(dict(old,**{k:v}),b"new")

    def test_reference_and_final_row(self):
        row=dict(ordinal=1023,TRAIN_source_index=42925,raw_pixels_sha256=s.PIXEL_SHA,
                 expected_output_spike_counts=list(s.COUNTS),expected_prediction=0)
        raw=bytes(1023*84)+struct.pack("<17IQQ",1024,0,*s.COUNTS,*s.review.COUNTERS,0,100,353650957)
        pixels=bytes(784);trace=((0,0,0),)*26260
        # Mock only the large scalar recurrence in this metadata test; the
        # unchanged real recurrence has its own tests and runs in owner prep.
        with patch.object(s,"FULL_CAPTURE_SHA",s.q.sha(raw)),patch.object(s,"PIXEL_SHA",s.q.sha(pixels)), \
             patch.object(s.review,"inputs",return_value=((),(),pixels)), \
             patch.object(s.review,"reference",return_value=(s.COUNTS,0,trace)) as ref:
            row["raw_pixels_sha256"]=s.PIXEL_SHA
            r=s.selected_reference(b"header",row,raw)
            self.assertEqual(r["reference_trace_fields"],78780)
            self.assertFalse(r["physical_trace_observed"])
            self.assertFalse(r["fnv_scope_reproduced"])
            ref.assert_called_once_with((),(),pixels)
            for k,v in (("ordinal",0),("TRAIN_source_index",1),("expected_prediction",1)):
                with self.assertRaises(ValueError):s.selected_reference(b"header",dict(row,**{k:v}),raw)
            with self.assertRaises(ValueError):s.selected_reference(b"header",row,raw[:-1])
            ref.return_value=((0,)*10,0,trace)
            with self.assertRaisesRegex(ValueError,"recurrence disagreement"):
                s.selected_reference(b"header",row,raw)

    def test_actual_scalar_synthetic_causality(self):
        # Pixel0=255 generates one event every injection tick. Only hidden0
        # spikes; output0 sees the previous hidden spike and fires at drain.
        a=[0]*(1000*784);a[0]=33
        b=[0]*10000;b[0]=9
        counts,pred,trace=s.review.reference(a,b,bytes([255])+bytes(783))
        self.assertEqual((counts,pred),(s.COUNTS,0))
        self.assertEqual(trace[0],(1,1,0))
        self.assertEqual(trace[1000],(0,0,0))
        self.assertEqual(trace[1010+1000],(1,1,0))
        self.assertEqual(trace[25*1010],(25,0,0))
        self.assertEqual(trace[25*1010+1000],(25,1,0))

    def test_plan(self):
        p=s.plan_selected()
        self.assertEqual((p["ordinal"],p["ticks"],p["commands"]),(1023,26,27))
        self.assertEqual(p["memory"]["trace_workspace_bytes"],315120)
        self.assertEqual(p["memory"]["capture_bytes"],315204)
        self.assertEqual(p["capture_lines"],4926)
        self.assertFalse(p["physical_authorized"])

    def test_original_hash_before_archive_parse(self):
        with patch.object(s.q,"records") as records:
            with self.assertRaises(ValueError):
                s.physical_record(b"bad",s.FULL_SHA,84699529,s.FULL_REV,s.population,s.FULL_GUARD,1024)
            records.assert_not_called()


if __name__=="__main__":unittest.main()
