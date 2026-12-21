"""Guarded physical preparation source tests, no target or launch."""
import os
from pathlib import Path
import tempfile
import unittest
import sys
import struct
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_guarded_cold_preflight as g
import m08_option_b_track_a_native_pack as pilot_pack


class GuardedPreflightTests(unittest.TestCase):
    def test_uart_gate_and_decoder(self):
        gate=g.gate_from(g.loader.population_gate(pilot_pack.GATE+"\n"))
        raw=g.synthetic_uart()
        g.pilot.uart_structure(raw,gate)
        self.assertEqual(g.decode_uart(raw),bytes(g.CAPTURE_BYTES))
        for bad in (raw.replace(g.END,b"missing"),raw.replace(b"0"*128+b"\n",b"",1),
                    raw.replace(b"0"*128,b"g"*128,1),raw.replace(g.BEGIN,g.BEGIN+b"\n"+g.BEGIN),
                    raw+b"x"*g.UART_LIMIT):
            with self.assertRaises(ValueError):g.decode_uart(bad)
            with self.assertRaises(ValueError):g.pilot.uart_structure(bad,gate)
        for bad in (raw.replace(b"seq=297",b"seq=95"),
                    raw.replace(g.TIMING.encode(),g.loader.TIMING.encode()),
                    raw+b"kernel panic\n"):
            with self.assertRaises(ValueError):g.pilot.uart_structure(bad,gate)

    def test_guard_unused_and_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);g.unused(p)
            (p/g.ATTEMPT).write_bytes(b"reserved")
            with self.assertRaises(ValueError):g.unused(p)
            self.assertEqual((p/g.ATTEMPT).read_bytes(),b"reserved")
        self.assertEqual(g.LINES*64,g.CAPTURE_BYTES)
        self.assertEqual(g.CAPTURE_BYTES,1024*344)
        self.assertGreater(g.UART_LIMIT,g.LINES*129)

    def test_capture_counter_reviewer(self):
        pixels=bytes(802816)
        phases=dict.fromkeys(g.owner.pl.PHASES,0)
        events=dict.fromkeys(g.owner.pl.EVENTS,0)
        phases.update(load_accept=25,frame_launch=1,neuron_clear=3,
            accumulator_clear=78,group_capture_accept=78,neuron_calculate=78,group_commit=78)
        events["tick_accept"]=26
        words=[sum(phases.values()),*phases.values(),*events.values()]
        baseline=[];guarded=[]
        for i in range(1024):
            prefix=struct.pack("<17I",i+1,0,*([0]*10),1,0,0,0,0)
            start=100+i*20;end=start+10
            timing=struct.pack("<QQ",start,end)
            baseline.append(prefix+timing)
            guarded.append(prefix+timing+struct.pack("<10Q",*([1]*10))+
                struct.pack("<10I",*g.owner.CALLS)+struct.pack("<Q",2+2*sum(g.owner.CALLS))+
                struct.pack("<33I",0x20000,i+1,*words))
        raw=b"".join(guarded);accepted=b"".join(baseline)
        reviewed=g.compare(raw,accepted,pixels)
        self.assertEqual(reviewed["matched_counts"],10240)
        self.assertEqual(reviewed["median_service_ratio"],1)
        for offset in (4,84,212,216,220):
            changed=bytearray(raw);changed[offset]^=1
            with self.assertRaises(ValueError):g.compare(bytes(changed),accepted,pixels)

    def test_historical_sources_distinct_from_current_rtl(self):
        # Historical DUT RTL may differ. The archived bytes and executable
        # transport helpers must still be exact. No working-tree substitution.
        rtl="rtl/m08/m08_option_b_accumulator.v"
        helpers=g.HISTORICAL_REPLAY_HELPERS
        historical={rtl:b"old accumulator",**{n:n.encode() for n in helpers}}
        historical.update({f"fixtures/source{i}":str(i).encode() for i in range(131)})
        current=dict(historical,**{rtl:b"repaired accumulator"})
        d={"inputs/"+k:v for k,v in historical.items()}
        self.assertEqual(len(d),134)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for k in (rtl,*helpers):
                file=root/k;file.parent.mkdir(parents=True,exist_ok=True)
                file.write_bytes(current[k])
            def git(rev,name):
                if rev==g.completion.PACK_REV:return historical[name]
                if rev=="current":return current[name]
                raise AssertionError(rev)
            with patch.object(g.q,"ROOT",root),patch.object(g.q,"git_bytes",side_effect=git):
                g.historical_pack_sources(d,"current")
                with self.assertRaisesRegex(ValueError,"historical pack source drift"):
                    g.historical_pack_sources(dict(d,**{"inputs/"+rtl:b"tampered"}),"current")
                current[helpers[0]]=b"changed committed helper"
                with self.assertRaisesRegex(ValueError,"historical loader helper drift"):
                    g.historical_pack_sources(d,"current")
                current[helpers[0]]=historical[helpers[0]]
                (root/helpers[1]).write_bytes(b"dirty helper")
                with self.assertRaisesRegex(ValueError,"historical loader helper drift"):
                    g.historical_pack_sources(d,"current")

    def test_wrong_original(self):
        with self.assertRaises(ValueError):g.accepted_native(b"wrong",g.NATIVE_REV)
        with self.assertRaises(ValueError):g.reference(b"wrong",{})
        with self.assertRaises(ValueError):g.historical_pack(b"wrong",g.NATIVE_REV)

    def test_optional_originals(self):
        path=os.environ.get("M08_GUARDED_TFA_ARCHIVE")
        if not path:self.skipTest("owner-local original required")
        rev=g.q.current_revision()
        base=Path.home()/"Thesis_Evidence/M08"
        values,inv,boot=g.accepted_native(Path(path).read_bytes(),rev)
        old,_=g.historical_pack(g.find_archive(base,g.completion.PACK_ARCHIVE,
            g.completion.PACK_SHA).read_bytes(),rev)
        runner,rows,gate,bundle=g.derive(old[g.q.RUNNER],old["manifest.json"],values,inv)
        self.assertEqual(len(bundle),9)
        self.assertEqual(sum(r["bytes"] for r in rows if "address" in r),g.DDR_BYTES)
        self.assertEqual(len(g.historical(base,rev)),18)
        capture,oracle,pixels,stats=g.reference(g.find_archive(base,g.transport.ARCHIVE,
            g.BASE_SHA).read_bytes(),boot)
        self.assertEqual(stats["median_ns"],84282338)
        self.assertEqual(len(capture),86016)
        self.assertEqual(len(pixels),802816)
        g.pilot.uart_structure(g.synthetic_uart(),gate)
        with tempfile.TemporaryDirectory() as tmp:g.q.syntax_check(runner,Path(tmp))
        print("M08_OPTION_B_GUARDED_COLD_ORIGINALS_PASS")


if __name__=="__main__":unittest.main()
