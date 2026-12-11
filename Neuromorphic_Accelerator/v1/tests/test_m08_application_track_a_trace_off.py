"""Distinct Track A trace-off source profile and real C/RTL regression; no board."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import test_m08_application_native as base

sys.path.insert(0, str(base.ROOT / "scripts"))
import m08_application_track_a_trace_off as profile
from test_m08_application_track_a_batch import fixture


class TraceOffSourceTests(unittest.TestCase):
    def test_exact_source_transform(self):
        top = (base.ROOT / profile.TOP).read_bytes()
        owner = (base.ROOT / profile.OWNER).read_bytes()
        live = profile.live_top(top)
        self.assertEqual(live.replace(b".HIDDEN(32),.LANES(8),.TRACE(0),",
                                      b".HIDDEN(32),.LANES(8),.TRACE(1),"), top)
        scheduled = profile.recovery.scheduled_owner(profile.population.timed_owner(owner))
        self.assertEqual(profile.live_owner(owner).replace(
            b"static_assert(APP_TRACE==0 && APP_FRAMES==1024U);",
            b"static_assert(APP_TRACE==1 && APP_FRAMES==1024U);"), scheduled)
        self.assertIn(b"cond_resched();", profile.live_owner(owner))
        with self.assertRaises(ValueError):
            profile.live_top(top + b"\n")
        with self.assertRaises(ValueError):
            profile.live_owner(owner.replace(b"app_capture(i,&r);", b"changed();"))
        self.assertEqual(profile.traffic()["axi_bytes"], 125696)
        self.assertEqual(profile.traffic()["read_bursts"], 329)
        self.assertEqual(profile.traffic()["write_bursts"], 162)
        self.assertEqual(profile.traffic()["trace_result_payload_bytes"], 4536)
        self.assertEqual(profile.traffic()["live_result_payload_bytes"], 1134)
        self.assertFalse(profile.traffic()["physical_measurement"])

    def test_distinct_candidate_metadata(self):
        # Synthetic fixture only, NOT the original accepted population.
        hdr, record, _, _ = fixture()
        hdr = b"#define APP_TRACE 1U\n" + hdr.replace(b"APP_FRAMES 1U", b"APP_FRAMES 1024U")
        w = json.loads(record)
        w.update(hidden=32, lanes=8, trace=True, frames=1024, window=4608,
                 capture_trace=False, physical_authorized=False)
        with patch.object(profile.population, "validated_workload", return_value=(hdr,w,None,None,None)), \
             patch.object(profile, "BASE_HEADER_SHA", profile.q.sha(hdr)):
            files, manifest = profile.candidate(Path("synthetic"))
            self.assertEqual(files["m08_application_workload.h"],
                             hdr.replace(b"APP_TRACE 1U", b"APP_TRACE 0U"))
            meta = json.loads(files["workload.json"])
            self.assertFalse(meta["trace"])
            self.assertFalse(meta["hardware_trace"])
            self.assertEqual(meta["header_sha256"], profile.q.sha(files["m08_application_workload.h"]))
            self.assertEqual(manifest["expected_geometry"], 0x00200800)
            self.assertEqual(manifest["expected_binding"]["trace"], 0)
            self.assertFalse(manifest["physical_authorized"])
            self.assertFalse(manifest["firmware_binding"])
            self.assertFalse(manifest["golden_outputs_staged"])
            self.assertEqual(manifest["candidate_sha256"],
                             {n:profile.q.sha(r) for n,r in files.items()})
            w["trace"] = False
            with self.assertRaises(ValueError):
                profile.candidate(Path("synthetic"))


class TraceOffNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base.NativeRuntimeTests.setUpClass.__func__(cls)

    def compile(self, trace):
        top = "tb_m08_application_host_rpc"
        exe = Path(self.tmp.name) / ("trace_" + str(int(trace)))
        cmd = ["iverilog", "-g2012", "-s", top, "-o", str(exe)]
        for k,v in (("HIDDEN",32),("LANES",8),("TRACE",int(trace))):
            cmd += ["-P", f"{top}.{k}={v}"]
        cmd += [str(base.RTL/n) for n in ("m08_m085_normal_control_bridge.v",
            "m08_application_secure_authority.v", "m08_m085_axi_retained_observer.v",
            "m08_m085_axi128_retained_page_engine.v", "m08_application_resident_scheduler.v",
            "m08_application_bulk_transport.v", "m08_application_control.v",
            "m08_application_hpm_control.v", top+".sv")]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)
        return exe

    def test_matched_track_a_trace_modes(self):
        net = base.network(32)
        images = (bytes((i*29)%256 for i in range(784)), bytes(784), bytes([255])*784)
        summaries = []
        for trace in (True, False):
            layout = base.fmt.Layout(32,8,trace)
            exe = self.compile(trace)
            io = base.RTLBackend(exe)
            native = None
            pages = []
            read_page = io.read_page
            def observe(slot):
                raw = read_page(slot)
                pages.append((slot,raw))
                return raw
            io.read_page = observe
            try:
                native = base.Native(self.lib,io,net,layout)
                self.assertEqual(native.rc,0,native.error)
                counts = []
                for frame,pixels in enumerate(images,1):
                    pages.clear()
                    rc,r,rows = native.run(pixels,capture=False)
                    self.assertEqual((rc,r.valid,r.frame,rows),(0,1,frame,None),native.error)
                    self.assertEqual((r.commands,r.reads,r.writes,r.bytes),(27,329,162,125696))
                    self.assertEqual(len(pages),27*6)
                    decoded=[]
                    for tick in range(27):
                        group_rows=[]
                        for g in range(6):
                            slot,raw = pages[tick*6+g]
                            self.assertEqual(slot,layout.result_slot(g))
                            group_rows.extend(layout.decode_result(raw,1,frame,tick,g))
                        decoded.append(tuple(group_rows))
                    self.assertEqual(decoded[0],((0,False,0 if trace else None),)*42)
                    observations=[];previous=()
                    commands=native.commands[(frame-1)*27:frame*27]
                    for t,active in enumerate(base.image_event_schedule(pixels)):
                        currents=tuple(sum(row[i] for i in active) for row in net.input_weights)+tuple(
                                 sum(row[i] for i in previous) for row in net.output_weights)
                        expected=tuple((layout.current_slot(g), layout.current_page(
                            1,frame,t,g,currents[g*8:g*8+layout.rows(g)])) for g in range(6))
                        self.assertEqual(commands[t+1],(256|t,expected))
                        observations.append(base.host.Observation(t,active,previous,currents,decoded[t+1]))
                        previous=tuple(i for i,x in enumerate(decoded[t+1][:32]) if x[1])
                    base.compare(SimpleNamespace(counts=tuple(r.counts),prediction=r.prediction,
                                 trace=tuple(observations)),net,pixels,trace)
                    counts.append((tuple(r.counts),r.prediction,
                                   tuple(tuple(x[:2] for x in row) for row in decoded)))
                self.assertEqual(io.barriers,[81,81])
                self.assertEqual(io.launches,81)
                self.assertEqual(counts[1][0],(0,)*10)
                self.assertGreater(sum(counts[0][0])+sum(counts[2][0]),0)
                summaries.append((counts,native.commands))
                io.finish()
            finally:
                if native:native.close()
                io.close()
            # Real HPM identity rejects opposite trace geometry before launch.
            io=base.RTLBackend(exe)
            native=None
            try:
                native=base.Native(self.lib,io,net,base.fmt.Layout(32,8,not trace))
                self.assertEqual(native.rc,-1)
                self.assertTrue(io.terminal)
                self.assertEqual(io.launches,0)
            finally:
                if native:native.close()
                io.close()
        self.assertEqual(summaries[0],summaries[1])
        print("M08_TRACK_A_TRACE_MODES_NATIVE_RTL_PASS frames_per_mode=3 ticks_per_mode=78")

    def test_live_result_rejection(self):
        # Synthetic C-boundary faults, not RTL or physical fault observations.
        layout=base.fmt.Layout(32,8,False)
        net=base.network(32,zero=True)
        for label,offset,value in (("trace_kind",4,4),("stale_frame",12,0),
                                   ("stale_tick",16,1),("invalid_live",32,128),
                                   ("nonzero_padding",255,1)):
            with self.subTest(label=label):
                io=base.FaultBackend(layout,"ok")
                original=io.read_page
                def corrupt(slot):
                    raw=bytearray(original(slot));raw[offset]=value;return bytes(raw)
                io.read_page=corrupt
                native=base.Native(self.lib,io,net,layout)
                try:
                    self.assertEqual(native.rc,0)
                    rc,r,_=native.run(bytes(784),capture=False)
                    self.assertEqual((rc,r.valid),(-1,0))
                    self.assertTrue(io.terminal)
                    self.assertEqual(io.launches,1)
                    calls=list(io.calls)
                    self.assertEqual(native.run(bytes(784),capture=False)[0],-1)
                    self.assertEqual(io.calls,calls)
                finally:native.close()
        print("M08_TRACK_A_LIVE_RESULT_REJECTION_PASS cases=5")


if __name__ == "__main__":
    unittest.main()
