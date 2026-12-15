"""Cold-gate offline tests; never open UART or XSDB."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import m08_option_b_track_a_physical as p


# Independently transcribed from the accepted report's technical record.
# This is a reconstructed test fixture, not a replacement owner original.
PIXELS="5978f00e0f60c14e1ee17ea73f08f071516de8d0eb89b0e7cab1753d53d7fcd3"
REPLAY_SHA="f6a9dd9d443866f9ef3160982c6114b5d966698a82cdfc937ee9e16b22600dbe"


def report():
    def rows(logical,backing,cycles):
        return [dict(frame=i,logical=l,backing=b,beats=l,cycles=c,
            backing_bytes=l*16) for i,l,b,c in ((1,logical,backing,cycles[0]),
                (2,logical,backing,cycles[1]),(3,0,0,cycles[2]))]
    return dict(status="M08_OPTION_B_AXI_FRAME_REPLAY_ONLY_KEEP_96",ordinal=0,pixels_sha256=PIXELS,
        tracks={"32":rows(2625,1413,(38249,38227,21532)),
                "1000":rows(77845,6559,(475848,475829,51519))},physical_authorized=False,
        accepted_exchanges_per_live=96)


def exact_report():
    return (json.dumps(report(),indent=2)+"\n").encode()


class ColdTests(unittest.TestCase):
    def test_release_locked_and_guard_immutable(self):
        raw=exact_report()
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            with patch.object(p,"RELEASE_REVIEWED",False):
                with self.assertRaisesRegex(ValueError,"release LOCKED"):
                    p.reserve(base,base/"session","rev",raw)
            self.assertEqual(list(base.iterdir()),[])
            with patch.object(p,"RELEASE_REVIEWED",True):
                with self.assertRaises(ValueError):p.reserve(base,base/"session","rev",raw+b"x")
                guard=p.reserve(base,base/"session","rev",raw)
                with self.assertRaises(FileExistsError):p.reserve(base,base/"new","rev",raw)
                self.assertEqual((base/p.ATTEMPT).read_bytes(),guard)

    def test_exact_original_report_identity(self):
        raw=exact_report()
        self.assertEqual(len(PIXELS),64)
        self.assertEqual(p.PIXELS_SHA,PIXELS)
        self.assertEqual(len(raw),1269)
        self.assertEqual(p.sha(raw),REPLAY_SHA)
        self.assertEqual(p.TRAINED_REPLAY_SHA,REPLAY_SHA)
        self.assertEqual(p.reviewed_replay(raw),report())
        for bad in (None,raw[:-1],raw.replace(b"38249",b"38248"),
                    json.dumps(report()).encode()):
            with self.assertRaises(ValueError):
                p.reviewed_replay(bad)
        r=report();r["pixels_sha256"]=PIXELS[:21]+PIXELS[22:]
        self.assertEqual(len(r["pixels_sha256"]),63)
        with self.assertRaises(ValueError):
            p.replay_report(json.dumps(r).encode())

    def test_offline_preflight_guards_and_smoke(self):
        raw=exact_report()
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            prior={str(i):b"guard" for i in range(13)}
            with patch.object(p,"prior_guards",return_value=prior) as guards, \
                    patch.object(p,"fresh_xsdb_smoke",return_value=b"smoke") as smoke:
                self.assertEqual(p.offline_preflight(base,"rev",raw),(prior,b"smoke"))
                guards.assert_called_once_with(base,"rev")
                smoke.assert_called_once_with()
                guards.reset_mock();smoke.reset_mock()
                with self.assertRaises(ValueError):p.offline_preflight(base,"rev",raw[:-1])
                guards.assert_not_called();smoke.assert_not_called()
                (base/p.ATTEMPT).symlink_to(base/"missing")
                with self.assertRaisesRegex(ValueError,"attempt already consumed"):
                    p.offline_preflight(base,"rev",raw)
                guards.assert_not_called();smoke.assert_not_called()
                (base/p.ATTEMPT).unlink()
                guards.return_value={}
                with self.assertRaisesRegex(ValueError,"thirteen"):
                    p.offline_preflight(base,"rev",raw)
                smoke.assert_not_called()
                guards.return_value=prior
                smoke.side_effect=ValueError("smoke failure")
                with self.assertRaisesRegex(ValueError,"smoke failure"):
                    p.offline_preflight(base,"rev",raw)
                self.assertEqual(list(base.iterdir()),[])

    def test_fresh_smoke_requires_exact_tool_and_marker(self):
        import m08_m085_startup_physical_session as host
        def good():
            print(host.SMOKE_MARKER)
            return 0
        with patch.object(p.shutil,"which",return_value="/wrong/xsdb"), \
                patch.object(host,"check_xsdb") as smoke:
            with self.assertRaisesRegex(ValueError,"exact reviewed XSDB"):p.fresh_xsdb_smoke()
            smoke.assert_not_called()
        with patch.object(p.shutil,"which",return_value=p.XSDB_PATH), \
                patch.object(host,"check_xsdb",side_effect=good):
            self.assertIn(host.SMOKE_MARKER.encode(),p.fresh_xsdb_smoke())
        with patch.object(p.shutil,"which",return_value=p.XSDB_PATH), \
                patch.object(host,"check_xsdb",return_value=0):
            with self.assertRaisesRegex(ValueError,"terminal smoke"):p.fresh_xsdb_smoke()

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
