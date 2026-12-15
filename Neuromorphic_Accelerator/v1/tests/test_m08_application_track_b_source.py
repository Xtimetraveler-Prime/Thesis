"""Scaled NAP1 source regressions; trained owner assets never enter CI."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_m08_application_native as native

sys.path.insert(0, str(native.ROOT/"scripts"))
import m08_application_track_b_source as b


class AdmissionTests(unittest.TestCase):
    def test_frozen_weight_digest_known_answer(self):
        # Fixed independent B2.1 byte vector: LE16 tag lengths, ASCII tags,
        # then signed LE32 values in row-major order. Not a trained model.
        net = SimpleNamespace(input_weights=((-8388608,-1,0),(1,8388607,17)),
                              output_weights=((-2,3),))
        expected = "f71c805ac267f91ee3c8943474bd967a542ea9d76971d620a861fc01d64ff7c4"
        self.assertEqual(b.weight_digest(net), expected)
        # Same scalar bytes and same tag length, but different dimensions.
        # Omitting the actual tag previously made these collide.
        reshaped = SimpleNamespace(input_weights=((-8388608,-1),(0,1),(8388607,17)),
                                   output_weights=net.output_weights)
        self.assertNotEqual(b.weight_digest(reshaped), expected)
        changed = SimpleNamespace(input_weights=net.input_weights,
                                  output_weights=((2,3),))
        self.assertNotEqual(b.weight_digest(changed), expected)

    def test_pins_and_population(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"original"
            p.write_bytes(b"original")
            self.assertEqual(b.pinned(p,b.sha(b"original"),8),b"original")
            for digest,size in ((b.sha(b"changed"),8),(b.sha(b"original"),7)):
                with self.assertRaises(ValueError):
                    b.pinned(p,digest,size)
            link = p.with_name("link")
            link.symlink_to(p)
            with self.assertRaises(ValueError):
                b.pinned(link,b.sha(b"original"))
        pixels = bytes(1024*784)
        rows = [{"ordinal":i,"TRAIN_source_index":idx,"raw_pixels_sha256":b.sha(bytes(784)),
                 "expected_barriers":26,"expected_trace_compartments_per_tick":1010,
                 "expected_output_spike_counts":[0]*10,"expected_prediction":0}
                for i,idx in enumerate(b.original_indices())]
        doc = {"schema":b.SCHEMA,"count":1024,"shard_count":64,"shard_size":16,
               "original_raw1024_sha256":b.POOL_SHA,"original_B24_source_sha256":b.SOURCE_SHA,
               "original_B24_compiled_sha256":b.COMPILED_SHA,"official_MNIST_TEST":"SEALED_NOT_ACCESSED",
               "actual_KV260_1024_physical_execution":False,"frames":rows}
        def rehash():
            doc["all_1024_scalar_frame_rows_sha256"]=b.sha(json.dumps(rows,sort_keys=True,separators=(",",":")).encode())
        rehash()
        # Synthetic structural fixture ONLY. admit() separately requires the immutable whole-file pins.
        self.assertEqual(len(b.validate_rows(doc,pixels)),1024)
        for key,value in (("ordinal",1),("TRAIN_source_index",0),("raw_pixels_sha256","bad"),
                          ("expected_barriers",25),("expected_trace_compartments_per_tick",1000),
                          ("expected_output_spike_counts",[26]*10),("expected_prediction",1)):
            old=rows[0][key];rows[0][key]=value;rehash()
            with self.assertRaises(ValueError):
                b.validate_rows(doc,pixels)
            rows[0][key]=old
        rehash()
        with self.assertRaises(ValueError):
            b.validate_rows(doc,bytes([1])+pixels[1:])
        rows[0],rows[1]=rows[1],rows[0];rehash()
        with self.assertRaises(ValueError):
            b.validate_rows(doc,pixels)

    def test_geometry_and_full_decay_bounds(self):
        net=native.network(1000)
        ranges=b.bounds(net)
        for name,matrix in (("hidden_sum",net.input_weights),("readout_sum",net.output_weights)):
            self.assertEqual(ranges[name],[min(sum(min(0,w) for w in row) for row in matrix),
                                           max(sum(max(0,w) for w in row) for row in matrix)])
        for trace in (False,True):
            layout,sizes=b.geometry(trace)
            self.assertEqual((layout.groups,layout.window_bytes,layout.rows(126)),(127,97536,2))
            self.assertEqual((sizes["reads_per_frame"],sizes["writes_per_frame"],sizes["axi_bytes_per_frame"]),
                             (6984,3429,2665728))
            self.assertEqual(layout.config_slot(126,0),252)
            with self.assertRaises(ValueError):
                layout.config_slot(126,1)
            with self.assertRaises(ValueError):
                layout.current_page(1,1,25,0,(1,)*8)
            with self.assertRaises(ValueError):
                layout.decode_result(bytes(256),1,1,1,126)
        with self.assertRaises(ValueError):
            b.bounds(native.network(32))


class TrackBNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native.NativeRuntimeTests.setUpClass.__func__(cls)

    def test_general_paged_trace_off_two_frames(self):
        native.NativeRuntimeTests.real(self,1000,8,False,(bytes([255])*784,bytes(784)))

    def test_general_paged_selected_trace(self):
        native.NativeRuntimeTests.real(self,1000,8,True,(bytes((i*29)%256 for i in range(784)),))

    def test_scaled_faults_no_publication(self):
        layout,_=b.geometry(False)
        net=native.network(1000,zero=True)
        for mode in ("identity","geometry","window","token","padding","counter","readback_revoke","timeout"):
            with self.subTest(mode=mode):
                io=native.FaultBackend(layout,mode)
                n=native.Native(self.lib,io,net,layout,3)
                try:
                    if n.rc==0:
                        rc,r,rows=n.run(bytes(784))
                        self.assertEqual((rc,r.valid),(-1,0))
                        self.assertTrue(all(not (x.count or x.spike or x.voltage) for x in rows))
                    else:
                        self.assertEqual(n.rc,-1)
                    self.assertTrue(io.terminal)
                    before=list(io.calls)
                    self.assertEqual(n.run(bytes(784))[0],-1)
                    self.assertEqual(io.calls,before)
                finally:
                    n.close()

    @unittest.skipUnless(os.environ.get("M08_TRACK_B_OWNER")=="1","owner-only frozen assets not in Git")
    def test_owner_frozen(self):
        net,pixels,rows=b.admit(*(Path(os.environ[k]) for k in
            ("M08_TRACK_B_FROZEN","M08_TRACK_B_PIXELS","M08_TRACK_B_ORACLE")))
        frames=int(os.environ.get("M08_TRACK_B_FRAMES","1"))
        trace=os.environ.get("M08_TRACK_B_TRACE","0")
        self.assertIn(frames,(1,3))
        self.assertIn(trace,("0","1"))
        images=tuple(pixels[i*784:(i+1)*784] for i in range(frames))
        compare=native.compare
        checked=[]
        def compare_frozen(result, actual_net, raw, trace_mode):
            compare(result,actual_net,raw,trace_mode)
            ordinal=len(checked)
            self.assertEqual(raw,images[ordinal])
            row=rows[ordinal]
            self.assertEqual(result.counts,tuple(row["expected_output_spike_counts"]))
            self.assertEqual(result.prediction,row["expected_prediction"])
            checked.append(ordinal)
        # Substitute only genuine admitted weights into the existing real C/RTL harness.
        # No device response, scalar oracle, or RTL is mocked.
        with patch.object(native,"network",return_value=net), patch.object(native,"compare",side_effect=compare_frozen):
            native.NativeRuntimeTests.real(self,1000,8,trace=="1",images)
        self.assertEqual(checked,list(range(frames)))
        print(f"M08_TRACK_B_OWNER_REAL_C_RTL_PARITY_PASS frames={frames} trace={trace}")


if __name__=="__main__":
    unittest.main()
