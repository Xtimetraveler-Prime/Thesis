"""Guarded exact export, no board or implementation rerun."""
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import m08_option_b_guarded_export as e

class GuardedExportTests(unittest.TestCase):
    def test_reports(self):
        d={"route_status.rpt":b"# of routable nets... : 18546 :\n# of fully routed nets... : 18546 :\n# of nets with routing errors... : 0 :\n",
           "route_drc.rpt":b"Checks found: 0\n","route_methodology.rpt":b"Checks found: 0\n",
           "route_timing.rpt":b" 0.973 0.000 0 38720 0.011 0.000 0 38720 3.500 0.000 0 11786\n"}
        self.assertEqual(e.review_reports(d)["routed_nets"],18546)
        for n,a,b in (("route_status.rpt",b"18546",b"18545"),
                      ("route_drc.rpt",b"0",b"1"),("route_methodology.rpt",b"0",b"1"),
                      ("route_timing.rpt",b"0.973",b"-0.973"),("route_timing.rpt",b"0.011",b"-0.011")):
            with self.assertRaises(ValueError):e.review_reports(dict(d,**{n:d[n].replace(a,b)}))

    def test_source_and_project_reject(self):
        with self.assertRaises(ValueError):e.verify_receipts(b"wrong",b"wrong",e.LINUX_REV)
        with self.assertRaises(ValueError):e.verify_sources({},["x"],"old","new")
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/e.DCP
            p.parent.mkdir(parents=True)
            p.write_bytes(b"wrong")
            with self.assertRaises(ValueError):e.verify_project(Path(tmp),{})
            p.unlink()
            p.symlink_to(Path(tmp)/"missing")
            with self.assertRaises(ValueError):e.verify_project(Path(tmp),{})

    def test_ps_init(self):
        d={"project/"+n:n.encode() for n in ("psu_init.c","psu_init.h","psu_init.tcl")}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"xsa"
            with zipfile.ZipFile(p,"w") as z:
                for n,v in d.items():z.writestr(Path(n).name,v)
            self.assertEqual(e.verify_ps_init(p,d)["psu_init.c"],e.sha(b"psu_init.c"))
            with self.assertRaises(ValueError):e.verify_ps_init(p,dict(d,**{"project/psu_init.c":b"changed"}))

    def test_export_tcl(self):
        t=(ROOT/e.TCL).read_text()
        prior=(ROOT/"scripts/m08_option_b_track_a_export.tcl").read_text()
        self.assertEqual(t,prior.replace("16962","18546").replace("0.116 0.012","0.973 0.011")
                        .replace("M08_OPTION_B_TRACK_A_EXACT_EXPORT_COMPLETE","M08_OPTION_B_GUARDED_EXACT_EXPORT_COMPLETE"))
        for word in ("launch_runs","open_hw","program_hw","route_design"):
            self.assertNotIn(word,t)
        self.assertIn("write_bitstream $bit",t)
        self.assertIn("write_hw_platform -fixed -include_bit",t)

    def test_optional_originals(self):
        path=os.environ.get("M08_GUARDED_LINUX_ARCHIVE")
        if not path:self.skipTest("owner-local accepted Linux original required")
        raw=Path(path).read_bytes()
        l=e.records(e.exact(raw,e.LINUX_SHA,"Linux",e.LINUX_BYTES))
        route=l["accepted_guarded_route.tar.gz"]
        rd,ld,review=e.verify_receipts(route,raw,e.stage.q.current_revision())
        self.assertEqual(review["routed_nets"],18546)
        print("M08_OPTION_B_GUARDED_EXPORT_ORIGINALS_PASS")
        with self.assertRaises(ValueError):e.verify_receipts(route,raw[:-1],e.LINUX_REV)

if __name__=="__main__":unittest.main()
