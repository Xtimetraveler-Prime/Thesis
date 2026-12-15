"""Cold-gate offline tests; never open UART or XSDB."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_track_a_physical as p


def report():
    def rows(logical,backing):
        return [dict(frame=i,logical=l,backing=b,beats=l,cycles=100000,
            backing_bytes=l*16) for i,l,b in ((1,logical,backing),(2,logical,backing),(3,0,0))]
    return dict(status="M08_OPTION_B_AXI_FRAME_REPLAY_ONLY_KEEP_96",ordinal=0,pixels_sha256=p.PIXELS_SHA,
        tracks={"32":rows(2625,1413),"1000":rows(80000,10000)},physical_authorized=False,
        accepted_exchanges_per_live=96)


class ColdTests(unittest.TestCase):
    def test_release_locked_and_guard_immutable(self):
        raw=json.dumps(report()).encode()
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            with self.assertRaisesRegex(ValueError,"release LOCKED"):
                p.reserve(base,base/"session","rev",raw)
            self.assertEqual(list(base.iterdir()),[])
            with patch.object(p,"RELEASE_REVIEWED",True),patch.object(p,"TRAINED_REPLAY_SHA",p.sha(raw)):
                with self.assertRaises(ValueError):p.reserve(base,base/"session","rev",raw+b"x")
                guard=p.reserve(base,base/"session","rev",raw)
                with self.assertRaises(FileExistsError):p.reserve(base,base/"new","rev",raw)
                self.assertEqual((base/p.ATTEMPT).read_bytes(),guard)

    def test_replay_scope(self):
        self.assertEqual(p.replay_report(json.dumps(report()).encode()),report())
        for key,value in (("ordinal",1),("physical_authorized",True),("accepted_exchanges_per_live",95),
                          ("pixels_sha256","0"*64),("ordinal",False)):
            r=report();r[key]=value
            with self.assertRaises(ValueError):p.replay_report(json.dumps(r).encode())
        for field,value in (("beats",2624),("backing",1412),("cycles",0),("backing_bytes",41999)):
            r=report();r["tracks"]["32"][0][field]=value
            with self.assertRaises(ValueError):p.replay_report(json.dumps(r).encode())
        r=report();r["tracks"]["1000"][2].update(logical=1,backing=1,beats=1,backing_bytes=16)
        with self.assertRaises(ValueError):p.replay_report(json.dumps(r).encode())

    def test_readback_faults(self):
        with tempfile.TemporaryDirectory() as tmp:
            session=Path(tmp);(session/"ddr_readbacks").mkdir()
            rows=[dict(name=str(i),address=4*i) for i in range(6)]
            bundle={"payloads/"+r["name"]:bytes([i])*4 for i,r in enumerate(rows)}
            for name in ("before","observed","after"):(session/("stage_"+name+".bin")).write_bytes(p.STAGE)
            for r in rows:(session/"ddr_readbacks"/r["name"]).write_bytes(bundle["payloads/"+r["name"]])
            self.assertTrue(p.check_staged(session,bundle,dict(payloads=rows)))
            (session/"ddr_readbacks"/"3").write_bytes(b"bad!")
            with self.assertRaisesRegex(ValueError,"DDR readback 3"):p.check_staged(session,bundle,dict(payloads=rows))
            (session/"stage_observed.bin").write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"M08W staging observed"):p.check_staged(session,bundle,dict(payloads=rows))

    def test_uart_gate_and_scheduling_fault(self):
        import m08_option_b_track_a_native_pack as pack
        from test_m08_option_b_track_a_native_pack import fixture
        raw=fixture().encode()
        p.uart_structure(raw,pack.GATE)
        for bad in (raw+raw,raw+b"kernel panic\n",raw+b"rcu: detected stall\n"):
            with self.assertRaises(ValueError):p.uart_structure(bad,pack.GATE)


if __name__=="__main__":unittest.main()
