"""New distinct native boundary, actual C/RTL and source-only admission checks."""
import json
from pathlib import Path
import struct
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import test_m08_application_native as native
sys.path.insert(0,str(native.ROOT/"scripts"))
import m08_application_track_b_source as b
import m08_application_track_b_native_source as n


class GeometryTests(unittest.TestCase):
    def test_geometry_memory_deadline_and_counter_bounds(self):
        for trace,frames in ((True,1),(False,3),(False,1024)):
            d=n.plan(trace,frames)
            self.assertEqual(d["expected_binding"],dict(hidden=1000,lanes=8,trace=int(trace),
                window=97536,base=0x7fe00000,reservation=0x100000))
            self.assertEqual(d["secure_geometry_word"],0x03e80800+int(trace))
            self.assertEqual(d["transport"]["ingress_end"],0x7fe0fe00)
            self.assertEqual(d["transport"]["window_end"],0x7fe17d00)
            self.assertEqual(d["transport"]["untouched_tail"],951040)
            self.assertEqual(d["counters"]["axi_bytes"],2665728*frames)
            self.assertEqual(d["memory"]["capture_frame_bytes"],315204 if trace else 84)
            self.assertEqual(d["memory"]["immutable_array_bytes"],3208320+784*frames)
            self.assertEqual(d["deadline"]["service_budget_ms"],5000*frames)
            self.assertEqual(d["lifetime"]["required_exchanges_per_live"],96)
            self.assertFalse(d["physical_authorized"])
            self.assertFalse(d["firmware_binding"])
        for trace,frames in ((True,17),(False,1025),(False,0),(0,1),(True,True)):
            with self.assertRaises(ValueError):n.plan(trace,frames)

    def test_image_runtime_extent(self):
        def image(offset,size,flags=0):
            v=bytearray(64);v[56:60]=b"ARM\x64"
            struct.pack_into("<QQQ",v,8,offset,size,flags)
            return bytes(v)
        self.assertEqual(n.image_extent(image(0,0x4000000)),[0x02000000,0x06000000])
        for raw in (image(0,0x4000001),image(1,64),image(0,63),image(0,64,1),bytes(64)):
            with self.assertRaises(ValueError):n.image_extent(raw)

    def test_pinned_source_and_distinct_top_owner(self):
        for trace in (False,True):
            files=n.source_files(trace)
            top=files["rtl/m08/"+n.top_name(trace)+".v"].decode()
            self.assertIn("parameter integer ENABLE_APPLICATION=0",top)
            self.assertIn(f".HIDDEN(1000),.LANES(8),.TRACE({int(trace)}),",top)
            self.assertIn(".MASTER_MASK(16'h03c0),.MASTER_VALUE(16'h0080)",top)
            owner=files[n.OWNER].decode()
            self.assertIn("APP_HIDDEN==1000 && APP_LANES==8",owner)
            self.assertEqual(owner.count("app_smc(APP_LIVE,0,0)"),1)
            self.assertEqual(owner.count("ktime_add_ms(ktime_get(),5000)"),2)
            self.assertIn("for(i=APP_WINDOW;i<APP_BYTES;i++)",owner)
            self.assertIn("cond_resched();",owner)
            for path in n.RTL_PINS:
                if path!=n.TOP:self.assertEqual(files[path],(n.ROOT/path).read_bytes())
        with self.assertRaises(ValueError):n.derive_top((n.ROOT/n.TOP).read_bytes()+b"\n",True)
        with self.assertRaises(ValueError):n.derive_owner((n.ROOT/n.OWNER).read_bytes()+b"\n",False)

    def test_admission_metadata_only_negative(self):
        _,g=b.geometry(False)
        record=dict(profile="NPS1_TRACK_B_ORIGINAL_INPUTS_SOURCE_ONLY",
            checkpoint_sha256=b.CHECKPOINT_SHA,effective_weights_sha256=b.WEIGHT_SHA,
            freeze_sha256=b.FREEZE_SHA,pool_sha256=b.POOL_SHA,comparison_only_oracle_sha256=b.ORACLE_SHA,
            first=0,frames=3,hidden=1000,lanes=8,trace=False,window=97536,
            bounds={"hidden_sum":[-2078,1762],"readout_sum":[-1849,1237]},geometry=g,
            selected_pixels_sha256=n.SELECTED_SHA,header_sha256=n.HEADER_SHA,
            trained_rtl_parity=False,physical_authorized=False)
        # Metadata fixture is not authentic; read_admission also requires original header bytes.
        self.assertEqual(n.verify_admission_record(record),record)
        for k,v in (("header_sha256","0"*64),("pool_sha256","0"*64),("hidden",32),
                    ("frames",1024),("trace",True),("window",4608),("physical_authorized",True)):
            with self.assertRaises(ValueError):n.verify_admission_record(dict(record,**{k:v}))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"workload.json").write_text(json.dumps(record))
            (root/"m08_application_workload.h").write_bytes(b"synthetic")
            with self.assertRaises(ValueError):n.stage(root,root/"candidate")
            self.assertFalse((root/"candidate").exists())

    def test_actual_c_provider_geometry(self):
        # Nonzero synthetic digest is only a unit-test fixture, not a package binding.
        src=r'''
#include <assert.h>
#include "m08_application_provider.h"
int main(void) {
    struct nps_binding b={{1},1000,8,0,97536,0x7fe00000,0x100000};
    assert(nps_binding_valid(&b));
    b.trace=1;assert(nps_binding_valid(&b));
    b.trace=2;assert(!nps_binding_valid(&b));b.trace=0;
    b.window=4608;assert(!nps_binding_valid(&b));b.window=97536;
    b.reservation=97536;assert(!nps_binding_valid(&b));b.reservation=0x100000;
    b.base+=256;assert(!nps_binding_valid(&b));b.base-=256;
    b.package_sha256[0]=0;assert(!nps_binding_valid(&b));
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/"binding.c").write_text(src)
            subprocess.run(["cc","-std=c11","-Wall","-Wextra","-Werror","-pedantic",
                "-I",str(n.ROOT/"firmware/tfa2025_2"),str(p/"binding.c"),"-o",str(p/"binding")],
                check=True,timeout=30)
            subprocess.run([str(p/"binding")],check=True,timeout=10)


class NativeTopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native.NativeRuntimeTests.setUpClass.__func__(cls)

    def fixture(self,trace,root):
        files=n.source_files(trace)
        for path in n.RTL_PINS:
            if path!=n.TOP:(root/Path(path).name).write_bytes(files[path])
        top=files["rtl/m08/"+n.top_name(trace)+".v"]
        # Compile both actual top and RPC test in the existing harness file.
        (root/Path(n.RPC).name).write_bytes(n.rpc_fixture((n.ROOT/n.RPC).read_bytes(),trace)+b"\n"+top)

    def run_profile(self,trace):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(trace,root)
            with patch.object(native,"RTL",root):
                native.NativeRuntimeTests.real(self,1000,8,trace,(bytes([255])*784,))
        print(f"M08_TRACK_B_ACTUAL_NATIVE_TOP_C_RTL_PASS trace={int(trace)}")

    def test_trace_top(self):
        self.run_profile(True)

    def test_live_top(self):
        self.run_profile(False)

    def test_default_deny(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.fixture(False,root)
            top="tb_m08_application_host_rpc";exe=root/"deny"
            cmd=["iverilog","-g2012","-s",top,"-P",top+".HIDDEN=1000","-P",top+".TRACE=0",
                 "-P",top+".ENABLE=0","-o",str(exe)]
            subprocess.run(cmd+[str(x) for x in sorted(root.glob("*.v"))]+[str(root/Path(n.RPC).name)],
                           check=True,timeout=60)
            log=subprocess.check_output(["vvp",str(exe)],text=True,timeout=30)
            self.assertIn("M08_TRACK_B_NATIVE_TOP_DEFAULT_DENY_PASS",log)


if __name__=="__main__":
    unittest.main()
