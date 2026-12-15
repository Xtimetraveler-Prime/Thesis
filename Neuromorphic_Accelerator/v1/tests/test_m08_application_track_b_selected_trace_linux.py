"""Selected final trace source-only tests; synthetic fixtures are not owner evidence."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import struct
import json

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_application_track_b_selected_trace_linux as s


def scalar_row(pixels):
    return dict(ordinal=1023,TRAIN_source_index=42925,raw_pixels_sha256=s.q.sha(pixels),
                expected_output_spike_counts=list(s.COUNTS),expected_prediction=0)


class SelectedTraceTests(unittest.TestCase):
    def test_header_two_independent_derivations_and_faults(self):
        pixels=bytes(i%251 for i in range(802816))
        chosen=pixels[-784:]
        row=scalar_row(chosen)
        prefix="#define APP_HIDDEN 1000U\n#define APP_LANES 8U\n"
        common=s.prep.array("app_input_weights","na_s32",[1,-2,3])
        def header(trace,frames,p):
            return (prefix+f"#define APP_TRACE {trace}U\n#define APP_FRAMES {frames}U\n"+common+
                s.prep.array("app_pixels","na_u8",p)+"#endif\n").encode()
        pilot=header(1,1,pixels[:784]);full=header(0,1024,pixels)
        with patch.multiple(s.review,HEADER_SHA=s.q.sha(pilot),PIXELS_SHA=s.q.sha(pixels[:784])), \
             patch.multiple(s.full_review,HEADER_SHA=s.q.sha(full),PIXELS_SHA=s.q.sha(pixels)):
            h,p=s.selected_header(pilot,full,row)
            self.assertEqual(h,header(1,1,chosen))
            self.assertEqual(p,pixels)
            for a,b in ((pilot+b"x",full),(pilot,full+b"x")):
                with self.assertRaises(ValueError):s.selected_header(a,b,row)
            changed=full.replace(b"1,-2,3",b"1,-3,3")
            with patch.object(s.full_review,"HEADER_SHA",s.q.sha(changed)):
                with self.assertRaisesRegex(ValueError,"frozen weights"):
                    s.selected_header(pilot,changed,row)
            for bad in ("0"*64,"a20102b38cf5fc2f33c1c98e051ea2151acb64a262cd879c30d5fe52743e1",None,"G"*64):
                with self.assertRaises(ValueError):
                    s.selected_header(pilot,full,dict(row,raw_pixels_sha256=bad))

    def test_selected_record_fail_closed(self):
        old=dict(header_sha256=s.review.HEADER_SHA,selected_pixels_sha256=s.review.PIXELS_SHA,
            first=0,frames=1,hidden=1000,lanes=8,window=97536,trace=True,
            pool_sha256=s.b.POOL_SHA,effective_weights_sha256=s.b.WEIGHT_SHA,
            comparison_only_oracle_sha256=s.b.ORACLE_SHA,physical_authorized=False)
        row=scalar_row(bytes(784))
        r=s.selected_record(old,b"new",row)
        self.assertEqual(r["selected_pixels_sha256"],row["raw_pixels_sha256"])
        self.assertEqual((r["first"],r["frames"],r["trace"]),(1023,1,True))
        self.assertFalse(r["physical_authorized"])
        for k,v in (("first",1023),("frames",3),("trace",False),("window",65536),("physical_authorized",True),
                    ("pool_sha256","0"*64),("comparison_only_oracle_sha256","0"*64)):
            with self.assertRaises(ValueError):s.selected_record(dict(old,**{k:v}),b"new",row)

    def test_reference_and_final_row(self):
        row=scalar_row(bytes(784))
        raw=bytes(1023*84)+struct.pack("<17IQQ",1024,0,*s.COUNTS,*s.review.COUNTERS,0,100,353650957)
        pixels=bytes(784);trace=((0,0,0),)*26260
        # Mock only the large scalar recurrence in this metadata test; the
        # unchanged real recurrence has its own tests and runs in owner prep.
        with patch.object(s,"FULL_CAPTURE_SHA",s.q.sha(raw)), \
             patch.object(s.review,"inputs",return_value=((),(),pixels)), \
             patch.object(s.review,"reference",return_value=(s.COUNTS,0,trace)) as ref:
            r=s.selected_reference(b"header",row,raw)
            self.assertEqual(r["reference_trace_fields"],78780)
            self.assertEqual(r["pixels_sha256"],row["raw_pixels_sha256"])
            self.assertFalse(r["physical_trace_observed"])
            self.assertFalse(r["fnv_scope_reproduced"])
            ref.assert_called_once_with((),(),pixels)
            for k,v in (("ordinal",0),("TRAIN_source_index",1),("expected_prediction",1),("raw_pixels_sha256","0"*64)):
                with self.assertRaises(ValueError):s.selected_reference(b"header",dict(row,**{k:v}),raw)
            with self.assertRaises(ValueError):s.selected_reference(b"header",row,raw[:-1])
            ref.return_value=((0,)*10,0,trace)
            with self.assertRaisesRegex(ValueError,"recurrence disagreement"):
                s.selected_reference(b"header",row,raw)

    def test_selected_digest_from_pinned_population(self):
        # Synthetic population, real whole-file admission and all-row validation.
        # Repin only the synthetic fixture, never the accepted production pins.
        pixels=bytes(i%251 for i in range(1024*784))
        header=s.prep.array("app_pixels","na_u8",pixels).encode()
        pool_sha=s.q.sha(pixels);header_sha=s.q.sha(header)
        rows=[dict(ordinal=i,TRAIN_source_index=idx,
                   raw_pixels_sha256=s.q.sha(pixels[i*784:(i+1)*784]),
                   expected_barriers=26,expected_trace_compartments_per_tick=1010,
                   expected_output_spike_counts=list(s.COUNTS),expected_prediction=0)
              for i,idx in enumerate(s.b.original_indices())]
        doc=dict(schema=s.b.SCHEMA,count=1024,shard_count=64,shard_size=16,
                 original_raw1024_sha256=pool_sha,original_B24_source_sha256=s.b.SOURCE_SHA,
                 original_B24_compiled_sha256=s.b.COMPILED_SHA,
                 official_MNIST_TEST="SEALED_NOT_ACCESSED",actual_KV260_1024_physical_execution=False,
                 frames=rows)
        def encode():
            doc["all_1024_scalar_frame_rows_sha256"]=s.q.sha(
                json.dumps(rows,sort_keys=True,separators=(",",":")).encode())
            return json.dumps(doc).encode()
        def admit(raw):
            workload=json.dumps(dict(header_sha256=header_sha,selected_pixels_sha256=pool_sha,
                pool_sha256=pool_sha,comparison_only_oracle_sha256=s.q.sha(raw),
                trace=False,physical_authorized=False,hidden=1000,lanes=8,first=0,frames=1024))
            with patch.multiple(s.full_review,HEADER_SHA=header_sha,PIXELS_SHA=pool_sha), \
                 patch.multiple(s.b,POOL_SHA=pool_sha,ORACLE_SHA=s.q.sha(raw)):
                admitted=s.full_review.expected_rows(header,workload,raw)
                with self.assertRaises(ValueError):
                    s.full_review.expected_rows(header,workload,raw+b" ")
                return admitted[s.ORDINAL]
        row=admit(encode())
        self.assertEqual(s.selected_pixel_sha(row),s.q.sha(pixels[-784:]))
        # Recomputed fixture file/row ledgers cannot hide disagreement with actual pixels.
        rows[-1]["raw_pixels_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"scalar row mismatch at ordinal 1023"):
            admit(encode())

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
